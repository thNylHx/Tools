#!/usr/bin/env python3
# 把上游仓库的 Surge 模块或 Loon 插件同步到本地目录（Hey-sayiwanna、zhiaon 共用）
# 扫上游 Git 树找指定后缀文件：新增自动拉、内容变了更新、上游删了删本地，README 表格同步重生成
# 只拉指定后缀，上游的其他端配置、脚本和图片不拉；文件扁平存放，同名冲突中止不覆盖
# 用法：sync-upstream-modules.py <上游仓库 owner/repo> <输出目录> <显示名> [后缀，默认 .sgmodule]
# 退出码：0 全部成功，2 部分失败（成功的已落盘，失败的保留旧版），1 全部失败或上游清单不可用

import http.client
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, urlsplit

if len(sys.argv) not in (4, 5):
    print(
        "用法：sync-upstream-modules.py <上游仓库 owner/repo> <输出目录> "
        "<显示名> [后缀，默认 .sgmodule]"
    )
    sys.exit(1)
UPSTREAM = sys.argv[1]
OUTPUT_DIR = Path(sys.argv[2])
DISPLAY = sys.argv[3]
EXT = sys.argv[4] if len(sys.argv) == 5 else ".sgmodule"
if EXT not in (".sgmodule", ".plugin"):
    print(f"后缀只支持 .sgmodule 或 .plugin：{EXT}")
    sys.exit(1)
KIND = "Surge 模块" if EXT == ".sgmodule" else "Loon 插件"
BRANCH = "main"
API_URL = os.environ.get(
    "UPSTREAM_API_URL", os.environ.get("HEY_API_URL", "https://api.github.com")
)
RAW_URL = os.environ.get(
    "UPSTREAM_RAW_URL", os.environ.get("HEY_RAW_URL", "https://raw.githubusercontent.com")
)
if EXT == ".sgmodule":
    SECTION_RE = re.compile(
        r"^\[(Rule|URL Rewrite|Header Rewrite|Body Rewrite|Map Local|Script|"
        r"MITM|Panel|General|Host)\]\s*$",
        re.MULTILINE,
    )
else:
    SECTION_RE = re.compile(
        r"^\[(Argument|Rule|Rewrite|Script|Mitm|General)\]\s*$",
        re.MULTILINE | re.IGNORECASE,
    )
NAME_RE = re.compile(r"^#!name[^\S\n]*=[^\S\n]*(.+)$", re.MULTILINE)


class SyncError(Exception):
    pass


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    # urllib 默认重定向会把 Authorization 原样带到新地址，跨 host 或
    # https 降级 http 时剥掉，免得 token 漏给跳转目标
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is None:
            return None
        old, target = urlsplit(req.full_url), urlsplit(new.full_url)
        same_host = (
            (old.hostname or "").lower() == (target.hostname or "").lower()
            and old.port == target.port
        )
        if not same_host or (old.scheme == "https" and target.scheme != "https"):
            for store in (new.headers, new.unredirected_hdrs):
                for key in [k for k in store if k.lower() == "authorization"]:
                    del store[key]
        return new


OPENER = urllib.request.build_opener(SafeRedirectHandler())


def request(url, accept):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": accept}
    token = os.environ.get("GITHUB_TOKEN")
    url_parts, api_parts = urlsplit(url), urlsplit(API_URL)
    if token and url_parts.scheme == api_parts.scheme and (
        (url_parts.hostname or "").lower() == (api_parts.hostname or "").lower()
        and url_parts.port == api_parts.port
    ):
        headers["Authorization"] = f"Bearer {token}"
    last_error = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers)
            with OPENER.open(req, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429):
                raise SyncError(f"GitHub API 限流 {url}：{exc}") from exc
            last_error = exc
        except (urllib.error.URLError, TimeoutError, OSError,
                http.client.HTTPException) as exc:
            last_error = exc
        if attempt < 2:
            time.sleep(3 * (attempt + 1))
    raise SyncError(f"请求失败 {url}：{last_error}")


def upstream_modules():
    # 返回上游指定后缀文件相对路径列表；清单拿不到或不完整就中止，本地原样保留
    data = request(
        f"{API_URL}/repos/{UPSTREAM}/git/trees/{BRANCH}?recursive=1",
        "application/vnd.github+json",
    )
    try:
        tree = json.loads(data)
    except json.JSONDecodeError as exc:
        raise SyncError(f"上游目录清单不是 JSON：{exc}") from exc
    if tree.get("truncated"):
        raise SyncError("上游目录清单被截断，不完整，中止同步")
    paths = []
    for item in tree.get("tree", []):
        path = item.get("path", "")
        if item.get("type") != "blob" or not path.lower().endswith(EXT):
            continue
        if path.startswith("/") or ".." in Path(path).parts:
            raise SyncError(f"上游路径不合规：{path}")
        paths.append(path)
    if not paths:
        raise SyncError(f"上游一个 {EXT} 都没找到，结构可能变了，中止同步")
    seen = {}
    for path in paths:
        name = Path(path).name
        if name.lower() in seen:
            raise SyncError(
                f"上游文件同名冲突：{seen[name.lower()]} 与 {path}，"
                "扁平存放会互相覆盖，中止同步"
            )
        seen[name.lower()] = path
    return sorted(paths, key=str.lower)


def fetch_module(path):
    url = f"{RAW_URL}/{UPSTREAM}/{BRANCH}/{quote(path)}"
    try:
        return request(url, "text/plain")
    except SyncError:
        return None


# github.com/<owner>/<repo>/raw/... 会 302 跳转，Loon 下载插件资源不跟跳转会整包失败，
# 落盘前统一换成 raw.githubusercontent.com 直链（raw/refs/heads/ 一并去掉 refs/heads/）
GITHUB_RAW_RE = re.compile(
    rb"https://github\.com/([^/\s\"')\]]+)/([^/\s\"')\]]+)/raw/(?:refs/heads/)?"
)


def normalize_github_raw_urls(data):
    return GITHUB_RAW_RE.sub(rb"https://raw.githubusercontent.com/\1/\2/", data)


def write_atomic(path, data):
    # 同目录临时文件写完 fsync 后 os.replace，崩溃/断电不留半截文件
    if isinstance(data, str):
        data = data.encode("utf-8")
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            mode = path.stat().st_mode & 0o7777
        except FileNotFoundError:
            mode = 0o644
        os.chmod(temp, mode)
        os.replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise


def save_module(name, dest, data):
    # 上游带 BOM 就剥掉再落盘，免得 #!name 认不出来
    data = data.removeprefix(b"\xef\xbb\xbf")
    data = normalize_github_raw_urls(data)
    if dest.exists() and dest.read_bytes() == data:
        return "same"
    text = data.decode("utf-8-sig", errors="replace")
    # 校验：有名称、有 section，拦错误页和残缺产物
    if not NAME_RE.search(text) or not SECTION_RE.search(text):
        return None
    if dest.exists():
        old_size = dest.stat().st_size
        if old_size > 0 and len(data) < old_size * 0.5:
            return None
    existed = dest.exists()
    write_atomic(dest, data)
    return "updated" if existed else "added"


def sync_one(path):
    name = Path(path).name
    data = fetch_module(path)
    if data is None:
        return name, "fail"
    result = save_module(name, OUTPUT_DIR / name, data)
    return name, result or "fail"


def module_name(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    match = NAME_RE.search(text)
    if not match:
        return path.name
    return match.group(1).strip().replace("|", "\\|") or path.name


def write_readme(paths):
    # 只列本地实际有的文件，下载失败的新文件等下轮拉到再进表
    rows = []
    for path in paths:
        local = OUTPUT_DIR / Path(path).name
        if local.exists():
            rows.append(
                (
                    Path(path).name.replace("|", "\\|"),
                    module_name(local),
                    path.replace("|", "\\|"),
                )
            )
    rows.sort(key=lambda row: row[0].lower())
    if EXT == ".sgmodule":
        title, column = "Surge 模块", "模块"
        only = (
            "- 只同步 Surge 模块（.sgmodule），上游的 Loon 插件、Quantumult X 配置"
            "和脚本文件不拉；模块里引用的脚本仍走上游地址。"
        )
    else:
        title, column = "Loon 插件", "插件"
        only = (
            "- 只同步 Loon 插件（.plugin），上游的 Surge 模块、Quantumult X 配置"
            "和脚本文件不拉；插件里引用的脚本仍走上游地址。"
        )
    lines = [
        f"# {DISPLAY} {title}",
        "",
        (
            f"{DISPLAY} 的 {len(rows)} 个 {title}，由 Actions 自动同步上游 "
            f"[{UPSTREAM}](https://github.com/{UPSTREAM}) 的 "
            f"{EXT} 文件。上游新增、更新、删除会自动同步到这里，"
            "不要手动改本目录文件，改了会被下次同步覆盖或删除。"
        ),
        "",
        f"| {column} | 名称 | 上游路径 |",
        "|---|---|---|",
    ]
    lines += [f"| {name} | {title} | {path} |" for name, title, path in rows]
    lines += [
        "",
        "说明：",
        "",
        only,
        (
            "- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，"
            "每天香港时间 01:47，也可手动触发），单个下载失败保留旧版，"
            "上游确认删除才删本地。"
        ),
        "- 未真机测试。",
        "",
    ]
    text = "\n".join(lines)
    readme = OUTPUT_DIR / "README.md"
    if not readme.exists() or readme.read_text(encoding="utf-8") != text:
        write_atomic(readme, text)


def main():
    try:
        paths = upstream_modules()
    except SyncError as exc:
        print(f"::error::{exc}")
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    local_names = {p.name for p in OUTPUT_DIR.glob(f"*{EXT}")}
    # 上游数量骤降多半是结构变化或清单异常，先中止，免得把本地文件删掉一大片
    if len(local_names) >= 4 and len(paths) * 2 < len(local_names):
        print(
            f"::error::上游文件 {len(paths)} 个，本地 {len(local_names)} 个，"
            "数量骤降，中止同步保留旧版"
        )
        return 1

    added, updated, deleted, failed = [], [], [], []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for name, status in pool.map(sync_one, paths):
            if status == "added":
                added.append(name)
            elif status == "updated":
                updated.append(name)
            elif status == "fail":
                failed.append(name)

    ok = len(paths) - len(failed)
    # 全部下载失败说明上游或网络整体不可用，这时清单缩减也先不删本地，
    # README 也不重生成，整目录保持旧版，等下轮恢复再同步删除
    if ok == 0:
        print("::error::全部下载失败，本地文件和 README 保持旧版，不执行删除")
    else:
        upstream_names = {Path(p).name for p in paths}
        for name in sorted(local_names - upstream_names):
            (OUTPUT_DIR / name).unlink()
            deleted.append(name)
        write_readme(paths)
    print(
        f"同步完成：成功 {ok}/{len(paths)}，新增 {len(added)}，"
        f"更新 {len(updated)}，删除 {len(deleted)}，失败 {len(failed)}"
    )
    for label, names in (("新增", added), ("更新", updated), ("删除", deleted)):
        for name in sorted(names):
            print(f"{label} {name}")
    for name in sorted(failed):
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
