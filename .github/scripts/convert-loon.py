#!/usr/bin/env python3
# 把来源清单里的 Loon 插件转成 Surge 模块，写入输出目录
# GitHub 来源先看同名原生 Surge 模块，有且参数不落后于插件就直拉，否则经 Script-Hub beta 转换
# 用法：先起 Script-Hub beta 服务，再运行 convert-loon.py <清单> <输出目录>
# 退出码：0 全部成功，2 部分失败（成功的已落盘），1 全部失败或清单有误

import http.client
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CONF = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".github/ikelee-sources.conf")
OUTPUT_DIR = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("Surge/ikelee")
SCRIPT_HUB_URL = os.environ.get("SCRIPT_HUB_URL", "http://127.0.0.1:9101")
SECTION_RE = re.compile(
    r"^\[(Rule|URL Rewrite|Header Rewrite|Body Rewrite|Map Local|Script|"
    r"MITM|Panel|General|Host)\]\s*$",
    re.MULTILINE,
)
NAME_RE = re.compile(r"^#!name[^\S\n]*=[^\S\n]*(\S.*)$", re.MULTILINE)
PLUGIN_ARG_RE = re.compile(r"^([\w-]+)\s*=\s*(?:switch|input|select)\b")
# 骤降绝对下限：旧文件不小于它时，新内容不得小于它，
# 免得每轮只缩不到一半、逐轮把文件缩没绕过比例护栏
MIN_SIZE = 256


def atomic_write_bytes(dest, data):
    # 临时文件 + os.replace 原子落盘，写一半崩了也不毁旧文件
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dest.parent, prefix=dest.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(tmp, dest.stat().st_mode & 0o777 if dest.exists() else 0o644)
        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def atomic_write_text(dest, text):
    atomic_write_bytes(dest, text.encode("utf-8"))


MODULE_ARG_RE = re.compile(r"^#!arguments[^\S\n]*=[^\S\n]*(.+)$", re.MULTILINE)


def read_conf():
    sources = []
    seen = set()
    for lineno, line in enumerate(CONF.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 2:
            raise SystemExit(f"{CONF}:{lineno} 格式不对，应为「输出文件名 | 上游地址」")
        name, url = parts
        if not name.endswith(".sgmodule") or "/" in name:
            raise SystemExit(f"{CONF}:{lineno} 输出文件名不对：{name}")
        if not url.startswith("https://"):
            raise SystemExit(f"{CONF}:{lineno} 上游地址不是 https：{url}")
        if name in seen:
            raise SystemExit(f"{CONF}:{lineno} 输出文件名重复：{name}")
        seen.add(name)
        sources.append((name, url))
    if not sources:
        raise SystemExit(f"{CONF} 里没有来源")
    return sources


def fetch_url(url):
    # 返回 (内容, 状态码)；404 不重试，网络错误状态码为 None
    for attempt in range(3):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read(), response.status
        except urllib.error.HTTPError as exc:
            if exc.code == 404 or attempt == 2:
                return None, exc.code
        except (urllib.error.URLError, TimeoutError, OSError,
                http.client.HTTPException):
            if attempt == 2:
                return None, None
        time.sleep(3)
    return None, None


def native_url(url):
    # 只探测 GitHub 仓库里的同名 .sgmodule，ikelee 等其他来源不探测
    if not url.startswith("https://raw.githubusercontent.com/"):
        return None
    if url.endswith(".plugin"):
        return url[: -len(".plugin")] + ".sgmodule"
    if "." not in url.rsplit("/", 1)[-1]:
        return url + ".sgmodule"
    return None


def plugin_arguments(text):
    # 只认 [Argument] 段里的参数定义，参数名可带连字符
    names = set()
    in_argument = False
    for line in text.splitlines():
        header = re.match(r"^\[([^\]]+)\]\s*(?:#.*)?$", line)
        if header:
            in_argument = header.group(1).strip().lower() == "argument"
            continue
        if in_argument:
            match = PLUGIN_ARG_RE.match(line.strip())
            if match:
                names.add(match.group(1))
    return names


def split_arguments(text):
    # 按逗号切分参数，跳过引号内的逗号
    parts, buf, quoted = [], [], False
    for ch in text:
        if ch == '"':
            quoted = not quoted
        if ch == "," and not quoted:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf))
    return [p for p in parts if p.strip()]


def module_arguments(text):
    match = MODULE_ARG_RE.search(text)
    if not match:
        return set()
    return {
        item.partition(":")[0].strip()
        for item in split_arguments(match.group(1))
    }


def native_is_current(name, native_data, plugin_url):
    # 原生模块参数少于插件说明没跟上插件更新，改走转换
    plugin_data, _status = fetch_url(plugin_url)
    if plugin_data is None:
        # 插件拉取失败就判不了原生模块新不新，返回 None 让调用方
        # 保留旧版报失败，不默认用原生模块覆盖
        return None
    plugin_args = plugin_arguments(plugin_data.decode("utf-8-sig", errors="replace"))
    if not plugin_args:
        return True
    native_args = module_arguments(native_data.decode("utf-8-sig", errors="replace"))
    missing = plugin_args - native_args
    if missing:
        print(f"{name} 原生模块缺参数 {sorted(missing)}，改用转换")
        return False
    return True


def upstream_deleted(url):
    # 上游插件已删除（404）才算删除，要重试确认；其他情况算失败保留旧版
    req = urllib.request.Request(
        url, headers={"User-Agent": "Loon/860 CFNetwork/3826.500.111.2.2 Darwin/24.4.0"}
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30):
                return False
        except urllib.error.HTTPError as e:
            if e.code != 404:
                return False
            if attempt == 2:
                return True
        except Exception:
            return False
        time.sleep(3)
    return False


def fail_or_deleted(name, url, dest):
    # 先不删本地，等 main 过数量骤降护栏后统一删
    if upstream_deleted(url):
        return name, "deleted"
    return name, "fail"


# github.com/<owner>/<repo>/raw/... 会 302 跳转，Loon 下载插件资源不跟跳转会整包失败，
# 落盘前统一换成 raw.githubusercontent.com 直链（raw/refs/heads/ 一并去掉 refs/heads/）
GITHUB_RAW_RE = re.compile(
    rb"https://github\.com/([^/\s\"')\]]+)/([^/\s\"')\]]+)/raw/(?:refs/heads/)?"
)


def normalize_github_raw_urls(data):
    return GITHUB_RAW_RE.sub(rb"https://raw.githubusercontent.com/\1/\2/", data)


def save_module(name, dest, data, shrink_ratio=0.5):
    # 上游带 BOM 就剥掉再落盘，免得 #!name 认不出来
    data = data.removeprefix(b"\xef\xbb\xbf")
    data = normalize_github_raw_urls(data)
    old_data = dest.read_bytes() if dest.exists() else None
    # 与现有文件逐字一致就不用再校验（个别插件转换后只有头部，如 DNS防泄露）
    if old_data == data:
        return name, "same"
    text = data.decode("utf-8-sig", errors="replace")
    # 校验：有名称、有 section，拦错误页和残缺产物
    match = NAME_RE.search(text)
    if not match or not SECTION_RE.search(text):
        return None
    if old_data is not None:
        # 名称与旧版对不上多半是转错了文件，保留旧版
        old_match = NAME_RE.search(old_data.decode("utf-8-sig", errors="replace"))
        if old_match and old_match.group(1).strip() != match.group(1).strip():
            print(f"::warning::{name} 名称由「{old_match.group(1).strip()}」"
                  f"变成「{match.group(1).strip()}」，保留旧版")
            return name, "fail"
        if len(old_data) > 0 and len(data) < len(old_data) * shrink_ratio:
            return name, "fail"
        if len(old_data) >= MIN_SIZE and len(data) < MIN_SIZE:
            return name, "fail"
    atomic_write_bytes(dest, data)
    return name, "updated" if old_data is not None else "added"


def convert_one(name, url):
    dest = OUTPUT_DIR / name
    # 清单直接写原生模块地址（上游只有 .sgmodule 没有插件）就直拉
    if url.startswith("https://raw.githubusercontent.com/") and url.endswith(".sgmodule"):
        data, status = fetch_url(url)
        if data is None:
            if status == 404:
                return fail_or_deleted(name, url, dest)
            return name, "fail"
        result = save_module(name, dest, data)
        if result:
            print(f"{name} 使用原生 Surge 模块")
            return result
        return name, "fail"
    native = native_url(url)
    if native:
        data, status = fetch_url(native)
        if data is not None:
            current = native_is_current(name, data, url)
            if current is None:
                print(f"::warning::{name} 插件拉取失败，判不了原生模块新旧，保留旧版")
                return name, "fail"
            if current:
                # 原生模块本就比转换版精简，骤降门槛放宽到四分之一，
                # 只拦坏成残件的情况
                result = save_module(name, dest, data, shrink_ratio=0.25)
                if result:
                    print(f"{name} 使用原生 Surge 模块")
                    return result
                print(f"{name} 原生模块校验不过，改用转换")
        elif status != 404:
            # 探测失败时保留旧版，不来回切换原生和转换版
            return name, "fail"
    hub_url = (
        f"{SCRIPT_HUB_URL}/file/_start_/{url}/_end_/{name}"
        "?type=loon-plugin&target=surge-module"
    )
    data = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(hub_url, timeout=90) as resp:
                data = resp.read()
            break
        except Exception:
            if attempt == 2:
                return fail_or_deleted(name, url, dest)
            time.sleep(3)
    result = save_module(name, dest, data)
    if result is None:
        return fail_or_deleted(name, url, dest)
    return result


def main():
    sources = read_conf()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    existing = {name for name, _u in sources if (OUTPUT_DIR / name).exists()}
    added, updated, deleted, failed = [], [], [], []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for name, status in pool.map(lambda s: convert_one(*s), sources):
            if status == "added":
                added.append(name)
            elif status == "updated":
                updated.append(name)
            elif status == "deleted":
                deleted.append(name)
            elif status == "fail":
                failed.append(name)
    # 全删/大面积删多半是上游或网络异常，标红保留本地、不提交，
    # 等人工确认上游真删了再处理
    actual_deleted = [name for name in deleted if name in existing]
    guard = bool(deleted) and (
        len(deleted) == len(sources)
        or (len(sources) >= 4 and len(deleted) * 2 > len(sources))
        or (len(existing) >= 4 and len(actual_deleted) * 2 > len(existing))
    )
    if guard:
        print(f"::error::上游删除 {len(deleted)}/{len(sources)} 个模块，"
              "数量骤降，保留本地不删除，中止提交")
        failed = failed + deleted
        deleted = []
    else:
        for name in deleted:
            (OUTPUT_DIR / name).unlink(missing_ok=True)
    ok = len(sources) - len(failed)
    print(
        f"同步完成：成功 {ok}/{len(sources)}，新增 {len(added)}，"
        f"更新 {len(updated)}，删除 {len(deleted)}，失败 {len(failed)}"
    )
    for name in failed:
        print(f"::warning::{name} 同步失败，保留旧版")

    # 在 Actions 里把统计写成步骤输出，供 Telegram 通知用
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as f:
            f.write(f"ok={ok}\n")
            f.write(f"failures={len(failed)}\n")
            f.write(f"added_count={len(added)}\n")
            f.write(f"updated_count={len(updated)}\n")
            f.write(f"deleted_count={len(deleted)}\n")
            f.write(f"changed_count={len(added) + len(updated) + len(deleted)}\n")
            f.write("added_files<<__ADDED_EOF__\n")
            f.write("".join(f"{n}\n" for n in sorted(added)))
            f.write("__ADDED_EOF__\n")
            f.write("updated_files<<__UPDATED_EOF__\n")
            f.write("".join(f"{n}\n" for n in sorted(updated)))
            f.write("__UPDATED_EOF__\n")
            f.write("deleted_files<<__DELETED_EOF__\n")
            f.write("".join(f"{n}\n" for n in sorted(deleted)))
            f.write("__DELETED_EOF__\n")
            f.write("failed_files<<__FAILED_EOF__\n")
            f.write("".join(f"{n}\n" for n in sorted(failed)))
            f.write("__FAILED_EOF__\n")

    if guard or ok == 0:
        return 1
    if failed:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
