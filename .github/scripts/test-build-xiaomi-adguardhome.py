#!/usr/bin/env python3
# build-xiaomi-adguardhome.py 离线测试：提取口径、父子去重、补充过滤、无变化不改文件

import importlib.util
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "build_xiaomi", Path(__file__).with_name("build-xiaomi-adguardhome.py")
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

SAMPLE = """# 规则名称: Ads_Block
DOMAIN,api.ad.xiaomi.com
DOMAIN-SUFFIX,ad.xiaomi.com
DOMAIN-SUFFIX,ad.mi.com
DOMAIN,alog.umeng.com
DOMAIN-SUFFIX,duomi.com
DOMAIN-SUFFIX,hpplay.cn
DOMAIN,sdkauth.hpplay.cn
DOMAIN-SUFFIX,xiaomi-dtv.m.cn.miaozhen.com
DOMAIN-SUFFIX,tracking.miui.com
URL-REGEX,^https://ad\\.xiaomi\\.com/
"""

main = mod.extract_main(SAMPLE)
assert main == [
    "ad.mi.com",
    "ad.xiaomi.com",
    "hpplay.cn",
    "tracking.miui.com",
    "xiaomi-dtv.m.cn.miaozhen.com",
], main

sections = mod.build_sections(main + ["hpplay.com.cn", "kuyun.com"])
titles = [t for t, _ in sections]
assert titles[0] == "Ads_Block 提取"
# kuyun.com 已在主体，电视补充里不再重复；hpplay.com.cn 父域覆盖旧补充的 hpplay 子域
tv = dict(sections)["电视统计补充"]
assert "kuyun.com" not in tv and "t7z.cupid.ptqy.gitv.tv" in tv, tv
old = dict(sections)["旧清单存活补充"]
assert old == ["mishop.pandora.xiaomi.com"], old

content, total = mod.render(sections, "2027-01-01 00:00:00")
assert f"! 规则数量: {total}" in content
assert "||ad.xiaomi.com^\n" in content

with tempfile.TemporaryDirectory() as td:
    src = Path(td) / "Ads_Block.list"
    out = Path(td) / "XiaoMi-AdGuardHome.txt"
    # 主体不足熔断：不生成文件
    src.write_text(SAMPLE, encoding="utf-8")
    assert mod.main(src, out) == 1 and not out.exists()
    # 主体充足：生成后重跑无变化，文件内容与时间戳保持不变
    filler = "\n".join(f"DOMAIN-SUFFIX,ad{i}.xiaomi.com" for i in range(40))
    src.write_text(SAMPLE + filler + "\n", encoding="utf-8")
    assert mod.main(src, out) == 0
    first = out.read_text(encoding="utf-8")
    assert mod.main(src, out) == 0
    assert out.read_text(encoding="utf-8") == first

print("build-xiaomi-adguardhome 离线测试通过")
