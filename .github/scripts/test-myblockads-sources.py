#!/usr/bin/env python3
# myblockads_sources 离线测试：平台|来源成对解析、按平台筛选、写错中止

import tempfile
from pathlib import Path

import myblockads_sources as mod


def write_conf(repo, text):
    conf = repo / ".github/myblockads-sources.conf"
    conf.parent.mkdir(parents=True, exist_ok=True)
    conf.write_text(text, encoding="utf-8")


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    (repo / "Surge").mkdir()
    (repo / "Loon").mkdir()
    (repo / "Surge/a.sgmodule").write_text("# a\n", encoding="utf-8")
    (repo / "Loon/a.plugin").write_text("# a\n", encoding="utf-8")
    write_conf(repo, """# 注释
丙 | bing | skip
丁 | ding | surge | https://example.com/d.sgmodule | loon | https://example.com/d.plugin
甲 | jia | surge | Surge/a.sgmodule | loon | Loon/a.plugin
乙 | yi | loon | https://example.com/y.plugin
""")
    # Surge 只拿丁和甲，来源是各自的 surge 来源
    surge = mod.load_sources(repo, "surge")
    assert [a for a, _, _ in surge] == ["丁", "甲"]
    assert surge[1][2] == "Surge/a.sgmodule"
    # Loon 拿丁、甲、乙；丙 skip 不进
    loon = mod.load_sources(repo, "loon")
    assert [a for a, _, _ in loon] == ["丁", "甲", "乙"]
    assert loon[1][2] == "Loon/a.plugin"

    for bad, frag in (
        ("甲 | jia | quantumultx | Surge/a.sgmodule\n", "quantumultx"),
        ("甲 | jia | surge | Surge/a.sgmodule | surge | Surge/a.sgmodule\n", "重复"),
        ("甲 | jia | surge\n", "成对"),
        ("甲 | jia | surge | ../a.sgmodule\n", "路径不对"),
        ("甲 | jia | surge | Surge/missing.sgmodule\n", "不存在"),
    ):
        write_conf(repo, bad)
        try:
            mod.load_sources(repo, "surge")
        except mod.MergeError as exc:
            assert frag in str(exc), (bad, exc)
        else:
            raise AssertionError(f"应中止却通过：{bad}")

print("myblockads_sources 测试通过")
