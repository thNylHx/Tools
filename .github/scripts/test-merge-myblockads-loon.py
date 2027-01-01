#!/usr/bin/env python3
# merge-myblockads-loon 离线测试：YouTube 参数中文说明、未登记参数不受影响

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "loon_merge", Path(__file__).with_name("merge-myblockads-loon.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

sections = mod.parse(
    "YouTube", mod.fetch("YouTube", "Surge/zhiaon/youtube-adblock.sgmodule"))
names = mod.argument_names("YouTube", sections)
lines = mod.transform("YouTube", "Argument", sections["Argument"], names)
assert len(lines) == 8, lines
for line in lines:
    # 参数名保留英文原名加软件名前缀，tag/desc 换成中文
    assert line.startswith("YouTube_"), line
    assert "tag=YouTube-" in line and "desc=" in line, line
    tag_desc = line.split("tag=", 1)[1]
    assert any("\u4e00" <= ch <= "\u9fff" for ch in tag_desc), line
assert lines[0].startswith(
    "YouTube_background_playback=switch,false,true,tag=YouTube-后台播放"), lines[0]

# 没登记中文说明的软件：只加参数名和显示名前缀，其余原样
other = mod.transform(
    "知乎", "Argument", ["foo=switch,false,true,tag=foo, desc=foo"], ["foo"])
assert other == ["知乎_foo=switch,false,true,tag=知乎-foo, desc=foo"], other

print("merge-myblockads-loon 测试通过")
