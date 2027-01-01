#!/usr/bin/env python3
# 从 Ads_Block.list 提取小米相关域名，生成 AdGuard Home 格式规则
# Ruleset/Surge/Block/XiaoMi-AdGuardHome.txt（||域名^，含子域名）。
# 主体取小米生态后缀（xiaomi.com/.net、mi.com、miui.com、hpplay 等），父子域名去重；
# 电视统计、旧 XiaoMi.list 存活条目与外部清单（AdRules、FTPrivacy、GoodbyeAds、
# domain-list-community @ads）核对出的条目不在 Ads_Block 里，静态补充在下方常量，
# 已被主体父域名覆盖的补充条目自动跳过。通用统计（bugly/umeng 等）不收，
# 米家 IoT（api.io.mi.com）等功能域名不收。
# 内容无变化时不改文件（含更新时间），避免无意义提交。

import os
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

SOURCE = Path("Ruleset/Surge/Block/Ads_Block.list")
TARGET = Path("Ruleset/Surge/Block/XiaoMi-AdGuardHome.txt")

# 主体数量熔断：低于此数视为 Ads_Block 异常，中止并保留旧文件
MIN_MAIN = 30

ECOSYSTEM_SUFFIXES = (
    "xiaomi.com", "xiaomi.net", "mi.com", "mi-img.com", "miui.com",
    "hpplay.cn", "hpplay.com.cn", "xiaomixiaoai.com", "huami.com",
)
# 外部清单确认的父域名：Ads_Block 只有其子域，合并进主体后子域自动去重
PARENT_DOMAINS = {
    "mistat.xiaomi.com",
    "stat.xiaomi.com",
    "xlmc.sec.miui.com",
}
# 不在生态后缀内、但确属小米电视/投屏的域名
EXTRA_DOMAINS = {
    "ad.pandora.tv",
    "hpplay.cdn.cibn.cc",
    "tc.vpubmi.com",
    "xiaomi-dtv.m.cn.miaozhen.com",
    "xiaomiir.yaokantv.com",
}
# 电视统计补充：Ads_Block 里有整域规则，这里只取小米电视相关子域
TV_SUPPLEMENT = [
    "g.dtv.cn.miaozhen.com",
    "kuyun.com",
    "t7z.cupid.ptqy.gitv.tv",
]
# 旧 XiaoMi.list 存活补充：不在 Ads_Block 中，失效域名已剔除
OLD_SUPPLEMENT = [
    "api.hpplay.com.cn",
    "ftp.hpplay.com.cn",
    "leboapi.hpplay.com.cn",
    "mishop.pandora.xiaomi.com",
    "rp.hpplay.com.cn",
    "userapi.hpplay.com.cn",
]
# 外部清单补充：2027-01-01 与 AdRules、FTPrivacy、GoodbyeAds Xiaomi、
# domain-list-community @ads、小米电视实测日志，及 HaGeZi Pro、anti-AD、
# 217heidai、AdGuard SDNS、HaGeZi Native Xiaomi、miTVhosts 对账后，
# 经 DNS 存活核对的广告/统计域名（电视 pandora/gitv 推广与统计为主）；
# 账号、云服务、推送、聊天、应用下载等功能域名不收
EXTERNAL_SUPPLEMENT = [
    "3rdupgrade.pandora.xiaomi.com",
    "a.union.xiaomi.com",
    "activity.hybrid.xiaomi.com",
    "ad.quickapp.hybrid.xiaomi.com",
    "admaster.com.cn",
    "ads.mi.com",
    "adx.tv.mi.com",
    "analytics.ff.avast.sec.miui.com",
    "api-analytics-cn.huami.com",
    "api-analytics-de.huami.com",
    "api-analytics-us.huami.com",
    "api-analytics.huami.com",
    "api-rec.stellar.intl.miui.com",
    "api.activity.browser.intl.miui.com",
    "api.ads.xiaomi.com",
    "api.aurogon.intl.miui.com",
    "api.comm.miui.com",
    "api.hybrid.xiaomi.com",
    "api.launcher.intl.miui.com",
    "api.sec.miui.com",
    "api.vip.miui.com",
    "app-analytics-de.huami.com",
    "app-analytics-us.huami.com",
    "app-analytics.huami.com",
    "app.znds.com",
    "appstore.cdn.pandora.xiaomi.com",
    "appstore.pandora.xiaomi.com",
    "appstore.ptmi.gitv.tv",
    "bossadmin.pandora.xiaomi.com",
    "box.pandora.xiaomi.com",
    "bsp.sasdc.pandora.xiaomi.com",
    "bugreport.xiaomi.net",
    "c3mini.pandora.xiaomi.com",
    "cc2.sys.miui.com",
    "cdn-exp-sg-recommend.pt.xiaomi.com",
    "comc4l7.pandora.xiaomi.com",
    "cupid.ptqy.gitv.tv",
    "data.game.xiaomi.com",
    "event.mi.com",
    "events.miui.com",
    "feed.browser.intl.miui.com",
    "feedback.miui.com",
    "gallery.cdn.pandora.xiaomi.com",
    "gallery.pandora.xiaomi.com",
    "gstat.pandora.xiaomi.com",
    "h5.tv.mi.com",
    "hd.browser.miui.com",
    "hook.gitv.pandora.xiaomi.com",
    "hot.browser.intl.miui.com",
    "httpdns.browser.miui.com",
    "image.cdn.pandora.xiaomi.com",
    "info.analysis.kp.sec.miui.com",
    "ip.ptqy.gitv.tv",
    "jupiter.intl.sys.miui.com",
    "jupiter.rus.sys.miui.com",
    "jupiter.sys.miui.com",
    "kan.znds.com",
    "lebo.cn",
    "live.miphone.pandora.xiaomi.com",
    "log-abroad.avlyun.sec.miui.com",
    "log.youpin.mi.com",
    "mantual.pandora.xiaomi.com",
    "media.pre.pandora.xiaomi.com",
    "mi4crawler.pandora.xiaomi.com",
    "miaozhen.com",
    "milink.pandora.xiaomi.com",
    "misc.in.duokanbox.com",
    "misc.pandora.xiaomi.com",
    "mishop.cdn.pandora.xiaomi.com",
    "mistat.india.xiaomi.com",
    "mistat.intl.xiaomi.com",
    "mistat.rus.xiaomi.com",
    "mob.pandora.xiaomi.com",
    "mon.be.xiaomi.com",
    "mqs-log.miui.com",
    "msg.ptqy.gitv.tv",
    "msg.video.ptqy.gitv.tv",
    "msg2.video.ptqy.gitv.tv",
    "msga.ptqy.gitv.tv",
    "nav.browser.miui.com",
    "netcheck.pandora.xiaomi.com",
    "nl.rcd.ptqy.gitv.tv",
    "openapi.shafa.com",
    "ottl7-l2.pandora.xiaomi.com",
    "pandora.mi.com",
    "pb.bi.gitv.tv",
    "pi.ias.xiaomi.com",
    "preload.xiaomi.com",
    "prism.pandora.tv",
    "ptmi.gitv.pandora.xiaomi.com",
    "pull.mitv.pandora.xiaomi.com",
    "puma-api.ptqy.gitv.tv",
    "r.browser.intl.miui.com",
    "r.sg.sec.miui.com",
    "redirect.pandora.xiaomi.com",
    "sdk-cache.video.ptqy.gitv.tv",
    "sdk.ptqy.gitv.tv",
    "sdkconfig.eu.xiaomi.com",
    "sdkconfig.india.xiaomi.com",
    "sdkconfig.intl.xiaomi.com",
    "sdkconfig.rus.xiaomi.com",
    "sdkconfig.xiaomi.com",
    "secure.report.iss.xiaomi.com",
    "sentry.pay.xiaomi.com",
    "sentry.sec.miui.com",
    "shop.pandora.xiaomi.com",
    "si.ptqy.gitv.tv",
    "ssp.xiaomi.com",
    "stat.duokanbox.com",
    "stat.miui.com",
    "stat.www.xiaomi.com",
    "static.ptqy.gitv.tv",
    "stats-fm.music.xiaomi.com",
    "sys.tv.india.xiaomi.com",
    "t.app.xiaomi.com",
    "time.video.ptqy.gitv.tv",
    "tjqonline.cn",
    "tracker-preview.ai.xiaomi.com",
    "tv.global.mi.com",
    "tv.weixin.pandora.xiaomi.com",
    "tvboss.pandora.xiaomi.com",
    "upgrade.pandora.xiaomi.com",
    "w.pandora.xiaomi.com",
    "wd.znds.com",
    "web-analytics.huami.com",
    "wtradv.market.xiaomi.com",
    "zndsssp.dangbei.net",
]
# 应用商店 CDN：旧清单条目，拦截可能影响应用下载，单独成段方便整段删除
MARKET_CDN = [f"f{i}.market.mi-img.com" for i in range(1, 6)] + [
    f"f{i}.market.xiaomi.com" for i in range(1, 6)
]

RULE_RE = re.compile(r"^DOMAIN(?:-SUFFIX)?,([^,\s]+)")


def subsumed(domain, pool):
    parts = domain.split(".")
    return any(".".join(parts[i:]) in pool for i in range(1, len(parts) - 1))


def extract_main(text):
    domains = set()
    for line in text.splitlines():
        m = RULE_RE.match(line.strip())
        if not m:
            continue
        domain = m.group(1).lower()
        if domain in EXTRA_DOMAINS or any(
            domain == s or domain.endswith("." + s) for s in ECOSYSTEM_SUFFIXES
        ):
            domains.add(domain)
    return sorted(d for d in domains if not subsumed(d, domains))


def build_sections(main):
    sections = [("Ads_Block 提取", main)]
    covered = set(main)
    for title, supplement in (
        ("电视统计补充", TV_SUPPLEMENT),
        ("旧清单存活补充", OLD_SUPPLEMENT),
        ("外部清单补充", EXTERNAL_SUPPLEMENT),
        ("应用商店 CDN（旧清单条目，拦截可能影响应用下载，不需要可删本段）", MARKET_CDN),
    ):
        kept = [d for d in supplement if d not in covered and not subsumed(d, covered)]
        covered.update(kept)
        if kept:
            sections.append((title, kept))
    return sections


def render(sections, ts):
    total = sum(len(domains) for _, domains in sections)
    lines = [
        "! 规则名称: XiaoMi-AdGuardHome",
        "! 规则说明: 小米电视、智能家居及 MIUI 广告/统计域名，AdGuard Home 格式",
        "! 仓库作者: thNylHx",
        "! 仓库地址: https://github.com/thNylHx/Tools",
        f"! 规则数量: {total}",
        f"! 更新时间: {ts}",
        "! 来源: Ads_Block.list 小米相关规则提取，另补电视统计、父域名、应用商店 CDN 段（可整段删）与外部清单对账条目；对账时已失效的未收录",
    ]
    for title, domains in sections:
        lines += ["", f"! ===== {title} ====="]
        lines += [f"||{d}^" for d in domains]
    return "\n".join(lines) + "\n", total


def body_of(text):
    # 去掉头部字段行，只比正文，更新时间变化不算内容变化
    return [l for l in text.splitlines() if not l.startswith("! 规则") and
            not l.startswith("! 仓库") and not l.startswith("! 更新时间") and
            not l.startswith("! 来源")]


def main(source=SOURCE, target=TARGET):
    if not source.is_file() or source.stat().st_size == 0:
        print(f"::error::缺少已清洗的 {source}", file=sys.stderr)
        return 1
    extracted = extract_main(source.read_text(encoding="utf-8"))
    merged = set(extracted) | PARENT_DOMAINS
    main_domains = sorted(d for d in merged if not subsumed(d, merged))
    if len(main_domains) < MIN_MAIN:
        print(
            f"::error::小米相关域名只提取到 {len(main_domains)} 条"
            f"（低于熔断值 {MIN_MAIN}），疑似 Ads_Block 异常，中止以保留旧文件",
            file=sys.stderr,
        )
        return 1
    sections = build_sections(main_domains)
    ts = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")
    content, total = render(sections, ts)
    if target.is_file() and body_of(target.read_text(encoding="utf-8")) == body_of(content):
        print(f"{target} 内容无变化，保留原文件（{total} 条规则）")
        return 0
    fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp, target)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    print(f"已生成 {target}（{total} 条规则）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
