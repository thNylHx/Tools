#!/usr/bin/env python3
# 把上游仓库的 Surge 模块经 Script-Hub beta 转成 Loon 插件，写入输出目录（zhiaon 用）
# 上游只有 .sgmodule、没有 Loon 插件时走这条；扫上游 Git 树找 .sgmodule 逐个转换
# 新增自动转、内容变了更新、上游删了删本地，README 表格同步重生成；插件扁平存放，同名冲突中止
# 用法：先起 Script-Hub beta 服务，再运行 convert-surge-loon.py <上游仓库 owner/repo> <输出目录> <显示名>
# 退出码：0 全部成功，2 部分失败（成功的已落盘，失败的保留旧版），
# 1 全部失败、上游清单不可用或 skipped 大面积删除护栏触发（标红保留旧版）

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
from urllib.parse import quote

if len(sys.argv) != 4:
    print("用法：convert-surge-loon.py <上游仓库 owner/repo> <输出目录> <显示名>")
    sys.exit(1)
UPSTREAM = sys.argv[1]
OUTPUT_DIR = Path(sys.argv[2])
DISPLAY = sys.argv[3]
BRANCH = "main"
API_URL = os.environ.get("UPSTREAM_API_URL", "https://api.github.com")
RAW_URL = os.environ.get("UPSTREAM_RAW_URL", "https://raw.githubusercontent.com")
SCRIPT_HUB_URL = os.environ.get("SCRIPT_HUB_URL", "http://127.0.0.1:9101")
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


# Loon 插件能承载的 Surge 段；只有 [Host]/[Panel]/[General] 的模块（如纯 DNS 分流）
# 转过去没有对应功能，明确跳过不算失败
CONVERTIBLE_SECTIONS = {"Rule", "URL Rewrite", "Header Rewrite",
                        "Body Rewrite", "Map Local", "Script", "MITM"}
MODULE_SECTION_RE = re.compile(r"^\[([^\]]+)\]\s*(?:#.*)?$", re.MULTILINE)
# 段名大小写归一（[rule]/[mitm] 也认）
CANONICAL_SECTIONS = {
    section.lower(): section
    for section in CONVERTIBLE_SECTIONS | {"Host", "Panel", "General"}
}


class SyncError(Exception):
    pass


def request(url, accept):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": accept}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith(API_URL):
        headers["Authorization"] = f"Bearer {token}"
    last_error = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as response:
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
    # 返回上游 .sgmodule 相对路径列表；清单拿不到或不完整就中止，本地原样保留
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
        if item.get("type") != "blob" or not path.lower().endswith(".sgmodule"):
            continue
        if path.startswith("/") or ".." in Path(path).parts:
            raise SyncError(f"上游路径不合规：{path}")
        paths.append(path)
    if not paths:
        raise SyncError("上游一个 .sgmodule 都没找到，结构可能变了，中止同步")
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


def plugin_name(module_path):
    return Path(module_path).stem + ".plugin"


# github.com/<owner>/<repo>/raw/... 会 302 跳转，Loon 下载插件资源不跟跳转会整包失败，
# 落盘前统一换成 raw.githubusercontent.com 直链（raw/refs/heads/ 一并去掉 refs/heads/）
GITHUB_RAW_RE = re.compile(
    rb"https://github\.com/([^/\s\"')\]]+)/([^/\s\"')\]]+)/raw/(?:refs/heads/)?"
)


def normalize_github_raw_urls(data):
    return GITHUB_RAW_RE.sub(rb"https://raw.githubusercontent.com/\1/\2/", data)


# 上游模块没写 #!icon 时，Script-Hub 转换会随机塞一张哆啦A梦图标，
# 每轮编号都不同，不处理的话每轮全量误报更新。落盘前换回本地旧图标
# （本地没有图标就去掉这行），上游真写了图标时转换产物不是这个地址，不受影响
ICON_LINE_RE = re.compile(rb"^#!icon=[^\n]*\n?", re.MULTILINE)
RANDOM_ICON_RE = re.compile(
    rb"^#!icon=https://raw\.githubusercontent\.com/Toperlock/Quantumult/"
    rb"main/icon/Doraemon/Doraemon-\d+\.png[^\S\n]*\n?",
    re.MULTILINE,
)


def stabilize_random_icon(data, old_data):
    if old_data is None or not RANDOM_ICON_RE.search(data):
        return data
    old_icon = ICON_LINE_RE.search(old_data)
    return RANDOM_ICON_RE.sub(
        old_icon.group(0) if old_icon else b"", data, count=1)


def save_plugin(name, dest, data):
    # 转换产物带 BOM 就剥掉再落盘，免得 #!name 认不出来
    data = data.removeprefix(b"\xef\xbb\xbf")
    data = normalize_github_raw_urls(data)
    old_data = dest.read_bytes() if dest.exists() else None
    data = stabilize_random_icon(data, old_data)
    # 与现有文件逐字一致就不用再校验（个别模块转换后只有头部）
    if old_data == data:
        return "same"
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
            return None
        if len(old_data) > 0 and len(data) < len(old_data) * 0.5:
            return None
        if len(old_data) >= MIN_SIZE and len(data) < MIN_SIZE:
            return None
    atomic_write_bytes(dest, data)
    return "updated" if old_data is not None else "added"


def convert_one(path):
    name = plugin_name(path)
    dest = OUTPUT_DIR / name
    raw_url = f"{RAW_URL}/{UPSTREAM}/{BRANCH}/{quote(path)}"
    try:
        module = request(raw_url, "text/plain")
    except SyncError:
        return name, "fail"
    sections = {
        CANONICAL_SECTIONS.get(section.strip().lower(), section.strip())
        for section in MODULE_SECTION_RE.findall(
            module.decode("utf-8-sig", errors="replace")
        )
    }
    if not sections & CONVERTIBLE_SECTIONS:
        # 先不删本地，等 main 过全失败护栏后统一删
        return name, "skipped"
    hub_url = (
        f"{SCRIPT_HUB_URL}/file/_start_/{raw_url}/_end_/{quote(name)}"
        "?type=surge-module&target=loon-plugin"
    )
    data = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(hub_url, timeout=90) as resp:
                data = resp.read()
            break
        except Exception:
            if attempt == 2:
                return name, "fail"
            time.sleep(3)
    result = save_plugin(name, dest, data)
    return name, result or "fail"


def display_name(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    match = NAME_RE.search(text)
    if not match:
        return path.name
    return match.group(1).strip().replace("|", "\\|") or path.name


def write_readme(paths, skipped):
    # 只列本地实际有的插件，转换失败的新插件等下轮转好再进表
    rows = []
    for path in paths:
        local = OUTPUT_DIR / plugin_name(path)
        if local.exists():
            rows.append(
                (
                    local.name.replace("|", "\\|"),
                    display_name(local),
                    path.replace("|", "\\|"),
                )
            )
    rows.sort(key=lambda row: row[0].lower())
    lines = [
        f"# {DISPLAY} Loon 插件",
        "",
        (
            f"{DISPLAY} 的 {len(rows)} 个 Loon 插件。上游 "
            f"[{UPSTREAM}](https://github.com/{UPSTREAM}) 只有 Surge 模块、"
            "没有 Loon 插件，由 Actions 经 Script-Hub **beta** 把 .sgmodule "
            "转成 Loon 插件。上游新增、更新、删除会自动同步到这里，"
            "不要手动改本目录文件，改了会被下次同步覆盖或删除。"
        ),
        "",
        "| 插件 | 名称 | 上游模块 |",
        "|---|---|---|",
    ]
    lines += [f"| {name} | {title} | {path} |" for name, title, path in rows]
    lines += [
        "",
        "说明：",
        "",
        (
            "- Surge 面板（Panel）类功能 Loon 没有对应，转换后这部分会缺失，"
            "这类插件在 Loon 上可能只有规则、脚本部分生效。"
        ),
    ]
    if skipped:
        lines.append(
            "- 只有 [Host]/[Panel]/[General] 的模块 Loon 没有对应功能，不转换："
            + "、".join(sorted(skipped))
            + "。"
        )
    lines += [
        (
            "- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，"
            "每天香港时间 01:47，也可手动触发），单个转换失败保留旧版，"
            "上游确认删除才删本地。"
        ),
        "- 未真机测试。",
        "",
    ]
    text = "\n".join(lines)
    readme = OUTPUT_DIR / "README.md"
    if not readme.exists() or readme.read_text(encoding="utf-8") != text:
        atomic_write_text(readme, text)


def main():
    try:
        paths = upstream_modules()
    except SyncError as exc:
        print(f"::error::{exc}")
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    local_names = {p.name for p in OUTPUT_DIR.glob("*.plugin")}
    # 上游数量骤降多半是结构变化或清单异常，先中止，免得把本地插件删掉一大片
    if len(local_names) >= 4 and len(paths) * 2 < len(local_names):
        print(
            f"::error::上游模块 {len(paths)} 个，本地插件 {len(local_names)} 个，"
            "数量骤降，中止同步保留旧版"
        )
        return 1

    added, updated, deleted, failed, skipped = [], [], [], [], []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for name, status in pool.map(convert_one, paths):
            if status == "added":
                added.append(name)
            elif status == "updated":
                updated.append(name)
            elif status == "fail":
                failed.append(name)
            elif status == "skipped":
                skipped.append(name)

    ok = len(paths) - len(failed) - len(skipped)
    # skipped 全量/>半多半是上游段名格式变化被全判不可转换，
    # 照删除护栏标红保留本地、不删不重生成 README，退出 1 等人工确认；
    # 小清单（<4）只拦全删，单个模块真变不可转换仍可正常删
    actual_skipped = [name for name in skipped if name in local_names]
    skipped_guard = bool(skipped) and (
        len(skipped) == len(paths)
        or (len(paths) >= 4 and len(skipped) * 2 > len(paths))
        or (len(local_names) >= 4 and len(actual_skipped) * 2 > len(local_names))
    )
    if skipped_guard:
        print(f"::error::跳过不转换 {len(skipped)}/{len(paths)} 个模块，"
              "大面积删除护栏触发，保留本地不删除，README 保持旧版")
    # 全部转换失败说明 Script-Hub 或上游整体不可用，这时不删本地、
    # README 也不重生成，整目录保持旧版，等下轮恢复再同步删除
    if ok == 0 and failed:
        print("::error::全部转换失败，本地插件和 README 保持旧版，不执行删除")
    elif not skipped_guard:
        # 过了全失败护栏才删：上游已删的 + 跳过不转换的
        upstream_names = {plugin_name(p) for p in paths}
        for name in sorted(local_names - upstream_names):
            (OUTPUT_DIR / name).unlink()
            deleted.append(name)
        for name in skipped:
            (OUTPUT_DIR / name).unlink(missing_ok=True)
        write_readme(paths, skipped)
    print(
        f"同步完成：成功 {ok}/{len(paths) - len(skipped)}，新增 {len(added)}，"
        f"更新 {len(updated)}，删除 {len(deleted)}，失败 {len(failed)}，"
        f"跳过 {len(skipped)}（Loon 无对应功能）"
    )
    for label, names in (("新增", added), ("更新", updated), ("删除", deleted)):
        for name in sorted(names):
            print(f"{label} {name}")
    for name in sorted(failed):
        print(f"::warning::{name} 转换失败，保留旧版")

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

    if skipped_guard or (ok == 0 and failed):
        return 1
    if failed:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
