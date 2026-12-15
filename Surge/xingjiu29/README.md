# xingjiu29（杏九）Surge 模块

xingjiu29 全部 15 个仓库的 Loon 插件，经 Script-Hub **beta** 版转换成的 Surge 模块（2026-12-14 转换）。

| 模块 | 应用 | 源插件 |
|---|---|---|
| 3HK.sgmodule | 3HK | xingjiu29/3HK |
| Damai.sgmodule | 大麦 | xingjiu29/Damai |
| Dianping.sgmodule | 大众点评 | xingjiu29/Dianping |
| Fliggy.sgmodule | 飞猪 | xingjiu29/Fliggy |
| Freshippo.sgmodule | 盒马 | xingjiu29/Freshippo |
| Haidilao.sgmodule | 海底捞 | xingjiu29/Haidilao |
| KFC.sgmodule | 肯德基 | xingjiu29/KFC（插件文件名为 KFC） |
| Meruki.sgmodule | 挖煤姬 | xingjiu29/Meruki |
| Paijitang.sgmodule | 拍机堂 | xingjiu29/Paijitang |
| Poizon.sgmodule | 得物 | xingjiu29/Poizon |
| SamsClub.sgmodule | 山姆 | xingjiu29/SamsClub |
| Taobao.sgmodule | 淘宝 | xingjiu29/Taobao |
| Tmall.sgmodule | 天猫 | xingjiu29/Tmall |
| Umetrip.sgmodule | 航旅纵横 | xingjiu29/Umetrip |
| foodpanda.sgmodule | foodpanda | xingjiu29/foodpanda |

说明：

- 转换时逐个核对过脚本路径、MITM 域名和参数占位符，无缺失；未在 Surge 真机测试。
- 得物源插件的 2 条 `DOMAIN-SUFFIX,PROXY` 规则被 Script-Hub 丢弃（Surge 策略名不通用）。
- 淘宝按最新插件转换；源仓库自带的原生 sgmodule 比插件旧，未采用。
- 源插件更新后需重新用 Script-Hub beta 转换，不要用正式版。
