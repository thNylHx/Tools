# Tools

> 代理客户端规则集与去广告模块的同步整理仓库。
>
> **致敬开源精神 净化网络环境**

> [!IMPORTANT]
> 本项目不是开源项目：原创部分保留所有权利，第三方内容遵循各自原始许可。
>
> GitHub 允许公开仓库被 Fork，本仓库无法阻止；维护者请求不要 Fork、镜像或转载至国内平台。详见[版权与授权](#版权与授权)。

## 目录

- [项目简介](#项目简介)
- [目录结构](#目录结构)
- [使用方式](#使用方式)
- [自动更新](#自动更新)
- [版权与授权](#版权与授权)
- [免责声明](#免责声明)
- [致谢](#致谢)

## 项目简介

本仓库汇总 Surge、Loon、Shadowrocket、mihomo 的规则集与去广告模块，由 GitHub Actions 定时从上游拉取，经合并、清洗、排序去重后提交。仓库只做整理与格式转换，不生产原始规则，内容版权归各上游作者。

- **规则**：`Ruleset/` 下的 Surge 规则集与 mihomo 规则（`.mrs`、classical 文本）
- **模块**：`Surge/Module` 下的去广告 `.sgmodule`
- **配置**：`Surge/surge.conf`、`Loon/loon.conf`、`Shadowrocket/Shadowrocket.conf`
- **图标**：`icon/` 下的第三方图标资源

本项目仅供个人学习与研究使用。

## 目录结构

| 目录 | 内容 |
|---|---|
| `Ruleset/Surge/Block` | 合并去重后的广告拦截规则：`Ads_Block.list` |
| `Ruleset/Surge/Media` | 流媒体分流规则：`YouTube`、`Netflix`、`Disney`、`Spotify`、`Telegram`、`Bilibili` 等 |
| `Ruleset/Surge/Other` | 常用分流与地区规则：`China`、`Global`、`Apple`、`Google`、`Microsoft`、`GitHub`、`Openai`、`Steam` 等 |
| `Ruleset/Surge/Temporary` | 上游原始分片，仅用于合并生成上述规则，请勿直接引用 |
| `Ruleset/mihomo/geosite` | geosite 域名规则（`.mrs`）：`Global`、`China`、`YouTube`、`Netflix` 等 |
| `Ruleset/mihomo/geoip` | geoip IP 规则（`.mrs`）：`China`、`Google`、`Telegram` 等 |
| `Ruleset/mihomo/Block` | mihomo 广告拦截规则（classical 文本格式）：`Ads_Block.list` |
| `Surge` | Surge 基础配置：`surge.conf`（策略组图标引用本库 `icon`） |
| `Surge/Module` | 去广告模块：`Ads_Block.sgmodule`（自动生成）、`Blockads.sgmodule`、`Video.sgmodule`、`youjia.sgmodule` |
| `Surge/loonlab`、`Surge/ikelee` | 按应用去广告模块的上游来源 |
| `Loon`、`Shadowrocket` | 客户端基础配置：`loon.conf`、`Shadowrocket.conf` |
| `icon` | 图标资源：`Alpha`、`Color`、`Dark`、`mini` 等配色 |

## 使用方式

所有文件均通过 GitHub Raw 引用，把「目录结构」中的目录与文件名按顺序拼接即可：

```text
https://raw.githubusercontent.com/thNylHx/Tools/main/<路径>
```

- **Surge**：规则集写入配置，模块在「模块」页按 URL 添加。

  ```text
  # 规则集
  RULE-SET,https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/Surge/Block/Ads_Block.list,REJECT

  # 模块
  https://raw.githubusercontent.com/thNylHx/Tools/main/Surge/Module/Ads_Block.sgmodule
  ```

- **Loon / Shadowrocket**：以 `Loon/loon.conf`、`Shadowrocket/Shadowrocket.conf` 为基础配置，规则集按各自语法引用同一 Raw 地址。
- **mihomo**：`rule-providers` 引用 `geosite/*.mrs`（`behavior: domain`）与 `geoip/*.mrs`（`behavior: ipcidr`），格式为 `mrs`；`Block/Ads_Block.list` 为 classical 文本规则（`behavior: classical`，`format: text`）。

> `Ruleset/Surge/Temporary` 与 `Surge/Module/Ads_Block.sgmodule` 由定时任务生成，手工修改会在下次同步时被覆盖。

## 自动更新

仓库通过 `.github/workflows/Auto-Update.yml` 定时同步上游规则与模块：香港时间每天 08:25、20:25 自动运行，也可手动触发。流程为下载上游 → 合并规则分片 → 规范化、排序、去重 → 生成 Surge 广告模块 → 提交并推送，完成后发送 Telegram 通知。

## 版权与授权

仓库内容分两类，授权条件不同：

| 范围 | 内容 | 授权 |
|---|---|---|
| 第三方内容 | 上游规则、模块、配置与图标 | 版权归各原作者，按其原始许可使用；本项目不改变、不扩大其授权条件 |
| 本项目原创 | 同步工作流、目录组织与合并清洗流程、本文档 | 保留所有权利，见 [LICENSE](LICENSE) |

- **非开源许可**：本项目的原创部分未采用 MIT、Apache、GPL 等开源许可证，也不授予这些许可证项下的使用、修改与再分发权利。
- **上游许可**：自动同步的上游包括 GPL-3.0、MIT 及未声明许可证的项目，各按其仓库声明执行；未声明许可证的，版权默认归原作者，再分发需另行获得许可。
- **Fork 与转载**：依据 [GitHub 服务条款](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)，公开仓库默认允许他人查看和 Fork，本仓库无法阻止该操作。维护者的立场是不要 Fork、不要将内容镜像或转载至国内平台；对原创部分，未经许可的复制与再分发不在授权范围内，第三方内容则以其上游许可为准。
- **商业使用**：原创部分不允许；第三方内容是否允许以其上游许可为准。

## 免责声明

- 本仓库内容按「现状」提供，不保证准确性、完整性、及时性与适用性。
- 规则与模块可能误拦截正常请求、影响应用功能或导致网络异常，使用前请自行测试，风险自担。
- 请在所在地法律法规允许的范围内使用；是否合法合规由使用者自行判断。因使用或无法使用本项目内容造成的损失，在适用法律允许的范围内，维护者不承担赔偿责任。
- 如权利人认为本仓库内容侵犯其权利，请提供权属证明与具体文件，核实后将删除或调整相应内容。

使用本项目内容即视为已阅读并同意本页说明。本页说明可随时更新，以仓库当前版本为准。

## 致谢

内容均来自下列作者与项目，使用或引用时请保留原始署名。

### 排名不分先后

- [@28413761](https://github.com/28413761)（张军本人）
- [@kissyouhunter](https://github.com/kissyouhunter)
- [@cooip-jm](https://github.com/cooip-jm/About-openwrt/wiki)
- [@QingRex](https://github.com/QingRex/LoonKissSurge)
- [@app2smile](https://github.com/app2smile)
- [@blackmatrix7](https://github.com/blackmatrix7)
- [@chavyleung](https://github.com/chavyleung)
- [@chengkongyiban](https://github.com/chengkongyiban)
- [@ConnersHua](https://github.com/ConnersHua/RuleGo/tree/master)
- [@I-am-R-E](https://github.com/I-am-R-E)
- [@Keywos](https://github.com/Keywos)
- [@kokoryh](https://github.com/kokoryh)
- [@KOP-XIAO](https://github.com/KOP-XIAO)
- [@lodepuly](https://gitlab.com/lodepuly/vpn_tool/-/tree/master/Tool?ref_type=heads)
- [@NobyDa](https://github.com/NobyDa)
- [@Orz-3](https://github.com/Orz-3)
- [@RuCu6](https://github.com/RuCu6)
- [@Tartarus2014](https://github.com/Tartarus2014)
- [@zmqcherish](https://github.com/zmqcherish)
- [@ACL4SSR](https://github.com/ACL4SSR/ACL4SSR/tree/master)
- [@Maasea](https://github.com/Maasea/sgmodule)
- [@Repcz](https://github.com/Repcz/Tool)
- [@fmz200](https://github.com/fmz200/wool_scripts)
- [@limbopro](https://github.com/limbopro/Adblock4limbo)

### 自动同步上游

以下仓库为工作流直接引用、上方名单未覆盖的来源：

- [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)（GPL-3.0）
- [Loyalsoldier/surge-rules](https://github.com/Loyalsoldier/surge-rules)（GPL-3.0）
- [217heidai/adblockfilters](https://github.com/217heidai/adblockfilters)（GPL-3.0）
- [TG-Twilight/AWAvenue-Ads-Rule](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)（GPL-3.0）
- [EAlyce/conf](https://github.com/EAlyce/conf)（MIT）
- [missuo/ASN-China](https://github.com/missuo/ASN-China)（MIT）
- [geekdada/surge-list](https://github.com/geekdada/surge-list)（未声明许可证）
- [dler-io/Rules](https://github.com/dler-io/Rules)（未声明许可证）
- [Rabbit-Spec/Surge](https://github.com/Rabbit-Spec/Surge)（未声明许可证）
- [Abcd789JK/Tools](https://github.com/Abcd789JK/Tools)（同作者仓库）

### 其他

- [@massgravel](https://github.com/massgravel/Microsoft-Activation-Scripts)
