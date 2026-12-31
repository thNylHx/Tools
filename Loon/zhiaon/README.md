# zhiaon Loon 插件

zhiaon 的 48 个 Loon 插件。上游 [zhiaon/Modules](https://github.com/zhiaon/Modules) 只有 Surge 模块、没有 Loon 插件，由 Actions 每天经 Script-Hub **beta** 把 .sgmodule 转成 Loon 插件。上游新增、更新、删除会自动同步到这里，不要手动改本目录文件，改了会被下次同步覆盖或删除。

| 插件 | 名称 | 上游模块 |
|---|---|---|
| adguard-safari-unlock.plugin | AdGuard Safari 扩展解锁 | adguard-safari-unlock.sgmodule |
| api-balance-overview.plugin | API余额总览 | api-balance-overview.sgmodule |
| apple-push-proxy.plugin | Apple 推送代理 | apple-push-proxy.sgmodule |
| appstore-price-alert.plugin | App Store降价提醒 | appstore-price-alert.sgmodule |
| baidu-tieba-checkin.plugin | 百度贴吧签到 | baidu-tieba-checkin.sgmodule |
| bili-checkin.plugin | B站签到 | bili-checkin.sgmodule |
| caiyun-weather.plugin | 彩云天气VIP解锁 | caiyun-weather.sgmodule |
| cf-ip-optimizer.plugin | CF IP 优选工具 | cf-ip-optimizer.sgmodule |
| chatgpt-status-panel.plugin | ChatGPT 状态面板 | chatgpt-status-panel.sgmodule |
| coolapk.plugin | 酷安去广告 | coolapk.sgmodule |
| dnsrefresh.plugin | DNS 清理缓存 | dnsrefresh.sgmodule |
| DomainCollector.plugin | Surge域名规则采集器 | DomainCollector.sgmodule |
| dual-ip.plugin | 双出口 IP 面板 | dual-ip.sgmodule |
| earthquake-alert.plugin | 地震速报（中国地震台网） | earthquake-alert.sgmodule |
| episode-watch.plugin | 追更提醒 | episode-watch.sgmodule |
| exchange-rates.plugin | 汇率显示面板 | exchange-rates.sgmodule |
| fanqie.plugin | 番茄小说去广告 | fanqie.sgmodule |
| github-429-zh-hant.plugin | GitHub 429 繁中修复 | github-429-zh-hant.sgmodule |
| going-out-weather.plugin | 出门天气卡 | going-out-weather.sgmodule |
| heiliao-adblock.plugin | 黑料不打烊净化 | heiliao-adblock.sgmodule |
| hongguo.plugin | 红果短剧去广告 | hongguo.sgmodule |
| ikuuu.plugin | iKuuu 每日签到 | ikuuu.sgmodule |
| ipinfo.plugin | 网络IP信息 | ipinfo.sgmodule |
| ippurity.plugin | IP纯净度 | ippurity.sgmodule |
| jichang.plugin | 机场流量 | jichang.sgmodule |
| maoyan.plugin | 猫眼票房与影讯 | maoyan.sgmodule |
| memory-traffic.plugin | 内存流量Tailscale实时监控 | memory-traffic.sgmodule |
| network-info.plugin | 网络信息 𝕏 | network-info.sgmodule |
| nodeseek-checkin.plugin | NodeSeek签到 | nodeseek-checkin.sgmodule |
| pako-adblock.plugin | PAKO 自用去广告 | pako-adblock.sgmodule |
| pdd-checkin-points.plugin | 拼多多打卡积分 | pdd-checkin-points.sgmodule |
| pinduoduo.plugin | 拼多多去广告 | pinduoduo.sgmodule |
| pingme-auto.plugin | PingMe 自动助手 | pingme-auto.sgmodule |
| qimao.plugin | 七猫小说去广告 | qimao.sgmodule |
| release-radar.plugin | 版本更新雷达 | release-radar.sgmodule |
| rss-reader.plugin | RSS订阅 | rss-reader.sgmodule |
| salary-widget.plugin | 今日入账 | salary-widget.sgmodule |
| spotify-enhance.plugin | Spotify 增强 | spotify-enhance.sgmodule |
| streaming.plugin | 流媒体解锁 | streaming.sgmodule |
| surge-runtime.plugin | Surge 运行监控 | surge-runtime.sgmodule |
| taobao.plugin | 淘宝去广告 | taobao.sgmodule |
| tf-monitor.plugin | TestFlight 多链接名额监控 | tf-monitor.sgmodule |
| tg-client-jump.plugin | TG链接跳转客户端 | tg-client-jump.sgmodule |
| trakt-zh-redirect.plugin | Trakt 中文与播放器跳转 | trakt-zh-redirect.sgmodule |
| wetalk-auto.plugin | WeTalk 自动助手 | wetalk-auto.sgmodule |
| xiaoheihe-checkin.plugin | 小黑盒签到 | xiaoheihe-checkin.sgmodule |
| xiaohongshu-adblock.plugin | 小红书去广告 | xiaohongshu-adblock.sgmodule |
| youtube-adblock.plugin | YouTube 去广告 | youtube-adblock.sgmodule |

说明：

- Surge 面板（Panel）类功能 Loon 没有对应，转换后这部分会缺失，这类插件在 Loon 上可能只有规则、脚本部分生效。
- 只有 [Host]/[Panel]/[General] 的模块 Loon 没有对应功能，不转换：dns-split-cn.plugin。
- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，每天香港时间 02:07，也可手动触发），单个转换失败保留旧版，上游确认删除才删本地。
- 未真机测试。
