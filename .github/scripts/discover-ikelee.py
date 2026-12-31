#!/usr/bin/env python3
# 查 ikelee 插件中心新增插件，自动加进 ikelee-sources.conf
# 只加新增不自动删；手动删过的记进 ikelee-excluded.conf，不会加回来
# MyBlockads 合并来源不自动加；新 ads 插件转换后经 merge-blockads 进 Blockads
# 索引异常（结构变、条目骤减、一次新增过多）中止并保留旧清单
# 新插件地址只认 https://hub.kelee.one/plugins/<文件名>，白名单外拦截中止
# 同一轮候选映射到同一输出文件互撞时中止，不写清单
# --report-only 只报候选不写清单，首次上线或人工核对时用
# 退出码：0 成功（含无新增），1 查询或校验失败（清单未改）

import http.client
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CONF = Path(os.environ.get("IKELEE_CONF", REPO / ".github/ikelee-sources.conf"))
EXCLUDED = Path(
    os.environ.get("IKELEE_EXCLUDED", REPO / ".github/ikelee-excluded.conf")
)
INDEX_URL = os.environ.get("IKELEE_INDEX_URL", "https://hub.kelee.one/list.json")
FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.lpx$")
MAX_NEW = 20


class DiscoverError(Exception):
    pass


def fetch_index():
    headers = {"User-Agent": "thNylHx-Tools ikelee discover (github.com/thNylHx/Tools)"}
    last_error = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(INDEX_URL, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429):
                raise DiscoverError(f"索引请求被拒 {exc.code}，中止") from exc
            last_error = exc
        except (urllib.error.URLError, TimeoutError, OSError,
                http.client.HTTPException) as exc:
            last_error = exc
        if attempt < 2:
            time.sleep(3 * (attempt + 1))
    raise DiscoverError(f"索引请求失败：{last_error}")


def parse_index(data):
    try:
        payload = json.loads(data)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise DiscoverError(f"索引不是 JSON：{exc}") from exc
    lists = payload.get("lists") if isinstance(payload, dict) else None
    if not isinstance(lists, list) or not lists:
        raise DiscoverError("索引结构变了：找不到 lists 数组，中止")
    plugins = {}
    for item in lists:
        url = item.get("url", "") if isinstance(item, dict) else ""
        match = re.search(r"plugin=([^&]+)", url)
        plugin_url = urllib.parse.unquote(match.group(1)) if match else url
        filename = urllib.parse.urlsplit(plugin_url).path.rsplit("/", 1)[-1]
        if not FILENAME_RE.fullmatch(filename):
            raise DiscoverError(f"索引条目不合规：{url!r}，中止")
        if filename.lower() in plugins:
            raise DiscoverError(f"索引里有重名插件：{filename}，中止")
        plugins[filename.lower()] = (filename, plugin_url)
    return plugins


def check_plugin_url(filename, plugin_url):
    parts = urllib.parse.urlsplit(plugin_url)
    if (parts.scheme != "https" or parts.netloc != "hub.kelee.one"
            or parts.path != f"/plugins/{filename}"
            or parts.query or parts.fragment):
        raise DiscoverError(
            f"{filename} 地址不在白名单内：{plugin_url!r}，"
            "只认 https://hub.kelee.one/plugins/<文件名>，拦截中止"
        )


def read_conf(text):
    known = {}
    outputs = set()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        output, _, url = stripped.partition("|")
        filename = url.strip().rsplit("/", 1)[-1]
        known[filename.lower()] = filename
        outputs.add(output.strip().lower())
    return known, outputs


def read_excluded():
    # 每行一个 .lpx 文件名；BOM/行内注释/完整 URL/缺后缀等不合规写法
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
        if "plugin=" in line:
            line = urllib.parse.unquote(line.split("plugin=", 1)[1].split("&")[0])
            reasons.append("导入链接")
        if "://" in line:
            line = urllib.parse.unquote(
                urllib.parse.urlsplit(line).path.rsplit("/", 1)[-1]
            )
            reasons.append("完整 URL")
        elif "/" in line:
            line = urllib.parse.unquote(line.rsplit("/", 1)[-1])
            reasons.append("带路径")
        if "?" in line:
            line = line.split("?", 1)[0]
            reasons.append("带查询串")
        if line.lower().endswith((".sgmodule", ".plugin", ".txt")):
            print(
                f"::warning::{EXCLUDED}:{lineno} 排除名单格式不合规：{original!r}，"
                "应写 .lpx 源插件文件名，本行不命中，已跳过"
            )
            continue
        if not line.lower().endswith(".lpx"):
            line += ".lpx"
            reasons.append("缺 .lpx 后缀已补")
        if not FILENAME_RE.fullmatch(line):
            print(
                f"::warning::{EXCLUDED}:{lineno} 排除名单格式不合规：{original!r}，"
                "不是 .lpx 文件名，本行不命中，已跳过"
            )
            continue
        if reasons:
            print(
                f"::warning::{EXCLUDED}:{lineno} 排除名单格式不合规"
                f"（{'、'.join(reasons)}）：{original!r}，已规范化为 {line}"
            )
        excluded.add(line.lower())
    return excluded


def output_name(filename):
    if filename.endswith("_remove_ads.lpx"):
        return filename[: -len("_remove_ads.lpx")] + "_ads.sgmodule"
    return filename[: -len(".lpx")] + ".sgmodule"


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


def main():
    report_only = "--report-only" in sys.argv[1:]
    conf_text = CONF.read_text(encoding="utf-8")
    known, outputs = read_conf(conf_text)
    excluded = read_excluded()
    try:
        plugins = parse_index(fetch_index())
        if len(plugins) < len(known) * 0.8:
            raise DiscoverError(
                f"索引条目骤减：{len(plugins)} 条，清单已有 {len(known)} 条，中止"
            )
        candidates = [
            plugins[key]
            for key in sorted(plugins)
            if key not in known and key not in excluded
        ]
        if len(candidates) > MAX_NEW:
            raise DiscoverError(
                f"一次新增 {len(candidates)} 个，超过上限 {MAX_NEW}，疑似索引异常，中止"
            )
        seen_outputs = {}
        for filename, plugin_url in candidates:
            check_plugin_url(filename, plugin_url)
            output = output_name(filename)
            if output.lower() in seen_outputs:
                raise DiscoverError(
                    f"候选互撞：{seen_outputs[output.lower()]} 与 {filename} "
                    f"都映射到 {output}，中止不写清单"
                )
            seen_outputs[output.lower()] = filename
            if output.lower() in outputs:
                raise DiscoverError(
                    f"{filename} 输出文件名 {output} 已存在，中止"
                )
    except DiscoverError as exc:
        print(f"::error::{exc}")
        return 1

    gone = [known[key] for key in sorted(known) if key not in plugins]
    if gone:
        print(f"索引里已消失 {len(gone)} 个（只报告，不删清单）：{'、'.join(gone)}")
    skipped = [plugins[key][0] for key in sorted(plugins)
               if key not in known and key in excluded]
    if skipped:
        print(f"排除名单跳过 {len(skipped)} 个：{'、'.join(skipped)}")

    added = []
    if candidates and not report_only:
        for filename, plugin_url in candidates:
            conf_text = insert_conf_line(conf_text, output_name(filename), plugin_url)
            added.append(filename)
        write_atomic(CONF, conf_text)
    for filename, _ in candidates:
        action = "候选新增（report-only，未写清单）" if report_only else "新增插件"
        print(f"{action} {filename} -> {output_name(filename)}")
    if not candidates:
        print(f"无新增插件，清单共 {len(known)} 个")
    elif added:
        print(f"清单更新：新增 {len(added)} 个，共 {len(known) + len(added)} 个")

    output_env = os.environ.get("GITHUB_OUTPUT")
    if output_env:
        with open(output_env, "a", encoding="utf-8") as handle:
            handle.write(f"discovered_count={len(added)}\n")
            handle.write(f"candidate_count={len(candidates)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
