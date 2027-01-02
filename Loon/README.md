# Loon

Loon 配置和插件。配置是 `loon.conf`，插件按来源分成四个目录，与 `Surge/` 下四个来源目录一一对应。

## 上游同步

四个来源目录，由 Actions 每天香港时间 01:47 起自动同步（与 Surge 模块同一轮），单个来源失败保留旧版。不要手动改这四个目录里的文件，改了会被下次同步覆盖或删除；插件数量和清单看各目录自己的 README，自动维护。

| 目录 | 来源 | 同步方式 |
|---|---|---|
| [ikelee/](ikelee/README.md) | [iKeLee](https://hub.kelee.one/) 的 Loon 插件 | 原插件（`.lpx`）直拉，来源清单在 `.github/ikelee-sources.conf`，与 Surge 版共用 |
| [xingjiu29/](xingjiu29/README.md) | 杏九的 GitHub 仓库 | 原生 Loon 插件（`.plugin`）直拉，新仓库自动发现，清单与 Surge 版共用 |
| [Hey-sayiwanna/](Hey-sayiwanna/README.md) | [Hey-sayiwanna/Surge-Modules](https://github.com/Hey-sayiwanna/Surge-Modules) | 原生 Loon 插件直拉，新增、更新、删除自动同步 |
| [zhiaon/](zhiaon/README.md) | [zhiaon/Modules](https://github.com/zhiaon/Modules) | 上游只有 Surge 模块，经 Script-Hub beta 转成 Loon 插件，面板类功能会缺失 |

成品合集在 `Plugin/` 下：[MyBlockads.plugin](Plugin/MyBlockads.plugin) 是自用去广告合集，与 Surge 版 MyBlockads 同一份来源清单、同样的软件，由 Actions 在同一轮合并里一起生成（每天香港时间 02:37）。Surge 的 Blockads、Ads_Block 等其他成品没有对应的 Loon 版。

[Talkatone.plugin](Plugin/Talkatone.plugin) 是 Talkatone 去广告插件，与 Surge 版 Talkatone 同一份规则，抓包分析加真机二分验证；`tktn.be` 不能拦，拦了 Talkatone 不能联网。
