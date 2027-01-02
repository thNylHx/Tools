#!/usr/bin/env python3
# MyBlockads 来源清单共享解析：Surge / Loon 合并脚本共用一份
# .github/myblockads-sources.conf，每行：
#   软件名 | 拼音排序键 | 平台 | 来源 [| 平台 | 来源 ...]
# 平台 surge / loon 各写一份自己的来源，只进哪个平台就只写哪一对；
# 只登记不合并写：软件名 | 拼音排序键 | skip
# 新增代理软件只在这里的注册表登记，再加该平台的合并脚本。

import re
from pathlib import Path

# 已实现平台注册表：清单里只能写这里登记过的名字，写错中止合并
PLATFORMS = ("surge", "loon")


class MergeError(Exception):
    pass


def parse_pairs(fields, lineno):
    # fields[2:] -> {平台: 来源}；skip 返回空 dict
    rest = fields[2:]
    if rest == ["skip"]:
        return {}
    if len(rest) % 2 or not rest:
        raise MergeError(
            f"myblockads-sources.conf 第 {lineno} 行格式不对，"
            f"应为 平台 | 来源 成对写：{' | '.join(fields)}"
        )
    pairs = {}
    for i in range(0, len(rest), 2):
        platform, source = rest[i].lower(), rest[i + 1]
        if platform not in PLATFORMS:
            raise MergeError(
                f"myblockads-sources.conf 第 {lineno} 行未知代理软件：{rest[i]}"
                f"（已登记：{', '.join(PLATFORMS)}）"
            )
        if platform in pairs:
            raise MergeError(
                f"myblockads-sources.conf 第 {lineno} 行代理软件重复：{platform}"
            )
        if not source:
            raise MergeError(
                f"myblockads-sources.conf 第 {lineno} 行 {platform} 来源是空的"
            )
        if not source.startswith("https://"):
            path = Path(source)
            if path.is_absolute() or ".." in path.parts:
                raise MergeError(
                    f"myblockads-sources.conf 第 {lineno} 行来源路径不对：{source}"
                )
        pairs[platform] = source
    return pairs


def load_sources(repo, platform):
    # 读清单，只返回写了 platform 那一对的软件 [(软件名, 排序键, 来源), ...]
    # 排序、重名、平台名对全部行校验；本地来源文件只在被本平台选中时才校验存在，
    # 单平台软件的来源缺失不卡住其他平台合并
    if platform not in PLATFORMS:
        raise MergeError(f"未登记的代理软件：{platform}（已登记：{', '.join(PLATFORMS)}）")
    repo = Path(repo)
    conf = repo / ".github/myblockads-sources.conf"
    apps = []
    seen_apps = set()
    seen_keys = set()
    keys = []
    for lineno, raw in enumerate(
        conf.read_text(encoding="utf-8-sig").splitlines(), start=1
    ):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split("|")]
        if len(fields) < 3 or not all(fields[:2]):
            raise MergeError(f"{conf.name} 第 {lineno} 行格式不对：{raw}")
        app, key = fields[:2]
        pairs = parse_pairs(fields, lineno)
        if not re.fullmatch(r"[A-Za-z0-9]+", key):
            raise MergeError(f"{conf.name} 第 {lineno} 行排序键不对：{key}")
        if app in seen_apps or key.lower() in seen_keys:
            raise MergeError(f"{conf.name} 第 {lineno} 行软件名或排序键重复：{app}")
        seen_apps.add(app)
        seen_keys.add(key.lower())
        keys.append(key.lower())
        if platform in pairs:
            source = pairs[platform]
            if not source.startswith("https://") and not (repo / source).is_file():
                raise MergeError(f"{app} 的 {platform} 来源文件不存在：{source}")
            apps.append((app, key, source))
    if keys != sorted(keys):
        raise MergeError(f"{conf.name} 没按拼音排序键排好，中止")
    if not apps:
        raise MergeError(f"{conf.name} 没有要合并进 {platform} 的来源，中止")
    return apps
