#!name=Hey微博！
#!desc=v28：支持微博 16.12.0、微博轻享版 7.2.9。主要功能：去除开屏广告及点赞领钱等各类弹窗广告，去信息流、评论区广告，封掉任务中心，精简首页和我的页面。自定义：模块参数（隐藏顶栏推荐、屏蔽投票微博、精简评论区等）；轻享版另在「我 → 设置 → 极简模式」。
#!author=Hey-sayiwanna
#!category=Surge去广告
#!date=2026-12-15
#!version=28
#!arguments=隐藏顶栏推荐:0,锁定推荐频道:0,屏蔽投票微博:1,热搜改单列:0,精简评论区:1,我的页宫格:8,精简我的页:1,精简消息页:1,去除AI智搜:1,轻享消息动态:1,脚本引擎:jsc
#!arguments-desc=1. 隐藏顶栏推荐：0=保留顶栏「推荐」二字（默认），1=主版顶栏彻底隐藏「推荐」仅留「关注」\n2. 锁定推荐频道：0=不锁定个人频道，你在App内可随时自由添加/删除/排序新频道，同时将频道自动刷新推迟60年并自动剔除微博大赏·精选等官方活动栏（默认推荐）；也可填 热门/实时/同城 强制固定\n3. 屏蔽投票微博：1=在主版与轻享版关注、推荐/热门/实时/同城、探索发现、搜索、超话与视频流中自动过滤带「微博投票」卡片的水帖（含转发投票帖，不误伤带 AI 观点总结的普通微博，默认），0=保留\n4. 热搜改单列：0=保留原版双列热搜样式（默认），1=改为单列显示完整长标题\n5. 精简评论区：1=主版评论区对齐轻享版极简样式，去掉「首评」角标与全部会员皇冠/等级挂件（默认），0=保留原样\n6. 我的页宫格：8=保留主版「我」页面完整两排8个图标（默认），4=仅留第一排4个图标（相册·赞收藏·浏览记录·草稿箱）\n7. 精简我的页：1=去除VIP横幅与「每日签到/做任务」横排等不可关推广，默认底部只留「更多功能」栏，你在「更多功能」里开启的任何模块（如超话·钱包等）均原样显示（默认），0=仅去广告\n8. 精简消息页：1=去掉消息页左上角「发现群」并隐藏钱包·活动·微博小秘书等营销通知夹（不影响动态页，默认），0=仅去广告\n9. 去除AI智搜：1=移除帖子详情·视频半屏评论区左下角·搜索里的微博智搜/罗伯特AI图标及预载（默认），0=保留\n10. 轻享消息动态：1=轻享版初始默认开启消息动态模式（后续你在轻享版「我->极简模式设置->极简模式」里拨动任意一项开关均由 Surge 本地持久化接管并实时生效，默认），0=初始默认关闭\n11. 脚本引擎：jsc=极速高并发无排队（默认推荐），webview=兼容备用

[Rule]
# v27：点赞 / 评论 / 关注后弹「领钱 / 10积分」奖励弹窗走消息推送网关长连接（gw.im 被拒后 App 继续回退带编号备用网关 gw1.im.weibo.cn:8080，动作后 0.39 秒明文下发 rewardType:1 弹窗），连同 im.weibo.cn 下除私信（api / quicapi）外的全部 8080/8070 推送网关及全国三网推送网关 IP 整条断掉（不用 NO-DROP 防长连接高频重连）；私信走 api.im.weibo.cn / quicapi.im.weibo.cn，不受影响
DOMAIN,gateway.im.weibo.cn,REJECT,pre-matching
DOMAIN,gw.im.weibo.cn,REJECT,pre-matching
DOMAIN,gw1.im.weibo.cn,REJECT,pre-matching
DOMAIN,gw2.im.weibo.cn,REJECT,pre-matching
DOMAIN,gw3.im.weibo.cn,REJECT,pre-matching
DOMAIN,kylin.im.weibo.cn,REJECT,pre-matching
DOMAIN,quicgateway.im.weibo.cn,REJECT,pre-matching
DOMAIN,quic.im.weibo.cn,REJECT,pre-matching
AND,((DOMAIN-SUFFIX,im.weibo.cn),(OR,((DEST-PORT,8080),(DEST-PORT,8070))),(NOT,((DOMAIN,api.im.weibo.cn))),(NOT,((DOMAIN,quicapi.im.weibo.cn)))),REJECT
AND,((IP-CIDR,116.133.8.132/32,no-resolve),(OR,((DEST-PORT,8080),(DEST-PORT,8070)))),REJECT
AND,((IP-CIDR,111.13.225.45/32,no-resolve),(OR,((DEST-PORT,8080),(DEST-PORT,8070)))),REJECT
AND,((IP-CIDR,49.7.37.32/32,no-resolve),(OR,((DEST-PORT,8080),(DEST-PORT,8070)))),REJECT
AND,((IP-CIDR,125.94.246.102/32,no-resolve),(OR,((DEST-PORT,8080),(DEST-PORT,8070)))),REJECT
AND,((IP-CIDR,36.51.224.17/32,no-resolve),(OR,((DEST-PORT,8080),(DEST-PORT,8070)))),REJECT
AND,((IP-CIDR,202.108.0.32/32,no-resolve),(OR,((DEST-PORT,8080),(DEST-PORT,8070)))),REJECT
AND,((IP-CIDR,36.51.224.90/32,no-resolve),(OR,((DEST-PORT,8080),(DEST-PORT,8070)))),REJECT
AND,((IP-CIDR,111.13.89.162/32,no-resolve),(OR,((DEST-PORT,8080),(DEST-PORT,8070)))),REJECT

# 微博私有 HTTPDNS 与 Spotlight 词包秒拒：仅按域名与明文 HTTP appkey 路径精准秒断，严禁封禁共用网关 IP 以免误伤 m.weibo.cn / WBox 小程序
DOMAIN,dns.weibo.cn,REJECT-NO-DROP,pre-matching
DOMAIN,spotlight.sinaimg.cn,REJECT-NO-DROP,pre-matching
URL-REGEX,^http:\/\/(?:[0-9]+\.){3}[0-9]+(?:\/v?\d+)?\/(?:sign_)?(?:(?:d|ss)[46]?|resolve)\?appkey=,REJECT-NO-DROP

# 纯广告图片、曝光监播与第三方开屏 SDK 秒断（仅拦纯静态曝光/监播子域，不拦 sdkapp/bootrealtime 主域以防客户端重试卡顿）
DOMAIN-SUFFIX,api.touch-moblie.com,REJECT-NO-DROP,pre-matching
DOMAIN,huodong.weibo.cn,REJECT-NO-DROP,pre-matching
DOMAIN,adstrategy.biz.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,kadmimage.biz.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,brandvideo.biz.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,adimg.uve.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,adimg.vue.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,fastimage.uve.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,click.uve.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,datacollection.uve.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,preload-click.uve.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,preload-impression.uve.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,zymo.mps.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,alitui.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,alitui.weibo.com.cn,REJECT-NO-DROP,pre-matching
DOMAIN,wax.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,wax.weibo.com.cn,REJECT-NO-DROP,pre-matching
DOMAIN,tui.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,adpinpai.video.weibocdn.com,REJECT-NO-DROP,pre-matching
DOMAIN,game.weibo.com,REJECT-NO-DROP,pre-matching
DOMAIN,game.weibo.cn,REJECT-NO-DROP,pre-matching
DOMAIN,sbeacon.sina.com.cn,REJECT-NO-DROP,pre-matching

# 关键流畅度保障：显式放行双端 API、WBox H5、图片视频 CDN 与互联 SDK 直连（跳过末尾 GEOIP CN 同步 DNS 解析锁）
DOMAIN-SUFFIX,uve.weibo.com,DIRECT
DOMAIN-SUFFIX,weibo.com,DIRECT
DOMAIN-SUFFIX,weibocdn.com,DIRECT
DOMAIN-SUFFIX,weibo.cn,DIRECT
DOMAIN-SUFFIX,sinaimg.cn,DIRECT
DOMAIN-SUFFIX,sina.cn,DIRECT
DOMAIN-SUFFIX,sinajs.cn,DIRECT
DOMAIN-SUFFIX,xdrun.com,DIRECT
DOMAIN-SUFFIX,connect.qq.com,DIRECT

[Map Local]
# v25：任务中心整个封掉——网页本地回一张「已关闭」空页（能关就自动关），任务 / 签到 / 积分接口本地回空
^https?:\/\/m\.weibo\.cn\/c\/checkin(?:\?|#|$) data-type=text data="<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>任务中心已关闭</title></head><body style='margin:0;padding-top:40vh;text-align:center;font:15px -apple-system,sans-serif;color:#999'>任务中心已被去广告模块关闭<script>try{window.WeiboJSBridge&&WeiboJSBridge.invoke('closeWindow')}catch(e){}</script></body></html>" status-code=200 header="Content-Type:text/html; charset=utf-8"
^https?:\/\/m\.weibo\.cn\/c\/checkin\/ data-type=text data="{\"ok\":0,\"msg\":\"\",\"data\":{}}" status-code=200 header="Content-Type:application/json"

# 屏蔽启动时 SDK 监控与动态动效广告资源包预拉取
^https?:\/\/sdkmonitor\.biz\.weibo\.com\/common-resource(?:\?|$) data-type=text data="{}" status-code=200 header="Content-Type:application/json"

# 屏蔽每点开帖子后台自动预载的「微博智搜」AI 聊天卡片与追问词生成
^https?:\/\/ai\.s\.weibo\.com\/api\/chat\/pm\/preload\.json data-type=text data="{\"code\":0,\"data\":{}}" status-code=200 header="Content-Type:application/json"
^https?:\/\/m?api\.weibo\.c(?:n|om)\/2\/direct_messages\/ai_may_be_ask_(?:show|generate)(?:\?|$) data-type=text data="{\"code\":0,\"data\":{}}" status-code=200 header="Content-Type:application/json"

# 阻断首页左上角「超话」侧边抽屉流预载与拉取（223KB -> 40B 本地 0ms 秒空，不影响正常点进单个超话社区）
^https?:\/\/m?api\.weibo\.c(?:n|om)\/2\/statuses\/container_timeline_topic\?(?:.*&)?(?:fid|flowId|fromlog)=232590_-_left_discovery data-type=text data="{\"items\":[],\"moreInfo\":{\"noMore\":true}}" status-code=200 header="Content-Type:application/json"

# 屏蔽首页关注流顶部整排直播头像横栏
^https?:\/\/m?api\.weibo\.c(?:n|om)\/2\/(?:!\/)?live\/media_homelist(?:\?|$) data-type=text data="{\"code\":100000,\"data\":[],\"msg\":\"succ\"}" status-code=200 header="Content-Type:application/json"

# 屏蔽点赞与刷视频突发「领金币 / +0.03元现金 / 限时宝箱红包」外部任务激励、自动签到弹窗及任务弹窗接口（1.7KB -> 本地 56B 0ms 秒空）
^https?:\/\/m?api\.weibo\.c(?:n|om)\/2\/(?:!\/(?:task|ug)\/[\w\/]*|checkin\/(?:add|show|list|stream|popup|task|reward|info)|ug\/(?:checkin|task|gold|coin|incentive|welfare)\/[\w\/]*)(?:\?|$) data-type=text data="{\"status\":40000,\"show\":0,\"show_time\":0,\"msg\":\"\",\"data\":{}}" status-code=200 header="Content-Type:application/json"

# 屏蔽双端信息流广告拉取、评论弹幕、正向推荐流、好友气泡、每日弹窗与红包轮询（严禁拦 push/applet、messageflow 与 cardlist?v_f=2，确保联系人/个性图标/浏览记录/动态页 100% 正常）
^https?:\/\/m?api\.weibo\.c(?:n|om)\/2\/(?:ad\/[\w\/]*|comments\/bullet_screens|statuses\/(?:container_positive|push_info|friends\/bubble)|ug\/(?:checkin\/(?:list|stream)|read\/redpacket\/config)|push\/(?:daily|info)|!\/multimedia\/video\/red_package\/[\w\/]*|video\/(?:redpacket|tiny_video_info_show)|photo\/info|vote\/get_vote_detail|account\/recommend_interesttags|profile\/recommend_popuser)(?:\?|$) data-type=text data="{}" status-code=200 header="Content-Type:application/json"

# 屏蔽搜索框滚动热词轮询、超话底部红点与弹窗/Toast 挂件（保留 search/container_discover 正常发现流内容）
^https?:\/\/m?api\.weibo\.c(?:n|om)\/2\/(?:!\/chaohua\/discovery\/home_bottom\/switch|!\/huati\/(?:discovery_home_bottom_getdotinfo|mobile_discovery_searchchange)|!\/wbox\/\w+\/(?:home_bottom_modal|home_bottom_toast|interest_category)|!\/(?:search\/finder_nav_polling|sug\/list\/finderchange|was\/finder\/searchbarchange)|search\/finder_nav_polling|hot\/hours_spotlight|!\/mi\/api\/sap)(?:\?|$) data-type=text data="{}" status-code=200 header="Content-Type:application/json"

# 微博轻享版专属：本地 0ms 秒回开屏联投广告、搜索框默认推广填词、热搜推荐用户与私信绿洲树洞推荐位
^https?:\/\/weibointl\.api\.weibo\.c(?:n|om)\/portal\.php\?(?:.*&)?a=get_coopen_ads(?:&|$) data-type=text data="{\"retcode\":0,\"info\":\"\",\"data\":{\"ad_list\":[],\"pic_ad\":[],\"gdt_video_ad_ios\":[],\"gdt_video_ad_android\":{},\"display_ad\":0,\"close_cyt\":1,\"ad_ios_id\":null,\"app_ad_ios_id\":null,\"reserve_ad_ios_id\":\"\",\"reserve_app_ad_ios_id\":\"\",\"ad_duration\":604800,\"ad_cd_interval\":604800}}" status-code=200 header="Content-Type:application/json"
^https?:\/\/weibointl\.api\.weibo\.c(?:n|om)\/portal\.php\?(?:.*&)?a=get_searching_info(?:&|$) data-type=text data="{\"retcode\":0,\"info\":\"\",\"data\":{\"expiration_time\":\"86400\",\"cards\":[{\"tip\":\"搜索微博\",\"word\":\"\"}]}}" status-code=200 header="Content-Type:application/json"
^https?:\/\/weibointl\.api\.weibo\.c(?:n|om)\/portal\.php\?(?:.*&)?a=(?:hot_search_users|treehole)(?:&|$) data-type=text data="{\"retcode\":0,\"info\":\"\",\"data\":[],\"ext\":{}}" status-code=200 header="Content-Type:application/json"

# 微博轻享版 7.2.7+ 广点通/灵云开屏竞价与摇一摇广告决策接口 + 实时开屏快速跳过(4016)
^https?:\/\/tqt\.weibo\.cn\/(?:api\/fortune\/decisionMaker|data\/collect\.php|sdk\/v\d+\/conf) data-type=text data="{}" status-code=200 header="Content-Type:application/json"
^https?:\/\/bootrealtime\.uve\.weibo\.com\/v\d+\/ad\/realtime data-type=text data="{\"code\":4016}" status-code=200 header="Content-Type:application/json"
^https?:\/\/sdkapp\.uve\.weibo\.com\/interface\/sdk\/(?:get-lbs-cell-info\.php|sdkconfig\.php) data-type=text data="{}" status-code=200 header="Content-Type:application/json"

[Script]
# 极速接管「微博」主版与双端共用核心流（轻享版 c=weicoabroad 自动豁免长文展开/帖子详情/主页等透传接口，零缓冲直通提速）
WeiboPure-Main = type=http-response,pattern=^https?:\/\/m?api\.weibo\.c(?:n|om)\/2\/(?:push\/active|account\/login|users\/show|device\/get|remind\/unread_count|client\/(?:publisher_list|abserver_list|get_grayfeature|interrupt|skin)|!\/client\/light_skin|checkin\/[\w\/]*|groups\/(?:allgroups(?:\/v\d+)?|timeline)|cardlist|page|0?flowpage|flowlist|searchall|search\/(?:finder|container_discover|container_timeline)|!\/huati\/discovery_home_bottom_channels|container\/(?:asyn|get_item)|statuses\/(?:(?!.*[?&]c=weicoabroad)(?:container_detail(?=\?|$)|extend|show|longtext_show_batch)|container_detail_(?:comment|mix|forward)|container_timeline(?:_hot|_topic|_topicpage|_unread)?|unread_hot_timeline|unread_friends_timeline|unread_topic_timeline|friends\/timeline|friends_timeline|repost_timeline|video_mixtimeline)|\w{5}\/(?:statuses_unread_hot_timeline|timeline|cardlist)|comments\/(?:build_comments|mix_comments)|(?!.*[?&]c=weicoabroad)profile\/(?:me|userinfo|container_timeline|statuses\/tab|dealatt)|(?!.*[?&]c=weicoabroad)like\/set_like|friendships\/(?:create|destroy)|direct_messages\/user_list|messageflow\/notice|video\/(?:remind_info|home_channels|detail_frame|comment_half_screen|flow_video_list|flow_stream|flow_stream_cache|tiny_stream_video_list|full_screen_stream|tiny_stream_mid_detail|community_tab))(?:\?|$),requires-body=1,max-size=1572864,timeout=5,engine={{{脚本引擎}}},argument="隐藏顶栏推荐={{{隐藏顶栏推荐}}}&锁定推荐频道={{{锁定推荐频道}}}&屏蔽投票微博={{{屏蔽投票微博}}}&热搜改单列={{{热搜改单列}}}&精简评论区={{{精简评论区}}}&我的页宫格={{{我的页宫格}}}&精简我的页={{{精简我的页}}}&精简消息页={{{精简消息页}}}&去除AI智搜={{{去除AI智搜}}}&轻享消息动态={{{轻享消息动态}}}",script-path=https://raw.githubusercontent.com/Hey-sayiwanna/Surge-Modules/main/Weibo/WeiboPure.v28.js,script-update-interval=86400

# 接管「微博轻享版」portal.php（含极简模式本地持久化、VIP专属设置去图标解锁、探索页/趋势页联动）、主版私信入口与桌面图标/皮肤解锁
WeiboPure-IntlAndVip = type=http-response,pattern=^https?:\/\/(?:weibointl\.api\.weibo\.c(?:n|om)\/portal\.php\?(?:.*&)?a=(?!(?:get_coopen_ads|get_searching_info|hot_search_users|treehole|get_feedback|show|user_footprint_new|forbid_footprint)(?:&|$))\w+|new\.vip\.weibo\.cn\/(?:aj\/(?:appicon|iconstyle)\/\w+|littleskin\/preview)|dp\.im\.weibo\.cn\/entrance(?:\?|$)),requires-body=1,max-size=524288,timeout=5,engine={{{脚本引擎}}},argument="隐藏顶栏推荐={{{隐藏顶栏推荐}}}&锁定推荐频道={{{锁定推荐频道}}}&屏蔽投票微博={{{屏蔽投票微博}}}&热搜改单列={{{热搜改单列}}}&精简评论区={{{精简评论区}}}&我的页宫格={{{我的页宫格}}}&精简我的页={{{精简我的页}}}&精简消息页={{{精简消息页}}}&去除AI智搜={{{去除AI智搜}}}&轻享消息动态={{{轻享消息动态}}}",script-path=https://raw.githubusercontent.com/Hey-sayiwanna/Surge-Modules/main/Weibo/WeiboPure.v28.js,script-update-interval=86400

# 接管双端开屏广告预下载清理（清空本地缓存开屏订单）
WeiboPure-Splash = type=http-response,pattern=^https?:\/\/(?:bootpreload\.uve\.weibo\.com\/v\d+\/ad\/preload|sdkapp\.uve\.weibo\.com\/interface\/sdk\/sdkad\.php|wbapp\.uve\.weibo\.com\/(?:preload\/get_ad|wbapplua\/wbpullad\.lua))(?:\?|$),requires-body=1,max-size=524288,timeout=5,engine={{{脚本引擎}}},script-path=https://raw.githubusercontent.com/Hey-sayiwanna/Surge-Modules/main/Weibo/WeiboPure.v28.js,script-update-interval=86400

# v21：任务中心（m.weibo.cn 签到页）去活动大弹窗、回归红包等弹窗，签到、任务、积分与提现照常
WeiboPure-TaskCenter = type=http-response,pattern=^https?:\/\/m\.weibo\.cn\/c\/(?:checkin\/ug\/v2\/signin\/signin|mecard\/cardv3),requires-body=1,max-size=524288,timeout=5,engine={{{脚本引擎}}},script-path=https://raw.githubusercontent.com/Hey-sayiwanna/Surge-Modules/main/Weibo/WeiboPure.v28.js,script-update-interval=86400

[MITM]
hostname = %APPEND% api.weibo.cn, mapi.weibo.com, weibointl.api.weibo.cn, dp.im.weibo.cn, m.weibo.cn, *.uve.weibo.com, tqt.weibo.cn, new.vip.weibo.cn, ai.s.weibo.com, sdkmonitor.biz.weibo.com
