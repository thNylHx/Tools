#!/usr/bin/env python3
# 把来源清单里的 Loon 插件原样拉到输出目录（ikelee、xingjiu29 共用）
# 清单与 Surge 转换共用同一份（输出模块名 | 上游插件地址），插件文件名取上游地址的文件名
# 用法：pull-loon-plugins.py <清单> <输出目录> <显示名> <来源说明>
# 退出码：0 全部成功，2 部分失败（成功的已落盘），1 全部失败或清单有误

import http.client
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote

if len(sys.argv) != 5:
    print("用法：pull-loon-plugins.py <清单> <输出目录> <显示名> <来源说明>")
    sys.exit(1)
CONF = Path(sys.argv[1])
OUTPUT_DIR = Path(sys.argv[2])
DISPLAY = sys.argv[3]
SOURCE_DESC = sys.argv[4]
# kelee.one 只认 Loon 的 UA，普通 UA 会被直接关连接
USER_AGENT = "Loon/860 CFNetwork/3826.500.111.2.2 Darwin/24.4.0"
SECTION_RE = re.compile(
    r"^\[(Argument|Rule|Rewrite|Script|Mitm|General)\]\s*$",
    re.MULTILINE | re.IGNORECASE,
)
NAME_RE = re.compile(r"^#!name[^\S\n]*=[^\S\n]*(\S.*)$", re.MULTILINE)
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


def plugin_filename(url):
    # 上游文件名原样用；没有 .plugin/.lpx 后缀的（xingjiu29 的 KFC）补 .plugin
    name = unquote(url.rsplit("/", 1)[-1])
    if not name.lower().endswith((".plugin", ".lpx")):
        name += ".plugin"
    return name


def read_conf():
    sources = []
    seen = {}
    for lineno, line in enumerate(CONF.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 2:
            raise SystemExit(f"{CONF}:{lineno} 格式不对，应为「输出文件名 | 上游地址」")
        module, url = parts
        if not module.endswith(".sgmodule") or "/" in module:
            raise SystemExit(f"{CONF}:{lineno} 输出文件名不对：{module}")
        if not url.startswith("https://"):
            raise SystemExit(f"{CONF}:{lineno} 上游地址不是 https：{url}")
        name = plugin_filename(url)
        if "/" in name or name in (".plugin", ".lpx"):
            raise SystemExit(f"{CONF}:{lineno} 插件文件名不对：{name}")
        if name.lower() in seen:
            raise SystemExit(
                f"{CONF}:{lineno} 插件文件名冲突：{seen[name.lower()]} 与 {name}"
            )
        seen[name.lower()] = name
        sources.append((name, module, url))
    if not sources:
        raise SystemExit(f"{CONF} 里没有来源")
    return sources


def fetch_with_curl(url):
    # kelee.one 对 urllib 拉大文件会中途断开（IncompleteRead），curl 拉是完整的，兜底用它
    try:
        result = subprocess.run(
            [
                "curl", "-sSL", "--max-time", "60",
                "-A", USER_AGENT,
                "-w", "\n__HTTP_CODE__%{http_code}",
                url,
            ],
            capture_output=True,
            timeout=90,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None, None
    if result.returncode != 0:
        return None, None
    body, _, code = result.stdout.rpartition(b"\n__HTTP_CODE__")
    if not code.isdigit():
        return None, None
    status = int(code)
    if status != 200:
        return None, status
    return body, status


def fetch_url(url):
    # 返回 (内容, 状态码)；404 是删除判定，要重试确认，网络错误状态码为 None
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read(), response.status
        except urllib.error.HTTPError as exc:
            if attempt == 2:
                if exc.code == 404:
                    return None, exc.code
                return fetch_with_curl(url)
        except (urllib.error.URLError, TimeoutError, OSError,
                http.client.HTTPException):
            if attempt == 2:
                return fetch_with_curl(url)
        time.sleep(3)
    return None, None


# github.com/<owner>/<repo>/raw/... 会 302 跳转，Loon 下载插件资源不跟跳转会整包失败，
# 落盘前统一换成 raw.githubusercontent.com 直链（raw/refs/heads/ 一并去掉 refs/heads/）
GITHUB_RAW_RE = re.compile(
    rb"https://github\.com/([^/\s\"')\]]+)/([^/\s\"')\]]+)/raw/(?:refs/heads/)?"
)


def normalize_github_raw_urls(data):
    return GITHUB_RAW_RE.sub(rb"https://raw.githubusercontent.com/\1/\2/", data)


def save_plugin(name, dest, data):
    # 上游带 BOM 就剥掉再落盘，免得 #!name 认不出来
    data = data.removeprefix(b"\xef\xbb\xbf")
    data = normalize_github_raw_urls(data)
    old_data = dest.read_bytes() if dest.exists() else None
    # 与现有文件逐字一致就不用再校验（个别插件只有头部，没有 section）
    if old_data == data:
        return name, "same"
    text = data.decode("utf-8-sig", errors="replace")
    # 校验：有名称、有 section，拦错误页和残缺产物
    match = NAME_RE.search(text)
    if not match or not SECTION_RE.search(text):
        return name, "fail"
    if old_data is not None:
        # 名称与旧版对不上多半是拉错了文件，保留旧版
        old_match = NAME_RE.search(old_data.decode("utf-8-sig", errors="replace"))
        if old_match and old_match.group(1).strip() != match.group(1).strip():
            print(f"::warning::{name} 名称由「{old_match.group(1).strip()}」"
                  f"变成「{match.group(1).strip()}」，保留旧版")
            return name, "fail"
        if len(old_data) > 0 and len(data) < len(old_data) * 0.5:
            return name, "fail"
        if len(old_data) >= MIN_SIZE and len(data) < MIN_SIZE:
            return name, "fail"
    atomic_write_bytes(dest, data)
    return name, "updated" if old_data is not None else "added"


def pull_one(name, module, url):
    dest = OUTPUT_DIR / name
    data, status = fetch_url(url)
    if data is None:
        # 上游插件已删除（404 重试确认）才算删除；先不删本地，
        # 等 main 过数量骤降护栏后统一删，其他情况算失败保留旧版
        if status == 404:
            return name, "deleted"
        return name, "fail"
    return save_plugin(name, dest, data)


def plugin_name(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    match = NAME_RE.search(text)
    if not match:
        return path.name
    return match.group(1).strip().replace("|", "\\|") or path.name


def write_readme(sources):
    # 只列本地实际有的插件，下载失败的新插件等下轮拉到再进表
    rows = []
    for name, module, _url in sources:
        local = OUTPUT_DIR / name
        if local.exists():
            rows.append(
                (
                    name.replace("|", "\\|"),
                    plugin_name(local),
                    module.replace("|", "\\|"),
                )
            )
    rows.sort(key=lambda row: row[0].lower())
    lines = [
        f"# {DISPLAY} Loon 插件",
        "",
        (
            f"{DISPLAY} 的 {len(rows)} 个 Loon 插件，{SOURCE_DESC}"
            "来源清单与 Surge 版共用同一份，插件文件原样拉取、不转换；"
            "上游更新、删除会自动同步到这里，不要手动改本目录文件，"
            "改了会被下次同步覆盖或删除。"
        ),
        "",
        "| 插件 | 名称 | 对应 Surge 模块 |",
        "|---|---|---|",
    ]
    lines += [f"| {name} | {title} | {module} |" for name, title, module in rows]
    lines += [
        "",
        "说明：",
        "",
        (
            "- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，"
            "每天香港时间 02:07，也可手动触发），单个下载失败保留旧版，"
            "上游确认删除才删本地；从清单删来源时手动删本目录对应的旧文件。"
        ),
        "- 未真机测试。",
        "",
    ]
    text = "\n".join(lines)
    readme = OUTPUT_DIR / "README.md"
    if not readme.exists() or readme.read_text(encoding="utf-8") != text:
        atomic_write_text(readme, text)


def main():
    sources = read_conf()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    existing = {name for name, _m, _u in sources if (OUTPUT_DIR / name).exists()}
    added, updated, deleted, failed = [], [], [], []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for name, status in pool.map(lambda s: pull_one(*s), sources):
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
        print(f"::error::上游删除 {len(deleted)}/{len(sources)} 个插件，"
              "数量骤降，保留本地不删除，中止提交")
        failed = failed + deleted
        deleted = []
    else:
        for name in deleted:
            (OUTPUT_DIR / name).unlink(missing_ok=True)
    ok = len(sources) - len(failed)
    # 全部下载失败说明上游或网络整体不可用，README 不重生成，整目录保持旧版
    if ok == 0:
        print("::error::全部下载失败，本地插件和 README 保持旧版")
    elif not guard:
        write_readme(sources)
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
