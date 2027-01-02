# Surge

Surge 配置和去广告模块。配置是 `surge.conf`，模块分成成品和上游同步两类。

## 成品模块

在 `Module/` 下，直接订阅使用：

| 模块 | 说明 |
|---|---|
| [Ads_Block.sgmodule](Module/Ads_Block.sgmodule) | 广告拦截规则合集 |
| [Blockads.sgmodule](Module/Blockads.sgmodule) | 软件去广告合集，ikelee 来源合并 |
| [youjia.sgmodule](Module/youjia.sgmodule) | 实时油价面板 |
| [Talkatone.sgmodule](Module/Talkatone.sgmodule) | Talkatone 去广告，抓包分析加真机二分验证 |

## 上游同步

四个来源目录，由 Actions 每天香港时间 01:47 起自动同步，单个来源失败保留旧版。不要手动改这四个目录里的文件，改了会被下次同步覆盖或删除；模块数量和清单看各目录自己的 README，自动维护。

| 目录 | 来源 | 同步方式 |
|---|---|---|
| [ikelee/](ikelee/README.md) | [iKeLee](https://hub.kelee.one/) 的 Loon 插件 | 经 Script-Hub beta 转换成 Surge 模块，来源清单在 `.github/ikelee-sources.conf` |
| [xingjiu29/](xingjiu29/README.md) | 杏九的 GitHub 仓库 | 有原生 Surge 模块就直拉，没有才转换 Loon 插件，新仓库自动发现 |
| [Hey-sayiwanna/](Hey-sayiwanna/README.md) | [Hey-sayiwanna/Surge-Modules](https://github.com/Hey-sayiwanna/Surge-Modules) | 原生 Surge 模块直拉，新增、更新、删除自动同步 |
| [zhiaon/](zhiaon/README.md) | [zhiaon/Modules](https://github.com/zhiaon/Modules) | 原生 Surge 模块直拉，新增、更新、删除自动同步 |
