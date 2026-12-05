# Tools

[![同步状态](https://github.com/thNylHx/Tools/actions/workflows/Auto-Update.yml/badge.svg)](https://github.com/thNylHx/Tools/actions/workflows/Auto-Update.yml)

> Surge、Loon、Shadowrocket、mihomo 规则集与去广告模块汇总。
> 由 GitHub Actions 定时从上游拉取，经合并、清洗、排序去重后提交。本仓库只做整理与格式转换，不生产原始规则。

第一次使用，先看 [快速上手](#快速上手)；只想加去广告规则，直接复制对应客户端那一行即可。

| 项目 | 说明 |
| --- | --- |
| 支持客户端 | Surge、Loon、Shadowrocket、mihomo |
| 主要内容 | 分流规则集、去广告规则与模块、客户端基础配置、图标 |
| 更新方式 | GitHub Actions 定时同步上游，自动生成的文件不要手工修改 |
| 同步状态 | 见上方徽章；最近一次更新时间以仓库提交记录为准 |
| 使用前必读 | [版权与授权](#版权与授权) 与 [免责声明](#免责声明) |

## 目录

- [Tools](#tools)
  - [目录](#目录)
  - [快速上手](#快速上手)
  - [项目简介](#项目简介)
  - [使用方式](#使用方式)
    - [Surge](#surge)
    - [Loon](#loon)
    - [Shadowrocket](#shadowrocket)
    - [mihomo](#mihomo)
  - [目录结构](#目录结构)
    - [自动生成说明](#自动生成说明)
  - [常见问题](#常见问题)
  - [反馈](#反馈)
  - [版权与授权](#版权与授权)
  - [免责声明](#免责声明)
  - [致谢](#致谢)

## 快速上手

所有文件均通过 GitHub Raw 提供，地址格式为：

```text
https://raw.githubusercontent.com/thNylHx/Tools/main/<路径>
```

| 客户端 | 完整配置（新手推荐） | 只加去广告规则 |
| --- | --- | --- |
| Surge | `Surge/surge.conf` | 在「模块」页添加 `Surge/Module/Ads_Block.sgmodule` |
| Loon | `Loon/loon.conf` | 在 `[Remote Rule]` 添加 `Ruleset/Surge/Block/Ads_Block.list` |
| Shadowrocket | `Shadowrocket/Shadowrocket.conf` | 在 `[Rule]` 添加 `Ruleset/Surge/Block/Ads_Block.list` |
| mihomo | 无完整配置 | 添加 `Ruleset/mihomo/Block/Ads_Block.list`（classical 文本） |

完整的复制代码见下面的 [使用方式](#使用方式)，把表格里的路径拼到上面的 Raw 地址末尾即可使用完整配置。

## 项目简介

本仓库汇总 Surge、Loon、Shadowrocket、mihomo 的规则集与去广告模块，由 GitHub Actions 定时从上游拉取，经合并、清洗、排序去重后提交。仓库只做整理与格式转换，不生产原始规则，规则内容版权归各上游作者。

- **规则**：`Ruleset/` 下的 Surge 规则集、mihomo 规则（`.mrs` 与 classical 文本）
- **模块**：`Surge/Module` 下的去广告 `.sgmodule`，其中 `Ads_Block.sgmodule` 由工作流生成
- **配置**：`Surge/surge.conf`、`Loon/loon.conf`、`Shadowrocket/Shadowrocket.conf`
- **图标**：`icon/` 下的第三方图标资源

## 使用方式

使用前请先阅读[版权与授权](#版权与授权)。所有文件均通过 GitHub Raw 提供，把目录与文件名拼接在地址末尾即可：

```text
https://raw.githubusercontent.com/thNylHx/Tools/main/<路径>
```

### Surge

```text
# 完整配置
https://raw.githubusercontent.com/thNylHx/Tools/main/Surge/surge.conf

# 规则集（写入 [Rule]）
RULE-SET,https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/Surge/Block/Ads_Block.list,REJECT

# 模块（在「模块」页添加）
https://raw.githubusercontent.com/thNylHx/Tools/main/Surge/Module/Ads_Block.sgmodule
```

### Loon

```text
# 完整配置
https://raw.githubusercontent.com/thNylHx/Tools/main/Loon/loon.conf

# 远程规则（[Remote Rule]）
https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/Surge/Block/Ads_Block.list, policy=REJECT, tag=Ads_Block, enabled=true
```

### Shadowrocket

```text
# 完整配置
https://raw.githubusercontent.com/thNylHx/Tools/main/Shadowrocket/Shadowrocket.conf

# 规则集（[Rule]）
RULE-SET,https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/Surge/Block/Ads_Block.list,REJECT
```

### mihomo

`geosite` 用 `behavior: domain`，`geoip` 用 `behavior: ipcidr`，`Block/Ads_Block.list` 为 classical 文本：

```yaml
rule-providers:
  ads:
    type: http
    behavior: classical
    format: text
    interval: 86400
    url: https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/mihomo/Block/Ads_Block.list
    path: ./rules/ads.yaml
  geosite-global:
    type: http
    behavior: domain
    format: mrs
    interval: 86400
    url: https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/mihomo/geosite/Global.mrs
    path: ./rules/geosite-global.mrs

rules:
  - RULE-SET,ads,REJECT
  - RULE-SET,geosite-global,PROXY
```

## 目录结构

| 目录 | 内容 |
| --- | --- |
| [`Ruleset/Surge/Block`](https://github.com/thNylHx/Tools/tree/main/Ruleset/Surge/Block) | 合并去重后的广告拦截规则：`Ads_Block.list` |
| [`Ruleset/Surge/Media`](https://github.com/thNylHx/Tools/tree/main/Ruleset/Surge/Media) | 流媒体分流规则：`YouTube`、`Netflix`、`Disney`、`Spotify`、`Telegram`、`Bilibili` 等 |
| [`Ruleset/Surge/Other`](https://github.com/thNylHx/Tools/tree/main/Ruleset/Surge/Other) | 常用分流与地区规则：`China`、`Global`、`Apple`、`Google`、`Microsoft`、`GitHub`、`Openai`、`Steam` 等 |
| [`Ruleset/mihomo/geosite`](https://github.com/thNylHx/Tools/tree/main/Ruleset/mihomo/geosite) | geosite 域名规则（`.mrs`）：`Global`、`China`、`YouTube`、`Netflix` 等 |
| [`Ruleset/mihomo/geoip`](https://github.com/thNylHx/Tools/tree/main/Ruleset/mihomo/geoip) | geoip IP 规则（`.mrs`）：`China`、`Google`、`Telegram` 等 |
| [`Ruleset/mihomo/Block`](https://github.com/thNylHx/Tools/tree/main/Ruleset/mihomo/Block) | mihomo 广告拦截规则（classical 文本格式）：`Ads_Block.list` |
| [`Surge`](https://github.com/thNylHx/Tools/tree/main/Surge) | Surge 基础配置：`surge.conf`（策略组图标引用本库 `icon`） |
| [`Surge/Module`](https://github.com/thNylHx/Tools/tree/main/Surge/Module) | 去广告模块：`Ads_Block.sgmodule`（自动生成）、`Blockads.sgmodule`、`Video.sgmodule`、`youjia.sgmodule` |
| [`Loon`](https://github.com/thNylHx/Tools/tree/main/Loon)、[`Shadowrocket`](https://github.com/thNylHx/Tools/tree/main/Shadowrocket) | 客户端基础配置：`loon.conf`、`Shadowrocket.conf` |
| [`icon`](https://github.com/thNylHx/Tools/tree/main/icon) | 图标资源：`Alpha`、`Color`、`Dark`、`mini` 等配色 |
| [`.github/workflows`](https://github.com/thNylHx/Tools/tree/main/.github/workflows) | 定时同步工作流：`Auto-Update.yml` |

### 自动生成说明

- `Ruleset/Surge/Block/Ads_Block.list`：由 `Ruleset/Surge/Temporary` 的广告分片合并、清洗、去重生成（分片在同步时下载，不纳入仓库），分片来自 MetaCubeX/meta-rules-dat、ACL4SSR、ConnersHua/RuleGo、TG-Twilight、217heidai、limbopro、dler-io、geekdada 等上游。
- `Ruleset/Surge/Media`、`Other`：`YouTube`、`Netflix`、`Google`、`Global`、`Apple`、`Openai`、`Telegram`、`Twitter`、`Facebook`、`Talkatone` 同样由分片合并生成；`China`、`Microsoft`、`GitHub`、`Steam`、`Disney`、`Spotify`、`TikTok` 等为上游直取后清洗。
- `Ruleset/mihomo/geosite`、`geoip`：直接取自 MetaCubeX/meta-rules-dat 的 `.mrs` 规则。
- `Ruleset/mihomo/Block/Ads_Block.list`：由 Surge 广告规则转换，剔除 mihomo 不支持的类型。
- `Surge/Module/Ads_Block.sgmodule`：由 `Ruleset/Surge/Block/Ads_Block.list` 生成；`Blockads`、`Video`、`youjia` 三个模块为手动维护。

> [!WARNING]
> 工作流自动同步、合并或转换生成的文件，手工修改可能在下次同步时被覆盖。具体生成范围见上方自动生成说明。

## 常见问题

**规则加了但不生效，怎么办？**

先确认三件事：地址拼写和路径是否与本文一致、规则是否已启用、客户端是否已重新加载配置。mihomo 用户还要确认 `behavior` 与格式对应：`geosite` 用 `domain`、 `geoip` 用 `ipcidr`、`Ads_Block.list` 用 `classical`。

**某个应用或网站被误拦截了，怎么办？**

规则可能误拦截正常请求。先临时停用对应的去广告规则或模块，确认问题是否消失；确认是误拦截后，按 [反馈](#反馈) 的要求提交 Issue，并附上规则文件路径和命中条目。

**规则多久更新一次？**

由 GitHub Actions 定时从上游同步。同步是否成功看文首的同步状态徽章，最近一次更新时间以仓库提交记录为准；示例配置中的 `interval: 86400` 表示客户端每 24 小时检查一次更新。

**我改了仓库里的规则文件，为什么又变回去了？**

自动生成的文件由工作流同步、合并或转换，手工修改可能在下次同步时被覆盖，见 [自动生成说明](#自动生成说明)。

**发现某条规则有问题，反馈时要提供什么？**

请附上规则文件路径和命中条目，便于定位，见 [反馈](#反馈)。

## 反馈

发现问题或有改进建议，请提交 [Issue](https://github.com/thNylHx/Tools/issues)。涉及具体规则时，请附上规则文件路径和命中条目，便于定位。

## 版权与授权

本项目原创部分（同步工作流、目录组织与合并清洗流程及本文档）仅限个人学习与研究使用，不得用于商业目的；第三方规则、模块与配置不在该限制范围内，其使用条件以各自上游许可为准。

| 范围 | 内容 | 授权 |
| --- | --- | --- |
| 第三方内容 | 上游规则、模块、配置与图标 | 版权归各原作者，按其原始许可使用；本项目不改变、不扩大其授权条件 |
| 本项目原创 | 同步工作流、目录组织与合并清洗流程、本文档 | 保留所有权利，见 [LICENSE](LICENSE) |

<details>
<summary>授权细节：自动生成内容、上游许可与转载</summary>

- **自动生成内容**：`Ruleset/Surge/Block`、`Ruleset/Surge/Media`、`Ruleset/Surge/Other` 中的合并文件、`Ruleset/mihomo/Block/Ads_Block.list` 与 `Surge/Module/Ads_Block.sgmodule` 由工作流从上游内容合并、清洗或转换生成，仍属第三方内容，版权与许可按其所含上游内容执行，不因自动处理转为本项目原创；文件头部的仓库字段仅标识整理来源，不构成版权声明。
- **非开源许可**：本项目的原创部分未采用 MIT、Apache、GPL 等开源许可证，也不授予这些许可证项下的使用、修改与再分发权利。
- **上游许可**：自动同步的上游包括 GPL-3.0、MIT、CC-BY-SA-4.0（[ACL4SSR/ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)）、自定义声明及未声明许可证的项目，各按其仓库声明执行；未声明许可证的，版权归原作者，再分发需另行获得许可。
- **Fork 与转载**：依据 [GitHub 服务条款](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)，公开仓库默认允许他人查看和 Fork，本仓库无法阻止该操作；维护者的立场是不要 Fork、不要将内容镜像或转载至国内平台。第三方内容能否转载以其上游许可为准。

</details>

## 免责声明

- 本仓库内容按「现状」提供，不保证准确性、完整性、及时性与适用性。
- 规则与模块可能误拦截正常请求、影响应用功能或导致网络异常，使用前请自行测试，风险自担。
- 请在所在地法律法规允许的范围内使用；是否合法合规由使用者自行判断。因使用或无法使用本项目内容造成的损失，在适用法律允许的范围内，维护者不承担赔偿责任。
- 如权利人认为本仓库内容侵犯其权利，请提供权属证明与具体文件，核实后将删除或调整相应内容。

使用本仓库内容前，请阅读并遵守本页所述授权与使用说明。本页说明可随时更新，以仓库当前版本为准。

## 致谢

以下作者与项目提供了本仓库的规则、模块与图标；引用时请保留原始署名，再分发请遵循各自的原始许可。

<details>
<summary>作者名单（排名不分先后，共 24 位）</summary>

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

</details>

<details>
<summary>规则上游（工作流直接引用、上方名单未覆盖的来源）</summary>

- [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)（GPL-3.0）
- [Loyalsoldier/surge-rules](https://github.com/Loyalsoldier/surge-rules)（GPL-3.0）
- [217heidai/adblockfilters](https://github.com/217heidai/adblockfilters)（GPL-3.0）
- [TG-Twilight/AWAvenue-Ads-Rule](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)（GPL-3.0）
- [EAlyce/conf](https://github.com/EAlyce/conf)（MIT）
- [missuo/ASN-China](https://github.com/missuo/ASN-China)（MIT）

</details>
