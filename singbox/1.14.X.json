{
  "$schema": "https://sing-box.sagernet.org/schema.json",
  "inbounds": [
    {
      "listen": "::",
      "listen_port": 8443,
      "tag": "anytls-in",
      "tls": {
        "certificate_path": "/etc/sing-box/cert.pem",
        "enabled": true,
        "key_path": "/etc/sing-box/key.pem",
        "min_version": "1.2",
        "server_name": "home.example.com"
      },
      "type": "anytls",
      "users": [
        {
          "name": "xiaobai",
          "password": "CHANGE_ME_xiaobai_password"
        }
      ]
    }
  ],
  "log": {
    "level": "info",
    "timestamp": true
  },
  "outbounds": [
    {
      "tag": "direct",
      "type": "direct"
    }
  ]
}
