#!/usr/bin/env python3
# 按 ikelee-sources.conf 和 Surge/ikelee/ 里的模块重生成 Surge/ikelee/README.md
# Convert-Loon 每天转换完 ikelee 后运行，模块增删、改名后表格自动跟上，不用手动维护
# 用法：update-ikelee-readme.py [来源清单] [模块目录]
# 退出码：0 成功，1 清单有误或一个模块都找不到（README 不动）

import os
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parents[2]
CONF = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / ".github/ikelee-sources.conf"
MODULE_DIR = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "Surge/ikelee"
NAME_RE = re.compile(r"^#!name[^\S\n]*=[^\S\n]*(.+)$", re.MULTILINE)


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
        if name in seen:
            raise SystemExit(f"{CONF}:{lineno} 输出文件名重复：{name}")
        seen.add(name)
        sources.append((name, url))
    if not sources:
        raise SystemExit(f"{CONF} 里没有来源")
    return sources


def app_name(module_path):
    text = module_path.read_text(encoding="utf-8-sig", errors="replace")
    match = NAME_RE.search(text)
    if not match:
        return module_path.stem
    name = re.sub(r"去广告$", "", match.group(1).strip()).strip()
    return (name or module_path.stem).replace("|", "\\|")


def main():
    sources = read_conf()
    rows = []
    missing = []
    for name, url in sources:
        local = MODULE_DIR / name
        if not local.exists():
            missing.append(name)
            continue
        plugin = unquote(url.rsplit("/", 1)[-1]).replace("|", "\\|")
        rows.append((name.replace("|", "\\|"), app_name(local), plugin))
    if not rows:
        print("::error::ikelee 模块一个都找不到，README 不动")
        return 1
    rows.sort(key=lambda row: row[0].lower())
    orphans = sorted(
        p.name for p in MODULE_DIR.glob("*.sgmodule")
        if p.name not in {name for name, _url in sources}
    )
    for name in missing:
        print(f"::warning::{name} 清单里有、本地没有，不进 README")
    for name in orphans:
        print(f"::warning::{name} 本地有、清单里没有，不进 README")

    lines = [
        "# ikelee（iKeLee）Surge 模块",
        "",
        (
            f"ikelee 的 {len(rows)} 个 Surge 模块，由 Actions 每天把 "
            "[kelee.one](https://kelee.one/) 的 Loon 插件经 Script-Hub **beta** "
            "转换成 Surge 模块。来源清单在 `.github/ikelee-sources.conf`，"
            "加删来源改清单；不要手动改本目录文件，改了会被下次同步覆盖。"
        ),
        "",
        "| 模块 | 应用 | 源插件 |",
        "|---|---|---|",
    ]
    lines += [f"| {name} | {app} | {plugin} |" for name, app, plugin in rows]
    lines += [
        "",
        "说明：",
        "",
        (
            "- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，"
            "每天香港时间 02:07，也可手动触发），单个转换失败保留旧版，"
            "上游插件删除会自动删本地模块；从清单删来源时，"
            "手动删本目录里对应的旧文件。"
        ),
        "- 未逐个真机测试。",
        "",
    ]
    text = "\n".join(lines)
    readme = MODULE_DIR / "README.md"
    if readme.exists() and readme.read_text(encoding="utf-8") == text:
        print(f"ikelee README 无变化（{len(rows)} 个模块）")
    else:
        write_atomic(readme, text)
        print(f"ikelee README 已更新（{len(rows)} 个模块）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
