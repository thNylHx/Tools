# Tools

> 代理规则与去广告模块合集，适配 Surge / Loon / Shadowrocket / mihomo 等客户端。

## 致敬开源精神 净化网络环境

> [!CAUTION]
> **禁止 FORK，禁止任何形式的转载或发布至国内平台。**
>
> 任何以任何方式查看此项目的人或直接或间接使用该项目的使用者都应仔细阅读此声明。
> 保留随时更改或补充此免责声明的权利。
> 一旦使用并复制了该项目的任何文件，则视为您已接受此免责声明。

## 目录

- [项目简介](#项目简介)
- [目录结构](#目录结构)
- [自动更新](#自动更新)
- [特别说明](#特别说明)
- [特别鸣谢](#特别鸣谢)

## 项目简介

本项目汇总 Surge、Loon、Shadowrocket、mihomo 等客户端的规则集与去广告模块，内容收集于互联网开源项目。规则由 GitHub Actions 定时从上游同步、清洗后提交。

## 目录结构

| 目录 | 内容 |
|---|---|
| `Ruleset/Surge` | Surge 规则集：广告拦截、媒体解锁等 |
| `Ruleset/mihomo` | mihomo 规则集：Block / geoip / geosite |
| `Surge/Module` | Surge 去广告模块，含 `Blockads.sgmodule` |
| `Surge/loonlab`、`Surge/ikelee` | 去广告模块上游来源 |
| `Loon`、`Shadowrocket` | 客户端基础配置 |
| `icon` | 图标资源 |

## 自动更新

仓库通过 `.github/workflows/Auto-Update.yml` 定时同步上游规则与模块：香港时间每天 08:25、20:25 自动运行，也可手动触发。拉取后经清洗、提交并推送。

## 特别说明

- 本库中内容均收集于互联网开源项目，在此对原作者表示衷心的感谢。同时，我们谴责将他人内容标注为自己原创的行为。
- 本项目涉及的脚本仅用于资源共享和学习研究，不能保证其合法性、准确性、完整性和有效性，请根据情况自行判断。
- 间接使用该项目的任何用户，包括但不限于建立 VPS 或在某些行为违反国家/地区法律或相关法规的情况下进行传播，本项目对于由此引起的任何隐私泄漏或其他后果概不负责。
- 请勿将本项目的任何内容用于商业或非法目的，否则后果自负。
- 如果任何单位或个人认为该项目的脚本可能涉嫌侵犯其权利，则应及时通知并提供身份证明、所有权证明，我将在收到认证文件后删除相关脚本。
- 对任何脚本问题概不负责，包括但不限于由任何脚本错误导致的任何损失或损害。
- 您必须在下载后的 24 小时内从计算机或手机中完全删除以上内容。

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
