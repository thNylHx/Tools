# Hey-sayiwanna Loon 插件

Hey-sayiwanna 的 12 个 Loon 插件，由 Actions 自动同步上游 [Hey-sayiwanna/Surge-Modules](https://github.com/Hey-sayiwanna/Surge-Modules) 的 .plugin 文件。上游新增、更新、删除会自动同步到这里，不要手动改本目录文件，改了会被下次同步覆盖或删除。

| 插件 | 名称 | 上游路径 |
|---|---|---|
| AmapPure.plugin | Hey高德地图！ | Amap/AmapPure.plugin |
| AppleNewsBilingual.plugin | Hey News！ | AppleNews/AppleNewsBilingual.plugin |
| GongkaoleidaPure.plugin | Hey公考雷达！ | Gongkaoleida/GongkaoleidaPure.plugin |
| JDPure.plugin | Hey京东！ | JDPure.plugin |
| PDDPure.plugin | Hey拼多多！ | PDDPure.plugin |
| TaobaoFlashPure.plugin | Hey淘宝闪购！ | TaobaoFlash/TaobaoFlashPure.plugin |
| TaobaoGlobal.plugin | Hey淘宝Global！ | TaobaoGlobal/TaobaoGlobal.plugin |
| TencentVideoAdBlock.plugin | Hey腾讯视频！ | TencentVideoAdBlock.plugin |
| TencentVideoHD-iPad.plugin | Hey腾讯视频HD！ | TencentVideoHD-iPad.plugin |
| WeiboPure.plugin | Hey微博！ | WeiboPure.plugin |
| XianyuPure.plugin | Hey闲鱼！ | Xianyu/XianyuPure.plugin |
| XiaocanPure.plugin | Hey小蚕霸王餐！ | Xiaocan/XiaocanPure.plugin |

说明：

- 只同步 Loon 插件（.plugin），上游的 Surge 模块、Quantumult X 配置和脚本文件不拉；插件里引用的脚本仍走上游地址。
- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，每天香港时间 01:53，也可手动触发），单个下载失败保留旧版，上游确认删除才删本地。
- 未真机测试。
