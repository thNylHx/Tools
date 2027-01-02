# Abcd789JK Loon 插件

Abcd789JK 的 3 个 Loon 插件，由 Actions 自动同步上游 [Abcd789JK/Tools](https://github.com/Abcd789JK/Tools) 的 .plugin 文件。上游新增、更新、删除会自动同步到这里，不要手动改本目录文件，改了会被下次同步覆盖或删除。

| 插件 | 名称 | 上游路径 |
|---|---|---|
| AiSi.plugin | Block Ads \| 爱思助手去广告插件 | Script/AiSi/AiSi.plugin |
| Talkatone.plugin | Block Ads \| Talkatone去广告插件 | Script/Talkatone/Talkatone.plugin |
| YouTube.Enhance.plugin | Youtube (Music) Enhance | Script/YouTube/YouTube.Enhance.plugin |

说明：

- 只同步 Loon 插件（.plugin），上游的 Surge 模块、Quantumult X 配置和脚本文件不拉；插件里引用的脚本仍走上游地址。
- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，每天香港时间 01:47，也可手动触发），单个下载失败保留旧版，上游确认删除才删本地。
- 未真机测试。
