#!/usr/bin/env python3
# 把来源清单里的 Loon 插件经本地 Script-Hub beta 转成 Surge 模块
# 用法：先起 Script-Hub beta 服务，再运行 convert-loon.py <清单> <输出目录>
# 退出码：0 全部成功，2 部分失败（成功的已落盘），1 全部失败或清单有误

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
    r"MITM|Panel|General|Host)\]",
    re.M,
)


def read_conf():
    sources = []
    seen = set()
    for lineno, line in enumerate(CONF.read_text(encoding="utf-8").splitlines(), 1):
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


def convert_one(name, url):
    dest = OUTPUT_DIR / name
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
    # 与现有文件逐字一致就不用再校验（个别插件转换后只有头部，如 DNS防泄露）
    if dest.exists() and dest.read_bytes() == data:
        return name, "same"
    text = data.decode("utf-8", errors="replace")
    # 校验：有名称、有 section、大小没骤降，拦错误页和残缺产物
    if "#!name=" not in text or not SECTION_RE.search(text):
        return fail_or_deleted(name, url, dest)
    if dest.exists():
        old_size = dest.stat().st_size
        if old_size > 0 and len(data) * 2 < old_size:
            return name, "fail"
    existed = dest.exists()
    dest.write_bytes(data)
    return name, "updated" if existed else "added"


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
        f"转换完成：成功 {ok}/{len(sources)}，新增 {len(added)}，"
        f"更新 {len(updated)}，删除 {len(deleted)}，失败 {len(failed)}"
    )
    for name in failed:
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

    if ok == 0:
        return 1
    if failed:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
