#!/usr/bin/env python3
# myblockads_sources 离线测试：代理软件栏解析、按平台筛选、写错中止

import tempfile
from pathlib import Path

import myblockads_sources as mod

# 空白 / all 进全部已实现平台，skip 不进任何平台
assert mod.parse_platforms("", 1) == {"surge", "loon"}
assert mod.parse_platforms("all", 1) == {"surge", "loon"}
assert mod.parse_platforms("skip", 1) == set()
# 逗号列表只进列出的，大小写和空格不敏感
assert mod.parse_platforms("surge,loon", 1) == {"surge", "loon"}
assert mod.parse_platforms(" Surge ", 1) == {"surge"}
assert mod.parse_platforms("loon", 1) == {"loon"}
# -平台名 表示除该平台外都进
assert mod.parse_platforms("-loon", 1) == {"surge"}
assert mod.parse_platforms("-surge", 1) == {"loon"}

for bad in ("stash", "surge,stash", "surge,-loon", "surge,surge",
            "all,surge", "skip,loon", "-surge,-loon", "surge,"):
    try:
        mod.parse_platforms(bad, 7)
    except mod.MergeError as exc:
        assert "第 7 行" in str(exc), (bad, exc)
    else:
        raise AssertionError(f"应中止却通过：{bad}")


def write_conf(repo, text):
    conf = repo / ".github/myblockads-sources.conf"
    conf.parent.mkdir(parents=True, exist_ok=True)
    conf.write_text(text, encoding="utf-8")


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    (repo / "Surge").mkdir()
    (repo / "Surge/a.sgmodule").write_text("# a\n", encoding="utf-8")
    write_conf(repo, """# 注释
丙 | bing | Surge/missing2.sgmodule | skip
丁 | ding | https://example.com/d.sgmodule
甲 | jia | Surge/a.sgmodule | surge,loon
乙 | yi | Surge/missing.sgmodule | loon
""")
    # Surge 只拿丁和甲；乙是 Loon 专属、来源文件不存在也不卡 Surge
    assert [a for a, _, _ in mod.load_sources(repo, "surge")] == ["丁", "甲"]
    # Loon 拿丁、甲、乙；丙 skip 两边都不进
    assert [a for a, _, _ in mod.load_sources(repo, "loon")] == ["丁", "甲", "乙"]

    # 未知平台名报行号中止，不静默丢软件
    write_conf(repo, "甲 | jia | Surge/a.sgmodule | surge,quantumultx\n")
    try:
        mod.load_sources(repo, "surge")
    except mod.MergeError as exc:
        assert "第 1 行" in str(exc) and "quantumultx" in str(exc), exc
    else:
        raise AssertionError("未知平台名应中止")

    # 第五栏 Loon 原生来源：Loon 拿原版插件，Surge 仍拿模块
    write_conf(repo, """甲 | jia | https://example.com/a.sgmodule | surge,loon | https://example.com/a.plugin
乙 | yi | Surge/a.sgmodule | surge
""")
    assert mod.load_sources(repo, "surge")[0][2].endswith("a.sgmodule")
    assert mod.load_sources(repo, "loon")[0][2].endswith("a.plugin")
    # 写了 Loon 来源但没选 loon，中止
    write_conf(repo, "甲 | jia | Surge/a.sgmodule | surge | https://example.com/a.plugin\n")
    try:
        mod.load_sources(repo, "surge")
    except mod.MergeError as exc:
        assert "没选 loon" in str(exc), exc
    else:
        raise AssertionError("Loon 来源与平台栏不一致应中止")

print("myblockads_sources 测试通过")
