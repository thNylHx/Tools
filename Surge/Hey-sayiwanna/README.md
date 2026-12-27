# Hey-sayiwanna Surge 模块

Hey-sayiwanna 的 13 个 Surge 模块，由 Actions 自动同步上游 [Hey-sayiwanna/Surge-Modules](https://github.com/Hey-sayiwanna/Surge-Modules) 的 .sgmodule 文件。上游新增、更新、删除会自动同步到这里，不要手动改本目录文件，改了会被下次同步覆盖或删除。

| 模块 | 名称 | 上游路径 |
|---|---|---|
| AmapPure.sgmodule | Hey高德地图！ | Amap/AmapPure.sgmodule |
| AppleDirect.sgmodule | Hey苹果直连！ | AppleDirect.sgmodule |
| AppleNewsBilingual.sgmodule | Hey News！ | AppleNews/AppleNewsBilingual.sgmodule |
| GongkaoleidaPure.sgmodule | Hey公考雷达！ | Gongkaoleida/GongkaoleidaPure.sgmodule |
| JDPure.sgmodule | Hey京东！ | JDPure.sgmodule |
| PDDPure.sgmodule | Hey拼多多！ | PDDPure.sgmodule |
| TaobaoFlashPure.sgmodule | Hey淘宝闪购！ | TaobaoFlash/TaobaoFlashPure.sgmodule |
| TaobaoGlobal.sgmodule | Hey淘宝Global！ | TaobaoGlobal/TaobaoGlobal.sgmodule |
| TencentVideoAdBlock.sgmodule | Hey腾讯视频！ | TencentVideoAdBlock.sgmodule |
| TencentVideoHD-iPad.sgmodule | Hey腾讯视频HD！ | TencentVideoHD-iPad.sgmodule |
| WeiboPure.sgmodule | Hey微博！ | WeiboPure.sgmodule |
| XianyuPure.sgmodule | Hey闲鱼！ | Xianyu/XianyuPure.sgmodule |
| XiaocanPure.sgmodule | Hey小蚕霸王餐！ | Xiaocan/XiaocanPure.sgmodule |

说明：

- 只同步 Surge 模块（.sgmodule），上游的 Loon 插件、Quantumult X 配置和脚本文件不拉；模块里引用的脚本仍走上游地址。
- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，每天香港时间 02:07，也可手动触发），单个下载失败保留旧版，上游确认删除才删本地。
- 未真机测试。
