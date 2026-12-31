#!/usr/bin/env python3
# 把来源清单里的 Loon 插件转成 Surge 模块，写入输出目录
# GitHub 来源先看同名原生 Surge 模块，有且参数不落后于插件就直拉，否则经 Script-Hub beta 转换
# 用法：先起 Script-Hub beta 服务，再运行 convert-loon.py <清单> <输出目录>
# 退出码：0 全部成功，2 部分失败（成功的已落盘），1 全部失败或清单有误

import http.client
import os
import re
import sys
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
NAME_RE = re.compile(r"^#!name[^\S\n]*=[^\S\n]*\S", re.MULTILINE)
PLUGIN_ARG_RE = re.compile(r"^([\w]+)\s*=\s*(?:switch|input|select)\b", re.MULTILINE)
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
    return set(PLUGIN_ARG_RE.findall(text))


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
        return True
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
    # 上游插件已删除（404）才算删除，其他情况算失败保留旧版
    req = urllib.request.Request(
        url, headers={"User-Agent": "Loon/860 CFNetwork/3826.500.111.2.2 Darwin/24.4.0"}
    )
    try:
        with urllib.request.urlopen(req, timeout=30):
            return False
    except urllib.error.HTTPError as e:
        return e.code == 404
    except Exception:
        return False


def fail_or_deleted(name, url, dest):
    if upstream_deleted(url):
        dest.unlink(missing_ok=True)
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
    # 与现有文件逐字一致就不用再校验（个别插件转换后只有头部，如 DNS防泄露）
    if dest.exists() and dest.read_bytes() == data:
        return name, "same"
    text = data.decode("utf-8-sig", errors="replace")
    # 校验：有名称、有 section，拦错误页和残缺产物
    if not NAME_RE.search(text) or not SECTION_RE.search(text):
        return None
    if dest.exists():
        old_size = dest.stat().st_size
        if old_size > 0 and len(data) < old_size * shrink_ratio:
            return name, "fail"
    existed = dest.exists()
    dest.write_bytes(data)
    return name, "updated" if existed else "added"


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
            if native_is_current(name, data, url):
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

    if ok == 0:
        return 1
    if failed:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
