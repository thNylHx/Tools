# Abcd789JK Surge 模块

Abcd789JK 的 3 个 Surge 模块，由 Actions 自动同步上游 [Abcd789JK/Tools](https://github.com/Abcd789JK/Tools) 的 .sgmodule 文件。上游新增、更新、删除会自动同步到这里，不要手动改本目录文件，改了会被下次同步覆盖或删除。

| 模块 | 名称 | 上游路径 |
|---|---|---|
| AiSi.sgmodule | Block Ads \| 爱思助手去广告模块 | Script/AiSi/AiSi.sgmodule |
| Talkatone.sgmodule | Block Ads \| Talkatone去广告模块 | Script/Talkatone/Talkatone.sgmodule |
| YouTube.Enhance.sgmodule | Youtube (Music) Enhance | Script/YouTube/YouTube.Enhance.sgmodule |

说明：

- 只同步 Surge 模块（.sgmodule），上游的 Loon 插件、Quantumult X 配置和脚本文件不拉；模块里引用的脚本仍走上游地址。
- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，每天香港时间 01:47，也可手动触发），单个下载失败保留旧版，上游确认删除才删本地。
- 未真机测试。
