# Tools

> 代理规则与去广告模块合集，适配 Surge / Loon / Shadowrocket / mihomo 等客户端。
>
> **致敬开源精神 净化网络环境**

> [!CAUTION]
> **禁止 FORK，禁止任何形式的转载或发布至国内平台。**
>
> 任何以任何方式查看此项目的人或直接或间接使用该项目的使用者都应仔细阅读此声明。
> 保留随时更改或补充此免责声明的权利。
> 一旦使用并复制了该项目的任何文件，则视为您已接受此免责声明。

## 目录

- [项目简介](#项目简介)
- [目录结构](#目录结构)
- [使用方式](#使用方式)
- [自动更新](#自动更新)
- [特别说明](#特别说明)
- [许可](#许可)
- [特别鸣谢](#特别鸣谢)

## 项目简介

本项目汇总 Surge、Loon、Shadowrocket、mihomo 等客户端的规则集与去广告模块，内容收集于互联网开源项目。规则由 GitHub Actions 定时从上游拉取，经合并、清洗、排序去重后提交，可直接通过 Raw 地址引用。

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

## 特别说明

- 本库中内容均收集于互联网开源项目，在此对原作者表示衷心的感谢。同时，我们谴责将他人内容标注为自己原创的行为。
- 本项目涉及的脚本仅用于资源共享和学习研究，不能保证其合法性、准确性、完整性和有效性，请根据情况自行判断。
- 间接使用该项目的任何用户，包括但不限于建立 VPS 或在某些行为违反国家/地区法律或相关法规的情况下进行传播，本项目对于由此引起的任何隐私泄漏或其他后果概不负责。
- 请勿将本项目的任何内容用于商业或非法目的，否则后果自负。
- 如果任何单位或个人认为该项目的脚本可能涉嫌侵犯其权利，则应及时通知并提供身份证明、所有权证明，我将在收到认证文件后删除相关脚本。
- 对任何脚本问题概不负责，包括但不限于由任何脚本错误导致的任何损失或损害。
- 您必须在下载后的 24 小时内从计算机或手机中完全删除以上内容。

## 许可

本项目采用权利保留声明，不是 MIT、Apache、GPL 等开源许可证：禁止 Fork、禁止转载或发布至国内平台、禁止任何商业或非法用途。完整条款见 [LICENSE](LICENSE)。

## 特别鸣谢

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

### 其他

- [@massgravel](https://github.com/massgravel/Microsoft-Activation-Scripts)
