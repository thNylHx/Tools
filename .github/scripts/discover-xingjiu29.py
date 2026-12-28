#!/usr/bin/env python3
# 查 xingjiu29 新仓库，自动加进 xingjiu29-sources.conf 并更新 Surge/xingjiu29/README.md
# 只加带 Loon 插件或原生 Surge 模块的仓库；MyBlockads 合并来源不自动加
# 手动删过的记进 xingjiu29-excluded.conf，自动发现时跳过，不会加回来
# 已知仓库每轮复查原生模块标记：上游补齐原生且参数不落后就标原生，落后或删了就去掉
# 退出码：0 成功（含无新增），1 有仓库没加成或查询失败（已加成的照常写入）

import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, unquote

REPO = Path(__file__).resolve().parents[2]
CONF = Path(os.environ.get("XINGJIU_CONF", REPO / ".github/xingjiu29-sources.conf"))
README = Path(os.environ.get("XINGJIU_README", REPO / "Surge/xingjiu29/README.md"))
EXCLUDED = Path(
    os.environ.get("XINGJIU_EXCLUDED", REPO / ".github/xingjiu29-excluded.conf")
)
OWNER = "xingjiu29"
API = os.environ.get("XINGJIU_API_URL", "https://api.github.com")
RAW = os.environ.get("XINGJIU_RAW_URL", "https://raw.githubusercontent.com")
REPO_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
NAME_RE = re.compile(r"^#!name[^\S\n]*=[^\S\n]*(.+)$", re.MULTILINE)
PLUGIN_ARG_RE = re.compile(r"^([\w]+)\s*=\s*(?:switch|input|select)\b", re.MULTILINE)
MODULE_ARG_RE = re.compile(r"^#!arguments[^\S\n]*=[^\S\n]*(.+)$", re.MULTILINE)
CONF_REPO_RE = re.compile(rf"/{OWNER}/([^/]+)/")
README_COUNT_RE = re.compile(r"(xingjiu29 的 )\d+( 个 Surge 模块)")
README_ROW_RE = re.compile(r"^\| (\S+\.sgmodule) \| ([^|]+) \| ([^|]+) \|$")


class DiscoverError(Exception):
    pass


def read_excluded():
    if not EXCLUDED.exists():
        return set()
    return {
        line.strip().lower()
        for line in EXCLUDED.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }


def request(url, accept):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": accept}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith(API):
        headers["Authorization"] = f"Bearer {token}"
    last_error = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            if exc.code in (403, 429):
                raise DiscoverError(f"GitHub API 限流 {url}：{exc}") from exc
            last_error = exc
        except (urllib.error.URLError, TimeoutError, OSError,
                http.client.HTTPException) as exc:
            last_error = exc
        if attempt < 2:
            time.sleep(3 * (attempt + 1))
    raise DiscoverError(f"请求失败 {url}：{last_error}")


def api_get(path):
    data = request(f"{API}{path}", "application/vnd.github+json")
    if data is None:
        return None
    try:
        return json.loads(data)
    except json.JSONDecodeError as exc:
        raise DiscoverError(f"GitHub API 返回不是 JSON（{path}）：{exc}") from exc


def fetch_text(url):
    data = request(url, "text/plain")
    if data is None:
        return None
    return data.decode("utf-8-sig", errors="replace")


def raw_url(repo, filename):
    return f"{RAW}/{OWNER}/{quote(repo)}/main/{quote(filename)}"


def list_repos():
    repos = []
    page = 1
    while True:
        batch = api_get(
            f"/users/{OWNER}/repos?per_page=100&type=owner"
            f"&sort=created&direction=asc&page={page}"
        )
        if batch is None:
            raise DiscoverError(f"查不到 {OWNER} 的仓库列表")
        repos.extend(batch)
        if len(batch) < 100:
            return repos
        page += 1


def root_files(repo):
    contents = api_get(f"/repos/{OWNER}/{quote(repo)}/contents/")
    if not contents:
        return []
    return [item["name"] for item in contents if item.get("type") == "file"]


def pick_file(files, repo, suffix):
    matches = [name for name in files if name.lower().endswith(suffix)]
    if not matches:
        return None
    for name in matches:
        if name.lower() == f"{repo}{suffix}".lower():
            return name
    return min(matches)


def pick_source(repo, files):
    # 返回 (清单来源文件名, 是否只有原生模块, 原生模块文件名)
    plugin = pick_file(files, repo, ".plugin")
    if plugin is None:
        plugin = next(
            (name for name in files if "." not in name and name.lower() == repo.lower()),
            None,
        )
    native = pick_file(files, repo, ".sgmodule")
    if plugin:
        return plugin, False, native
    if native:
        return native, True, native
    return None, False, None


def app_name(text, repo):
    match = NAME_RE.search(text or "")
    if not match:
        return repo
    name = match.group(1).strip()
    name = re.sub(r"去广告$", "", name).strip()
    if not name or "|" in name:
        return repo
    return name


def native_is_current(plugin_text, native_text):
    plugin_args = set(PLUGIN_ARG_RE.findall(plugin_text or ""))
    if not plugin_args:
        return True
    match = MODULE_ARG_RE.search(native_text or "")
    native_args = set()
    if match:
        native_args = {
            item.partition(":")[0].strip()
            for item in match.group(1).split(",")
            if item.strip()
        }
    return not (plugin_args - native_args)


def insert_conf_line(text, output, url):
    lines = text.splitlines()
    new_line = f"{output} | {url}"
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        existing = stripped.split("|")[0].strip()
        if output.lower() < existing.lower():
            lines.insert(index, new_line)
            return "\n".join(lines) + "\n"
    lines.append(new_line)
    return "\n".join(lines) + "\n"


def update_readme(text, output, app, repo, native_mark, total):
    if not README_COUNT_RE.search(text):
        raise DiscoverError("README 里找不到模块数量，结构变了，中止")
    text = README_COUNT_RE.sub(rf"\g<1>{total}\g<2>", text, count=1)
    source = f"{OWNER}/{repo}" + ("（原生模块）" if native_mark else "")
    row = f"| {output} | {app} | {source} |"
    lines = text.splitlines()
    last_row = None
    for index, line in enumerate(lines):
        match = README_ROW_RE.match(line)
        if not match:
            continue
        last_row = index
        if output < match.group(1):
            lines.insert(index, row)
            return "\n".join(lines) + "\n"
    if last_row is None:
        raise DiscoverError("README 里找不到模块表格，中止")
    lines.insert(last_row + 1, row)
    return "\n".join(lines) + "\n"


def check_native(repo):
    # 与 convert-loon 同口径：有原生模块且参数不落后于插件才算原生在用
    files = root_files(repo)
    source_file, native_only, native_file = pick_source(repo, files)
    if source_file is None:
        raise DiscoverError(f"{repo} 没有插件或原生模块")
    if native_only:
        return True
    if not native_file:
        return False
    plugin_text = fetch_text(raw_url(repo, source_file))
    native_text = fetch_text(raw_url(repo, native_file))
    if plugin_text is None or native_text is None:
        raise DiscoverError(f"{repo} 来源文件取不到")
    return native_is_current(plugin_text, native_text)


def refresh_readme_marks(text, marks, repo_by_output):
    lines = []
    for line in text.splitlines():
        match = README_ROW_RE.match(line)
        if match and match.group(1) in marks:
            output, app = match.group(1), match.group(2).strip()
            repo = repo_by_output[output]
            source = f"{OWNER}/{repo}" + ("（原生模块）" if marks[output] else "")
            line = f"| {output} | {app} | {source} |"
        lines.append(line)
    return "\n".join(lines) + "\n"


def main():
    conf_text = CONF.read_text(encoding="utf-8")
    readme_text = README.read_text(encoding="utf-8")
    known_repos = {
        unquote(name).lower() for name in CONF_REPO_RE.findall(conf_text)
    }
    known_outputs = {
        line.split("|")[0].strip().lower()
        for line in conf_text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    repo_by_output = {}
    for line in conf_text.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        output, _, url = line.partition("|")
        match = CONF_REPO_RE.search(url.strip())
        if match:
            repo_by_output[output.strip()] = unquote(match.group(1))
    total = len(known_outputs)

    try:
        repos = list_repos()
    except DiscoverError as exc:
        print(f"::error::{exc}")
        return 1

    excluded = read_excluded()
    added = []
    errors = []
    marks = {}
    skipped = []
    for repo in repos:
        name = repo.get("name", "")
        if repo.get("fork") or repo.get("archived"):
            continue
        if name.lower() in excluded:
            skipped.append(name)
            continue
        if name.lower() in known_repos:
            output = next(
                (o for o, r in repo_by_output.items() if r.lower() == name.lower()),
                None,
            )
            if output:
                try:
                    marks[output] = check_native(name)
                except DiscoverError as exc:
                    errors.append(str(exc))
            continue
        if not REPO_NAME_RE.fullmatch(name):
            errors.append(f"{name} 仓库名不合规，跳过")
            continue
        output = f"{name}.sgmodule"
        if output.lower() in known_outputs:
            errors.append(f"{name} 输出文件名 {output} 已存在，跳过")
            continue
        try:
            files = root_files(name)
            source_file, native_only, native_file = pick_source(name, files)
            if source_file is None:
                print(f"{name} 没有插件或原生模块，跳过")
                continue
            source_text = fetch_text(raw_url(name, source_file))
            if source_text is None:
                raise DiscoverError(f"{name} 来源文件取不到：{source_file}")
            native_mark = native_only
            if native_file and not native_only:
                native_text = fetch_text(raw_url(name, native_file))
                native_mark = bool(native_text) and native_is_current(
                    source_text, native_text
                )
            new_conf = insert_conf_line(conf_text, output, raw_url(name, source_file))
            new_readme = update_readme(
                readme_text,
                output,
                app_name(source_text, name),
                name,
                native_mark,
                total + 1,
            )
            conf_text, readme_text = new_conf, new_readme
            total += 1
        except DiscoverError as exc:
            errors.append(str(exc))
            continue
        known_repos.add(name.lower())
        known_outputs.add(output.lower())
        added.append(name)
        print(f"新增仓库 {name}，已加入清单（{'原生模块' if native_mark else '转换插件'}）")

    if skipped:
        print(f"排除名单跳过 {len(skipped)} 个：{'、'.join(skipped)}")
    if marks:
        readme_text = refresh_readme_marks(readme_text, marks, repo_by_output)
        print(f"原生模块 {sum(marks.values())}/{len(marks)} 个")
    if added:
        CONF.write_text(conf_text, encoding="utf-8")
        print(f"清单更新：新增 {len(added)} 个，共 {total} 个")
    elif errors:
        print(f"有仓库没加成，清单共 {total} 个")
    else:
        print(f"无新增仓库，清单共 {total} 个")
    if readme_text != README.read_text(encoding="utf-8"):
        README.write_text(readme_text, encoding="utf-8")
        print("README 已更新")

    output_env = os.environ.get("GITHUB_OUTPUT")
    if output_env:
        with open(output_env, "a", encoding="utf-8") as handle:
            handle.write(f"discovered_count={len(added)}\n")

    for error in errors:
        print(f"::error::{error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
