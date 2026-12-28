#!/usr/bin/env python3
# discover-ikelee.py 离线 mock 测试，不连真实站点
# 跑法：python3 .github/scripts/test-discover-ikelee.py

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("discover-ikelee.py")
CONF = (
    "# 测试清单\n"
    "Alpha_ads.sgmodule | https://kelee.one/Tool/Loon/Lpx/Alpha_remove_ads.lpx\n"
    "Beta.sgmodule | https://kelee.one/Tool/Loon/Lpx/Beta.lpx\n"
    "Gamma_ads.sgmodule | https://kelee.one/Tool/Loon/Lpx/Gamma_remove_ads.lpx\n"
    "Delta_ads.sgmodule | https://kelee.one/Tool/Loon/Lpx/Delta_remove_ads.lpx\n"
    "Epsilon_ads.sgmodule | https://kelee.one/Tool/Loon/Lpx/Epsilon_remove_ads.lpx\n"
)


def index(*names):
    return {"lists": [
        {"name": n, "url": f"loon://import?plugin=https://hub.kelee.one/plugins/{n}"}
        for n in names
    ]}


BASE = ["Alpha_remove_ads.lpx", "Beta.lpx", "Gamma_remove_ads.lpx",
        "Delta_remove_ads.lpx", "Epsilon_remove_ads.lpx"]


def run(payload, excluded="", args=()):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "conf").write_text(CONF, encoding="utf-8")
        (tmp / "excluded").write_text(excluded, encoding="utf-8")
        (tmp / "index.json").write_text(
            payload if isinstance(payload, str) else json.dumps(payload),
            encoding="utf-8",
        )
        env = {
            **os.environ,
            "IKELEE_CONF": str(tmp / "conf"),
            "IKELEE_EXCLUDED": str(tmp / "excluded"),
            "IKELEE_INDEX_URL": (tmp / "index.json").as_uri(),
        }
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            env=env, capture_output=True, text=True,
        )
        return result, (tmp / "conf").read_text(encoding="utf-8")


def check(name, condition, detail=""):
    print(f"{'OK' if condition else 'FAIL'} {name} {detail}")
    return condition


def main():
    ok = True
    # 新增：ads 与非 ads 各一，命名映射与字母序插入
    result, conf = run(index(*BASE, "Zeta_remove_ads.lpx", "Eta.lpx"))
    ok &= check("新增", result.returncode == 0
                and "Eta.sgmodule | https://hub.kelee.one/plugins/Eta.lpx" in conf
                and "Zeta_ads.sgmodule" in conf
                and conf.index("Eta.sgmodule") < conf.index("Gamma_ads.sgmodule"),
                result.stdout + result.stderr)
    # 无新增：清单不变
    result, conf = run(index(*BASE))
    ok &= check("无新增", result.returncode == 0 and conf == CONF, result.stdout)
    # report-only：有候选不写清单
    result, conf = run(index(*BASE, "Zeta_remove_ads.lpx"), args=("--report-only",))
    ok &= check("report-only", result.returncode == 0 and conf == CONF
                and "Zeta_remove_ads.lpx" in result.stdout, result.stdout)
    # 排除名单：跳过不加回
    result, conf = run(index(*BASE, "Zeta_remove_ads.lpx"),
                       excluded="# 手动删过\nZeta_remove_ads.lpx\n")
    ok &= check("排除名单", result.returncode == 0 and conf == CONF
                and "排除名单跳过" in result.stdout, result.stdout)
    # 索引异常：结构变、条目骤减、重名、不是 JSON，清单都不动
    for name, payload in [
        ("结构变", {"items": []}),
        ("条目骤减", index("Alpha_remove_ads.lpx")),
        ("重名", index(*BASE, "Beta.lpx")),
        ("不是JSON", "<html>验证页</html>"),
        ("新增过多", index(*BASE, *[f"New{i}_remove_ads.lpx" for i in range(21)])),
    ]:
        result, conf = run(payload)
        ok &= check(f"索引异常-{name}", result.returncode == 1 and conf == CONF,
                    result.stdout + result.stderr)
    # URL 白名单：新插件地址不是 hub.kelee.one 的 https /plugins/ 地址，拦截不入清单
    for name, plugin_url in [
        ("外站域名", "https://evil.example/plugins/Zeta_remove_ads.lpx"),
        ("仿冒子域名", "https://hub.kelee.one.evil.example/plugins/Zeta_remove_ads.lpx"),
        ("userinfo仿冒", "https://hub.kelee.one@evil.example/plugins/Zeta_remove_ads.lpx"),
        ("http协议", "http://hub.kelee.one/plugins/Zeta_remove_ads.lpx"),
        ("路径不符", "https://hub.kelee.one/other/Zeta_remove_ads.lpx"),
        ("带查询串", "https://hub.kelee.one/plugins/Zeta_remove_ads.lpx?x=1"),
    ]:
        payload = index(*BASE)
        payload["lists"].append(
            {"name": "Zeta", "url": f"loon://import?plugin={plugin_url}"})
        result, conf = run(payload)
        ok &= check(f"URL白名单-{name}", result.returncode == 1 and conf == CONF
                    and "白名单" in result.stdout,
                    result.stdout + result.stderr)
    # 候选互撞：Zeta_ads.lpx 与 Zeta_remove_ads.lpx 都映射 Zeta_ads.sgmodule，中止不写
    result, conf = run(index(*BASE, "Zeta_ads.lpx", "Zeta_remove_ads.lpx"))
    ok &= check("候选互撞", result.returncode == 1 and conf == CONF
                and "互撞" in result.stdout, result.stdout + result.stderr)
    # 候选互撞（大小写不同也算撞）
    result, conf = run(index(*BASE, "Zeta_ads.lpx", "zeta_remove_ads.lpx"))
    ok &= check("候选互撞-大小写", result.returncode == 1 and conf == CONF
                and "互撞" in result.stdout, result.stdout + result.stderr)
    # 上游消失：只报告不删
    result, conf = run(index(*BASE[:-1]))
    ok &= check("消失不删", result.returncode == 0 and conf == CONF
                and "Epsilon_remove_ads.lpx" in result.stdout, result.stdout)
    print("全部通过" if ok else "有失败")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
