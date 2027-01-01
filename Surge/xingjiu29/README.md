# xingjiu29（杏九）Surge 模块

xingjiu29 的 37 个 Surge 模块（2026-12-14 首次转换，此后由 Actions 自动更新）。上游有原生 Surge 模块的直接用原生的，没有的把 Loon 插件经 Script-Hub **beta** 转换。

| 模块 | 应用 | 源插件 |
|---|---|---|
| 1688.sgmodule | 阿里巴巴 | xingjiu29/1688（原生模块） |
| 3HK.sgmodule | 3HK | xingjiu29/3HK |
| Atour.sgmodule | 亚朵 | xingjiu29/Atour（原生模块） |
| BTG-Homeinns.sgmodule | 首旅如家 | xingjiu29/BTG-Homeinns（原生模块） |
| BaiduMap.sgmodule | 百度地图 | xingjiu29/BaiduMap（原生模块） |
| BurgerKing.sgmodule | 汉堡王中国 | xingjiu29/BurgerKing（原生模块） |
| CAR-Inc..sgmodule | 神州租车 | xingjiu29/CAR-Inc.（原生模块） |
| CHAGEE.sgmodule | 霸王茶姬 | xingjiu29/CHAGEE（原生模块） |
| Cainiao.sgmodule | 菜鸟 | xingjiu29/Cainiao（原生模块） |
| Damai.sgmodule | 大麦 | xingjiu29/Damai |
| Dianping.sgmodule | 大众点评 | xingjiu29/Dianping（原生模块） |
| Fliggy.sgmodule | 飞猪 | xingjiu29/Fliggy |
| Freshippo.sgmodule | 盒马 | xingjiu29/Freshippo（原生模块） |
| H-Would-Group.sgmodule | 华住会 | xingjiu29/H-Would-Group（原生模块） |
| Haidilao.sgmodule | 海底捞 | xingjiu29/Haidilao |
| Hilton.sgmodule | 希尔顿荣誉客会 | xingjiu29/Hilton（原生模块） |
| Jin-Jiang-Hotels.sgmodule | 锦江荟 | xingjiu29/Jin-Jiang-Hotels（原生模块） |
| KFC.sgmodule | 肯德基 | xingjiu29/KFC（原生模块） |
| LuckinCoffee.sgmodule | 瑞幸咖啡 | xingjiu29/LuckinCoffee（原生模块） |
| Maoyan.sgmodule | 猫眼 | xingjiu29/Maoyan（原生模块） |
| McDonalds.sgmodule | 麦当劳 | xingjiu29/McDonalds |
| Meituan-Waimai.sgmodule | 美团外卖 | xingjiu29/Meituan-Waimai（原生模块） |
| Meruki.sgmodule | 挖煤姬 | xingjiu29/Meruki |
| Paijitang.sgmodule | 拍机堂 | xingjiu29/Paijitang |
| PizzaHut.sgmodule | 必胜客 | xingjiu29/PizzaHut（原生模块） |
| Poizon.sgmodule | 得物 | xingjiu29/Poizon |
| RT-MART.sgmodule | 大润发优鲜 | xingjiu29/RT-MART（原生模块） |
| SamsClub.sgmodule | 山姆 | xingjiu29/SamsClub |
| Starbucks.sgmodule | 星巴克中国 | xingjiu29/Starbucks |
| Taobao.sgmodule | 淘宝 | xingjiu29/Taobao（原生模块） |
| Tmall.sgmodule | 天猫 | xingjiu29/Tmall |
| Umetrip.sgmodule | 航旅纵横 | xingjiu29/Umetrip |
| Walmart.sgmodule | 沃尔玛 | xingjiu29/Walmart |
| Xiaoxiang-Supermarket.sgmodule | 小象超市 | xingjiu29/Xiaoxiang-Supermarket（原生模块） |
| Youku.sgmodule | 优酷 | xingjiu29/Youku（原生模块） |
| Zhihu.sgmodule | 知乎 | xingjiu29/Zhihu（原生模块） |
| foodpanda.sgmodule | foodpanda | xingjiu29/foodpanda |

说明：

- 脚本路径、MITM 域名、参数占位符已逐个核对，无缺失；未真机测试。
- 得物源插件的 2 条 `DOMAIN-SUFFIX,PROXY` 规则被 Script-Hub 丢弃（Surge 策略名不通用）。
- xingjiu29 新建带插件或原生模块的仓库会自动加进清单并同步，不用手动添加。
- 更新由 Actions 每日自动同步（`.github/workflows/Convert-Loon.yml`，每天香港时间 01:47，也可手动触发）：先探测上游同名原生 sgmodule，有且参数不落后于插件就直拉，否则拉 Script-Hub 最新 main、用 beta 版转换插件。校验通过才覆盖，单个失败保留旧版。不要用正式版手动转换。
