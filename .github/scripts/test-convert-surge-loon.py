#!/usr/bin/env python3
# convert-surge-loon.py skipped 删除护栏离线 mock 测试，不连真实 GitHub/Script-Hub
# 跑法：python3 .github/scripts/test-convert-surge-loon.py

import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

SCRIPT = Path(__file__).with_name("convert-surge-loon.py")
NAMES = ["A", "B", "C", "D"]


def plugin_text(name, icon=None):
    icon_line = f"#!icon={icon}\n" if icon else ""
    return (f"#!name={name}\n{icon_line}\n[Rule]\n"
            f"DOMAIN,{name.lower()}.example,DIRECT\n")


DORAEMON = ("https://raw.githubusercontent.com/Toperlock/Quantumult/main/"
            "icon/Doraemon/Doraemon-{}.png")


def make_handler(skipped, hub_icon=None):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_body(self, body, content_type="text/plain"):
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path == "/repos/test/Modules/git/trees/main":
                tree = [
                    {"path": f"{name}.sgmodule", "type": "blob"}
                    for name in NAMES
                ]
                self.send_body(json.dumps({"tree": tree}), "application/json")
                return
            parts = path.strip("/").split("/")
            # /test/Modules/main/<name>.sgmodule
            if len(parts) == 4 and parts[:3] == ["test", "Modules", "main"]:
                name = Path(parts[3]).stem
                section = "Host" if name in skipped else "Rule"
                self.send_body(f"#!name={name}\n\n[{section}]\n")
                return
            # Script-Hub: /file/_start_/<raw url>/_end_/<name>.plugin
            if "/_end_/" in path:
                name = Path(path.rsplit("/_end_/", 1)[1]).stem
                self.send_body(plugin_text(name, hub_icon))
                return
            self.send_response(404)
            self.end_headers()

    return Handler


def run(skipped, hub_icon=None, local_icon=None):
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), make_handler(set(skipped), hub_icon))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            out.mkdir()
            for name in NAMES:
                (out / f"{name}.plugin").write_text(
                    plugin_text(name, local_icon), encoding="utf-8")
            (out / "README.md").write_text("旧 README\n", encoding="utf-8")
            base = f"http://127.0.0.1:{server.server_address[1]}"
            env = {
                **os.environ,
                "UPSTREAM_API_URL": base,
                "UPSTREAM_RAW_URL": base,
                "SCRIPT_HUB_URL": base,
            }
            env.pop("GITHUB_TOKEN", None)
            env.pop("GITHUB_OUTPUT", None)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "test/Modules", str(out), "test"],
                env=env, capture_output=True, text=True,
            )
            remaining = sorted(p.name for p in out.glob("*.plugin"))
            readme = (out / "README.md").read_text(encoding="utf-8")
            contents = {p.name: p.read_text(encoding="utf-8")
                        for p in out.glob("*.plugin")}
            return result, remaining, readme, contents
    finally:
        server.shutdown()
        server.server_close()


def check(name, condition, detail=""):
    print(f"{'OK' if condition else 'FAIL'} {name} {detail}")
    return condition


def main():
    ok = True
    all_plugins = [f"{name}.plugin" for name in NAMES]
    # 4 个全 skipped：标红保留全部本地，退出 1，README 不重生成
    result, remaining, readme, _ = run(NAMES)
    ok &= check("全skipped保留退出1", result.returncode == 1
                and remaining == all_plugins
                and readme == "旧 README\n"
                and "::error::" in result.stdout,
                result.stdout + result.stderr)
    # 3 skipped + 1 ok（>半）：标红保留 skipped，退出 1
    result, remaining, readme, _ = run(["A", "B", "C"])
    ok &= check("过半skipped保留退出1", result.returncode == 1
                and remaining == all_plugins
                and readme == "旧 README\n"
                and "::error::" in result.stdout,
                result.stdout + result.stderr)
    # 1 skipped + 3 ok（未过半）：照常删 skipped，退出 0
    result, remaining, readme, _ = run(["A"])
    ok &= check("少数skipped照常删", result.returncode == 0
                and remaining == ["B.plugin", "C.plugin", "D.plugin"]
                and readme != "旧 README\n",
                result.stdout + result.stderr)
    # Script-Hub 给无图标模块随机塞哆啦A梦图标：每轮编号不同不算更新，
    # 保留本地旧图标，更新数为 0
    result, remaining, readme, contents = run(
        [], hub_icon=DORAEMON.format(9999), local_icon=DORAEMON.format(1001))
    ok &= check("随机图标不算更新", result.returncode == 0
                and remaining == all_plugins
                and "更新 0" in result.stdout
                and all(DORAEMON.format(1001) in text
                        for text in contents.values()),
                result.stdout + result.stderr)
    print("全部通过" if ok else "有失败")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
