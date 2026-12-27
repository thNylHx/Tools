# zhiaon Surge 模块

zhiaon 的 49 个 Surge 模块，由 Actions 自动同步上游 [zhiaon/Modules](https://github.com/zhiaon/Modules) 的 .sgmodule 文件。上游新增、更新、删除会自动同步到这里，不要手动改本目录文件，改了会被下次同步覆盖或删除。

| 模块 | 名称 | 上游路径 |
|---|---|---|
| adguard-safari-unlock.sgmodule | AdGuard Safari 扩展解锁 | adguard-safari-unlock.sgmodule |
| api-balance-overview.sgmodule | API余额总览 | api-balance-overview.sgmodule |
| apple-push-proxy.sgmodule | Apple 推送代理 | apple-push-proxy.sgmodule |
| appstore-price-alert.sgmodule | App Store降价提醒 | appstore-price-alert.sgmodule |
| baidu-tieba-checkin.sgmodule | 百度贴吧签到 | baidu-tieba-checkin.sgmodule |
| bili-checkin.sgmodule | B站签到 | bili-checkin.sgmodule |
| caiyun-weather.sgmodule | 彩云天气VIP解锁 | caiyun-weather.sgmodule |
| cf-ip-optimizer.sgmodule | CF IP 优选工具 | cf-ip-optimizer.sgmodule |
| chatgpt-status-panel.sgmodule | ChatGPT 状态面板 | chatgpt-status-panel.sgmodule |
| coolapk.sgmodule | 酷安去广告 | coolapk.sgmodule |
| dns-split-cn.sgmodule | 国内外DNS分流 | dns-split-cn.sgmodule |
| dnsrefresh.sgmodule | DNS 清理缓存 | dnsrefresh.sgmodule |
| DomainCollector.sgmodule | Surge域名规则采集器 | DomainCollector.sgmodule |
| dual-ip.sgmodule | 双出口 IP 面板 | dual-ip.sgmodule |
| earthquake-alert.sgmodule | 地震速报（中国地震台网） | earthquake-alert.sgmodule |
| episode-watch.sgmodule | 追更提醒 | episode-watch.sgmodule |
| exchange-rates.sgmodule | 汇率显示面板 | exchange-rates.sgmodule |
| fanqie.sgmodule | 番茄小说去广告 | fanqie.sgmodule |
| github-429-zh-hant.sgmodule | GitHub 429 繁中修复 | github-429-zh-hant.sgmodule |
| going-out-weather.sgmodule | 出门天气卡 | going-out-weather.sgmodule |
| heiliao-adblock.sgmodule | 黑料不打烊净化 | heiliao-adblock.sgmodule |
| hongguo.sgmodule | 红果短剧去广告 | hongguo.sgmodule |
| ikuuu.sgmodule | iKuuu 每日签到 | ikuuu.sgmodule |
| ipinfo.sgmodule | 网络IP信息 | ipinfo.sgmodule |
| ippurity.sgmodule | IP纯净度 | ippurity.sgmodule |
| jichang.sgmodule | 机场流量 | jichang.sgmodule |
| maoyan.sgmodule | 猫眼票房与影讯 | maoyan.sgmodule |
| memory-traffic.sgmodule | 内存流量Tailscale实时监控 | memory-traffic.sgmodule |
| network-info.sgmodule | 网络信息 𝕏 | network-info.sgmodule |
| nodeseek-checkin.sgmodule | NodeSeek签到 | nodeseek-checkin.sgmodule |
| pako-adblock.sgmodule | PAKO 自用去广告 | pako-adblock.sgmodule |
| pdd-checkin-points.sgmodule | 拼多多打卡积分 | pdd-checkin-points.sgmodule |
| pinduoduo.sgmodule | 拼多多去广告 | pinduoduo.sgmodule |
| pingme-auto.sgmodule | PingMe 自动助手 | pingme-auto.sgmodule |
| qimao.sgmodule | 七猫小说去广告 | qimao.sgmodule |
| release-radar.sgmodule | 版本更新雷达 | release-radar.sgmodule |
| rss-reader.sgmodule | RSS订阅 | rss-reader.sgmodule |
| salary-widget.sgmodule | 今日入账 | salary-widget.sgmodule |
| spotify-enhance.sgmodule | Spotify 增强 | spotify-enhance.sgmodule |
| streaming.sgmodule | 流媒体解锁 | streaming.sgmodule |
| surge-runtime.sgmodule | Surge 运行监控 | surge-runtime.sgmodule |
| taobao.sgmodule | 淘宝去广告 | taobao.sgmodule |
| tf-monitor.sgmodule | TestFlight 多链接名额监控 | tf-monitor.sgmodule |
| tg-client-jump.sgmodule | TG链接跳转客户端 | tg-client-jump.sgmodule |
| trakt-zh-redirect.sgmodule | Trakt 中文与播放器跳转 | trakt-zh-redirect.sgmodule |
| wetalk-auto.sgmodule | WeTalk 自动助手 | wetalk-auto.sgmodule |
| xiaoheihe-checkin.sgmodule | 小黑盒签到 | xiaoheihe-checkin.sgmodule |
| xiaohongshu-adblock.sgmodule | 小红书去广告 | xiaohongshu-adblock.sgmodule |
| youtube-adblock.sgmodule | YouTube 去广告 | youtube-adblock.sgmodule |

说明：

- 只同步 Surge 模块（.sgmodule），上游的 Loon 插件、Quantumult X 配置和脚本文件不拉；模块里引用的脚本仍走上游地址。
- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，每天香港时间 02:07，也可手动触发），单个下载失败保留旧版，上游确认删除才删本地。
- 未真机测试。
