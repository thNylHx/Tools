# 家里服务器 sing-box AnyTLS 配置

按 sing-box 1.14.9（当前稳定版）写的。服务端 `server.json`，客户端 `client.json`。
单用户版：只有 xiaobai 一个用户，连进来可访问家里局域网和互联网。暂时不考虑 muse，以后要加再加用户和限制规则。

## 先替换这几处占位

| 占位 | 换成 |
|---|---|
| `home.example.com` | 你的域名（DDNS 解析到家里公网 IP，服务端和客户端都要换） |
| `CHANGE_ME_xiaobai_password` | 随机长密码，服务端和客户端填同一个 |
| `/etc/sing-box/cert.pem`、`key.pem` | 域名证书和私钥的实际路径 |

生成密码：`openssl rand -base64 24`。

## 部署顺序

1. **确认家里有公网入口**：宽带要有公网 IPv4 或公网 IPv6。没有公网 IP（大内网/CGNAT）的话，外面连不进来，这套配置用不了，得先向运营商要公网 IP 或改走中转。
2. **域名 DDNS**：把 `home.example.com` 解析到家里公网 IP，IP 变了自动更新。不要开 Cloudflare 代理（橙色云），要灰色云直连。
3. **路由器端口转发**：TCP 8443 转发到家里服务器的局域网 IP:8443。用 8443 是因为家宽常封 80/443 入站；确认 443 没被封也可以改回 443（服务端 `listen_port` 和客户端端口一起改）。
4. **证书**：给域名签一张正规证书（Let's Encrypt 等）。家里 80 端口多半不通，用 DNS-01 验证签发（acme.sh / certbot 都支持），把 fullchain 和私钥放到配置里写的路径，续期后记得同步过去并重启 sing-box。不要用自签证书 + 客户端跳过验证。
5. **服务器防火墙**：放行 TCP 8443 入站。
6. **检查并启动**：
   ```bash
   sing-box check -c /etc/sing-box/config.json
   sing-box run -c /etc/sing-box/config.json
   ```
   长期运行用 systemd 服务托管（`ExecStart=/usr/bin/sing-box run -c /etc/sing-box/config.json`，`Restart=on-failure`）。
7. **在外面测试**：用手机流量（关 Wi-Fi）连客户端，能打开家里局域网设备和正常上网即通。

## 客户端写法

### sing-box（client.json 已备好）
本地开 mixed 代理 `127.0.0.1:2080`，全部流量走 AnyTLS 回家。

### mihomo
```yaml
proxies:
  - name: Home-AnyTLS
    type: anytls
    server: home.example.com
    port: 8443
    password: "CHANGE_ME_xiaobai_password"
    sni: home.example.com
    client-fingerprint: chrome
    udp: true
```

### Surge（iOS 5.17.0+ / Mac 6.4.3+）
```
[Proxy]
Home-AnyTLS = anytls, home.example.com, 8443, password=CHANGE_ME_xiaobai_password, sni=home.example.com
```

## 说明

- AnyTLS 只走 TCP，UDP 通过 UoT 封装在 TCP 里转发，客户端开 `udp: true` 即可。
- `padding_scheme` 没写，用默认填充方案，不用改。
- 密码是唯一凭证（用户名只是标签），所以密码要够长够随机，且不要复用。
- 2026-12-15 已用官方 sing-box 1.14.9 本体实测：server.json（临时自签证书）、client.json、server.json 加可选 DNS 段，三份 `sing-box check` 全部通过；本地端到端连通测试通过（正确密码经 AnyTLS 转发成功，错误密码被服务端拒绝）。正式部署前在服务器上再跑一次 `sing-box check`。

## 可选：加 DNS（默认没加）

服务端不写 `dns` 也能跑：客户端把域名发过来，sing-box 用服务器系统 DNS（`/etc/resolv.conf`）解析。
只有一种情况建议加：服务器系统 DNS 是公共 DNS、解析不了家里局域网设备名（如 `nas.lan`），想在外面用设备名访问家里设备。这时把下面两段加进 `server.json`，`192.168.1.1` 换成家里路由器 IP：

```json
"dns": {
  "servers": [
    { "type": "udp", "tag": "lan-dns", "server": "192.168.1.1" }
  ],
  "final": "lan-dns"
},
"route": {
  "default_domain_resolver": "lan-dns",
  "final": "direct"
}
```

客户端也不用加：Surge / mihomo 自己管 DNS；sing-box 客户端的 mixed 代理会把域名交给服务端解析。只有客户端用 TUN 全局模式时才需要单独配 DNS 劫持，那是客户端的事，和服务端无关。
