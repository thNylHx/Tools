# Tools

[![同步状态](https://github.com/thNylHx/Tools/actions/workflows/Auto-Update.yml/badge.svg)](https://github.com/thNylHx/Tools/actions/workflows/Auto-Update.yml)

自用的规则和配置仓库。Surge、Loon、Shadowrocket、Quantumult X、mihomo 都能用。

规则不是我写的。GitHub Actions 每 12 小时从上游拉一次，合并、去重、排好序再提交进来。我只做整理和格式转换，版权归各上游作者，见文末[版权与授权](#版权与授权)。

只想加去广告规则的，跳到[使用方式](#使用方式)复制自己客户端那一行就行，不用看完。

## 目录

- [快速上手](#快速上手)
- [仓库里有什么](#仓库里有什么)
- [使用方式](#使用方式)
- [目录结构](#目录结构)
- [常见问题](#常见问题)
- [Fork 后自己跑](#fork-后自己跑)
- [反馈](#反馈)
- [版权与授权](#版权与授权)
- [免责声明](#免责声明)
- [致谢](#致谢)

## 快速上手

文件都走 GitHub Raw，地址就是仓库路径前面加上这一截：

```text
https://raw.githubusercontent.com/thNylHx/Tools/main/<路径>
```

| 客户端 | 完整配置 | 只加去广告规则 |
| --- | --- | --- |
| Surge | `Surge/surge.conf` | 模块页添加 `Surge/Module/Ads_Block.sgmodule` |
| Loon | `Loon/loon.conf` | `[Remote Rule]` 里加 `Ruleset/Surge/Block/Ads_Block.list` |
| Shadowrocket | `Shadowrocket/Shadowrocket.conf` | `[Rule]` 里加 `Ruleset/Surge/Block/Ads_Block.list` |
| Quantumult X | `QuantumultX/QuantumultX.conf` | `[filter_remote]` 里加 `Ruleset/Surge/Block/Ads_Block.list` |
| mihomo | 没有完整配置 | 加 `Ruleset/mihomo/Block/Ads_Block.list` |

完整配置是给新装客户端的人准备的，策略组已经分好，填上自己的订阅就能用。已经有配置的别整份覆盖，挑规则加进去。

## 仓库里有什么

- `Ruleset/`：分流规则。Surge 格式一份，mihomo 格式一份（`.mrs` 加 classical 文本），内容同源。
- `Surge/Module/`：去广告模块，`Ads_Block`、`Blockads`、`MyBlockads`、`youjia` 四个。
- 四份客户端配置：`Surge/surge.conf`、`Loon/loon.conf`、`Shadowrocket/Shadowrocket.conf`、`QuantumultX/QuantumultX.conf`。四份的策略组和规则顺序对齐，换客户端不用重新学。
- `icon/`：策略组图标，第三方资源。

## 使用方式

### Surge

```text
# 完整配置
https://raw.githubusercontent.com/thNylHx/Tools/main/Surge/surge.conf

# 规则集，写进 [Rule]
RULE-SET,https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/Surge/Block/Ads_Block.list,REJECT

# 模块，在「模块」页添加
https://raw.githubusercontent.com/thNylHx/Tools/main/Surge/Module/Ads_Block.sgmodule
```

### Loon

```text
# 完整配置
https://raw.githubusercontent.com/thNylHx/Tools/main/Loon/loon.conf

# 远程规则，写进 [Remote Rule]
https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/Surge/Block/Ads_Block.list, policy=REJECT, tag=Ads_Block, enabled=true
```

### Shadowrocket

```text
# 完整配置
https://raw.githubusercontent.com/thNylHx/Tools/main/Shadowrocket/Shadowrocket.conf

# 规则集，写进 [Rule]
RULE-SET,https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/Surge/Block/Ads_Block.list,REJECT
```

### Quantumult X

```text
# 完整配置
https://raw.githubusercontent.com/thNylHx/Tools/main/QuantumultX/QuantumultX.conf

# 远程规则，写进 [filter_remote]
https://raw.githubusercontent.com/thNylHx/Tools/main/Ruleset/Surge/Block/Ads_Block.list, tag=Ads_Block, force-policy=reject, update-interval=86400, opt-parser=true, enabled=true
```

圈 X 的规则格式和 Surge 不一样，靠配置里的资源解析器转换，`opt-parser=true` 别删。完整配置导入后，把 `[server_remote]` 里注释掉的那行取消注释，换成自己的订阅地址。

### mihomo

注意 `behavior` 要和格式对上：geosite 用 `domain`，geoip 用 `ipcidr`，`Ads_Block.list` 是 classical 文本。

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
| [`Ruleset/Surge/Block`](https://github.com/thNylHx/Tools/tree/main/Ruleset/Surge/Block) | 广告拦截，合并去重后的 `Ads_Block.list` |
| [`Ruleset/Surge/Media`](https://github.com/thNylHx/Tools/tree/main/Ruleset/Surge/Media) | 流媒体：YouTube、Netflix、Disney、Spotify、Telegram、Bilibili 等 |
| [`Ruleset/Surge/Other`](https://github.com/thNylHx/Tools/tree/main/Ruleset/Surge/Other) | 常用分流：China、Global、Apple、Google、Microsoft、GitHub、Openai、Steam 等 |
| [`Ruleset/mihomo/geosite`](https://github.com/thNylHx/Tools/tree/main/Ruleset/mihomo/geosite) | geosite 域名规则（`.mrs`） |
| [`Ruleset/mihomo/geoip`](https://github.com/thNylHx/Tools/tree/main/Ruleset/mihomo/geoip) | geoip IP 规则（`.mrs`） |
| [`Ruleset/mihomo/Block`](https://github.com/thNylHx/Tools/tree/main/Ruleset/mihomo/Block) | mihomo 版广告拦截（classical 文本） |
| [`Surge`](https://github.com/thNylHx/Tools/tree/main/Surge) | Surge 配置和去广告模块 |
| [`Loon`](https://github.com/thNylHx/Tools/tree/main/Loon)、[`Shadowrocket`](https://github.com/thNylHx/Tools/tree/main/Shadowrocket)、[`QuantumultX`](https://github.com/thNylHx/Tools/tree/main/QuantumultX) | 各客户端的完整配置 |
| [`icon`](https://github.com/thNylHx/Tools/tree/main/icon) | 图标，Alpha、Color、Dark、mini 几种配色 |
| [`.github/workflows`](https://github.com/thNylHx/Tools/tree/main/.github/workflows) | 定时同步的工作流 |

## 常见问题

**加了规则不生效？**

先查三件事：地址有没有拼错、规则启用了没有、客户端重新加载了没有。mihomo 还要看 `behavior` 和格式对不对得上，上面写了对应关系。

**某个 App 或网站被误拦了？**

先把去广告规则或模块临时关掉，确认是不是它拦的。是的话提 Issue，把规则文件路径和命中的那条发我。

**多久更新一次？**

Actions 每 12 小时同步一次上游。同步成没成功看文首徽章，最后更新时间看提交记录。示例里的 `interval: 86400` 是客户端自己每 24 小时检查一次，和仓库的同步节奏是两回事。

## Fork 后自己跑

Fork 后不会自己更新，要手动开一次：

1. 在 fork 的 Actions 页把几个 workflow 逐个 Enable。公开仓库 fork 后定时任务默认禁用，不开就不跑。
2. Settings → Actions → General → Workflow permissions 选 Read and write permissions，不然跑完推不回去。
3. 规则来源在 `.github/ruleset-sources.conf`，MyBlockads 来源在 `.github/myblockads-sources.conf`，加删改对应文件就行，格式看文件头注释，不用动 yml。
4. Telegram 通知可选。不配 secret 自动跳过；要通知就加 `TELEGRAM_TOKEN` 和 `TELEGRAM_CHAT_ID` 两个 secret。

客户端配置和规则地址里写的还是原仓库。要用自己 fork 的，把地址里的仓库名换成自己的。

## 反馈

有问题提 [Issue](https://github.com/thNylHx/Tools/issues)。涉及具体规则的，附上文件路径和命中条目，不然我没法定位。

## 版权与授权

我自己写的部分（同步工作流、目录组织、合并清洗、这份 README）只供个人学习研究，不能商用。第三方规则、模块、配置、图标不受这条限制，按各自上游的许可来。

| 范围 | 内容 | 授权 |
| --- | --- | --- |
| 第三方内容 | 上游规则、模块、配置与图标 | 版权归原作者，按原始许可使用，我不改变也不扩大授权 |
| 本仓库原创 | 同步工作流、目录组织、合并清洗、本文档 | 保留所有权利，见 [LICENSE](LICENSE) |

<details>
<summary>授权细节：上游许可与转载</summary>

- **整理内容**：`Ruleset/Surge/` 下的合并文件、`Ruleset/mihomo/Block/Ads_Block.list`、`Surge/Module/Ads_Block.sgmodule` 取自上游，版权与许可跟着上游走，不因为我整理过就变成本仓库原创。文件头里的仓库字段只是标明整理来源，不是版权声明。
- **非开源许可**：原创部分没有用 MIT、Apache、GPL 这些开源许可证，也不授予这些许可证下的使用、修改、再分发权利。
- **上游许可**：同步的上游里有 GPL-3.0、MIT、CC-BY-SA-4.0（[ACL4SSR/ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)）、自定义声明，还有没声明许可证的，各按其仓库声明执行。没声明的，版权归原作者，转载要另行取得许可。
- **Fork 与转载**：可以 Fork 自己跑，方法见[上面](#fork-后自己跑)。不要镜像或转载到国内平台。第三方内容能不能转载，看上游许可。

</details>

## 免责声明

- 内容按现状提供，不保证准确、完整、及时、适用。
- 规则和模块可能误拦正常请求、影响 App 功能、导致网络异常。用之前自己测，风险自担。
- 在所在地法律法规允许的范围内使用，合不合规自己判断。因使用或无法使用本仓库内容造成的损失，在法律允许的范围内我不承担赔偿责任。
- 权利人觉得内容侵权的，提供权属证明和具体文件，核实后删除或调整。

这页说明会更新，以仓库当前版本为准。

## 致谢

规则、模块、图标来自下面这些作者和项目。引用请保留署名，转载遵循各自的原始许可。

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
<summary>规则上游（工作流直接引用、上面名单没覆盖的）</summary>

- [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)（GPL-3.0）
- [Loyalsoldier/surge-rules](https://github.com/Loyalsoldier/surge-rules)（GPL-3.0）
- [217heidai/adblockfilters](https://github.com/217heidai/adblockfilters)（GPL-3.0）
- [TG-Twilight/AWAvenue-Ads-Rule](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)（GPL-3.0）
- [EAlyce/conf](https://github.com/EAlyce/conf)（MIT）
- [missuo/ASN-China](https://github.com/missuo/ASN-China)（MIT）

</details>
