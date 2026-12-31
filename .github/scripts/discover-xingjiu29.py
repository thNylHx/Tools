#!/usr/bin/env python3
# 查 xingjiu29 新仓库，自动加进 xingjiu29-sources.conf 并更新 Surge/xingjiu29/README.md
# 只加带 Loon 插件或原生 Surge 模块的仓库；MyBlockads 合并来源不自动加
# 手动删过的记进 xingjiu29-excluded.conf，自动发现时跳过，不会加回来
# 已知仓库每轮复查原生模块标记：上游补齐原生且参数不落后就标原生，落后或删了就去掉
# README 每轮按清单全量重建，缺行/重复/孤儿/计数分歧当轮自愈；清单与 README 原子写
# 退出码：0 成功（含无新增），1 有仓库没加成或查询失败（已加成的照常写入；
# README 结构坏了除外，清单与 README 均不写）

import http.client
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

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
    # 每行一个仓库名；BOM/行内注释/完整 URL/多余后缀等不合规写法
    # 能规范化的规范化后照常命中，不能的警告并跳过，不静默失效
    if not EXCLUDED.exists():
        return set()
    raw = EXCLUDED.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        print(f"::warning::{EXCLUDED} 带 BOM，已按 utf-8-sig 规范化读取")
    excluded = set()
    for lineno, raw_line in enumerate(
        raw.decode("utf-8-sig", errors="replace").splitlines(), 1
    ):
        line = raw_line.strip().strip("\ufeff").strip()
        if not line or line.startswith("#"):
            continue
        original = line
        reasons = []
        if "#" in line:
            line = line.split("#", 1)[0].strip()
            reasons.append("行内注释")
        if len(line) >= 2 and line[0] == line[-1] and line[0] in "\"'`":
            line = line[1:-1].strip()
            reasons.append("带引号")
        if "://" in line:
            parts = [unquote(p) for p in urlsplit(line).path.split("/") if p]
            if OWNER in parts and parts.index(OWNER) + 1 < len(parts):
                line = parts[parts.index(OWNER) + 1]
                reasons.append("完整 URL")
            else:
                print(
                    f"::warning::{EXCLUDED}:{lineno} 排除名单格式不合规：{original!r}，"
                    f"URL 里找不到 {OWNER}/<仓库名>，本行不命中，已跳过"
                )
                continue
        elif "/" in line:
            parts = [unquote(p) for p in line.split("/") if p and p != "."]
            # 取仓库名段，不取首段：xingjiu29/Zeta、someone/Zeta 都是 Zeta，
            # Zeta/main/... 取分支标记前一段，其余裸路径取末段
            if OWNER in parts and parts.index(OWNER) + 1 < len(parts):
                line = parts[parts.index(OWNER) + 1]
            else:
                branch_at = next(
                    (i for i, p in enumerate(parts)
                     if p in ("main", "master", "raw", "blob", "tree", "refs")),
                    None,
                )
                if branch_at:
                    line = parts[branch_at - 1]
                elif parts:
                    line = parts[-1]
                else:
                    line = ""
            reasons.append("带路径")
        for suffix in (".sgmodule", ".plugin", ".git"):
            if line.lower().endswith(suffix):
                line = line[: -len(suffix)]
                reasons.append(f"多余 {suffix} 后缀已去掉")
                break
        if not REPO_NAME_RE.fullmatch(line) or line in (".", ".."):
            print(
                f"::warning::{EXCLUDED}:{lineno} 排除名单格式不合规：{original!r}，"
                "不是仓库名，本行不命中，已跳过"
            )
            continue
        if reasons:
            print(
                f"::warning::{EXCLUDED}:{lineno} 排除名单格式不合规"
                f"（{'、'.join(reasons)}）：{original!r}，已规范化为 {line}"
            )
        excluded.add(line.lower())
    return excluded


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
    url_parts, api_parts = urlsplit(url), urlsplit(API)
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


def write_atomic(path, text):
    # 同目录临时文件写完 fsync 后 os.replace，崩溃/断电不留半截文件
    data = text.encode("utf-8") if isinstance(text, str) else text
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


def rebuild_readme(text, conf_text, marks, added_apps, errors):
    # 每轮按清单全量重建表格：conf 与 README 分歧（缺行/重复/孤儿/计数错）
    # 当轮自愈，不等下次新增。应用名优先本轮新查/已有行，缺行才回源取；
    # 原生标记优先本轮复查结果，查不到的保留已有行标记
    if not README_COUNT_RE.search(text):
        raise DiscoverError("README 里找不到模块数量，结构变了，中止")
    existing = {}
    for line in text.splitlines():
        match = README_ROW_RE.match(line)
        if not match:
            continue
        output, app, source = match.group(1), match.group(2).strip(), match.group(3).strip()
        if output in existing:
            print(f"::warning::README 重复行 {output}，重建时去重")
            continue
        native = source.endswith("（原生模块）")
        if native:
            source = source[: -len("（原生模块）")].strip()
        repo = source[len(OWNER) + 1:] if source.startswith(f"{OWNER}/") else None
        existing[output] = (app, repo, native)

    rows = []
    entry_outputs = set()
    for line in conf_text.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        output, _, url = line.partition("|")
        output, url = output.strip(), url.strip()
        if output.lower() in {name.lower() for name in entry_outputs}:
            errors.append(f"清单输出文件名重复 {output}，README 只保留首行")
            continue
        match = CONF_REPO_RE.search(url)
        if not match:
            errors.append(f"清单行无法解析仓库 {output}，不进 README")
            continue
        repo = unquote(match.group(1))
        entry_outputs.add(output)
        old = existing.get(output)
        if output in added_apps:
            app = added_apps[output]
        elif old and old[1] and old[1].lower() == repo.lower():
            app = old[0]
        else:
            if old:
                print(f"::warning::README 行 {output} 来源与清单不符，重建时修正")
            else:
                print(f"::warning::README 缺行 {output}，按清单补齐")
            try:
                source_text = fetch_text(url)
            except DiscoverError as exc:
                source_text = None
                errors.append(str(exc))
            if source_text is None:
                errors.append(f"{output} README 缺行且来源取不到，应用名暂用仓库名")
                app = repo
            else:
                app = app_name(source_text, repo)
        native = marks[output] if output in marks else bool(old and old[2])
        rows.append((output, app, repo, native))
    for output in existing:
        if output not in entry_outputs:
            print(f"::warning::README 孤儿行 {output} 清单里没有，重建时删除")
    rows.sort(key=lambda row: row[0])
    row_lines = [
        f"| {output} | {app} | {OWNER}/{repo}"
        + ("（原生模块）" if native else "") + " |"
        for output, app, repo, native in rows
    ]
    lines = text.splitlines()
    first_row = next(
        (i for i, line in enumerate(lines) if README_ROW_RE.match(line)), None
    )
    if first_row is None:
        separator = next(
            (i for i, line in enumerate(lines)
             if re.match(r"^\|[\s:|-]+\|$", line)),
            None,
        )
        if separator is None:
            raise DiscoverError("README 里找不到模块表格，中止")
        lines[separator + 1:separator + 1] = row_lines
    else:
        lines = [line for line in lines if not README_ROW_RE.match(line)]
        lines[first_row:first_row] = row_lines
    text = "\n".join(lines) + "\n"
    return README_COUNT_RE.sub(rf"\g<1>{len(rows)}\g<2>", text, count=1)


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
    added_apps = {}
    added_marks = {}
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
            conf_text = insert_conf_line(conf_text, output, raw_url(name, source_file))
            added_apps[output] = app_name(source_text, name)
            added_marks[output] = native_mark
            total += 1
        except DiscoverError as exc:
            errors.append(str(exc))
            continue
        known_repos.add(name.lower())
        known_outputs.add(output.lower())
        repo_by_output[output] = name
        added.append(name)
        print(f"新增仓库 {name}，已加入清单（{'原生模块' if native_mark else '转换插件'}）")

    if skipped:
        print(f"排除名单跳过 {len(skipped)} 个：{'、'.join(skipped)}")
    if marks:
        print(f"原生模块 {sum(marks.values())}/{len(marks)} 个")
    # 每轮按清单全量重建 README 自愈分歧；结构坏了两边都不写，
    # 免得清单先行、README 永久落后。两文件各自原子写，写一半崩溃
    # 留下的分歧下一轮重建补齐
    try:
        new_readme = rebuild_readme(
            readme_text, conf_text, {**marks, **added_marks}, added_apps, errors
        )
    except DiscoverError as exc:
        errors.append(str(exc))
        new_readme = None
    written_added = 0
    if new_readme is None:
        print("README 结构异常，清单与 README 均未写入")
    else:
        if added:
            write_atomic(CONF, conf_text)
            written_added = len(added)
            print(f"清单更新：新增 {len(added)} 个，共 {total} 个")
        elif errors:
            print(f"有仓库没加成，清单共 {total} 个")
        else:
            print(f"无新增仓库，清单共 {total} 个")
        if new_readme != readme_text:
            write_atomic(README, new_readme)
            print("README 已更新")

    output_env = os.environ.get("GITHUB_OUTPUT")
    if output_env:
        with open(output_env, "a", encoding="utf-8") as handle:
            handle.write(f"discovered_count={written_added}\n")

    for error in errors:
        print(f"::error::{error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
