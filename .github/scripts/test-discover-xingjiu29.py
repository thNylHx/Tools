#!/usr/bin/env python3
# discover-xingjiu29.py 排除名单离线 mock 测试，不连真实 GitHub
# 跑法：python3 .github/scripts/test-discover-xingjiu29.py

import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

SCRIPT = Path(__file__).with_name("discover-xingjiu29.py")
CONF = (
    "# 测试清单\n"
    "Alpha.sgmodule | https://raw.githubusercontent.com/xingjiu29/Alpha/main/Alpha.plugin\n"
)
README = (
    "# xingjiu29 的 1 个 Surge 模块\n\n"
    "| 模块 | 应用 | 源插件 |\n"
    "|---|---|---|\n"
    "| Alpha.sgmodule | Alpha | xingjiu29/Alpha |\n"
)


def make_handler(repos):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_body(self, body, content_type):
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path == "/users/xingjiu29/repos":
                self.send_body(
                    json.dumps([{"name": name} for name in repos]),
                    "application/json",
                )
                return
            parts = path.strip("/").split("/")
            # /repos/xingjiu29/<repo>/contents/
            if len(parts) == 4 and parts[0] == "repos" and parts[3] == "contents":
                repo = parts[2]
                self.send_body(
                    json.dumps([{"name": f"{repo}.plugin", "type": "file"}]),
                    "application/json",
                )
                return
            # /xingjiu29/<repo>/main/<file>
            if len(parts) == 4 and parts[0] == "xingjiu29" and parts[2] == "main":
                self.send_body(f"#!name={parts[1]}\n", "text/plain")
                return
            self.send_response(404)
            self.end_headers()

    return Handler


def run(repos, excluded=None):
    # excluded=None 表示名单文件缺失，字符串表示名单内容（含空串）
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(repos))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "conf").write_text(CONF, encoding="utf-8")
            (tmp / "README.md").write_text(README, encoding="utf-8")
            excluded_path = tmp / "excluded"
            if excluded is not None:
                excluded_path.write_text(excluded, encoding="utf-8")
            base = f"http://127.0.0.1:{server.server_address[1]}"
            env = {
                **os.environ,
                "XINGJIU_CONF": str(tmp / "conf"),
                "XINGJIU_README": str(tmp / "README.md"),
                "XINGJIU_EXCLUDED": str(excluded_path),
                "XINGJIU_API_URL": base,
                "XINGJIU_RAW_URL": base,
            }
            env.pop("GITHUB_TOKEN", None)
            env.pop("GITHUB_OUTPUT", None)
            result = subprocess.run(
                [sys.executable, str(SCRIPT)],
                env=env, capture_output=True, text=True,
            )
            return (
                result,
                (tmp / "conf").read_text(encoding="utf-8"),
                (tmp / "README.md").read_text(encoding="utf-8"),
            )
    finally:
        server.shutdown()
        server.server_close()


def check(name, condition, detail=""):
    print(f"{'OK' if condition else 'FAIL'} {name} {detail}")
    return condition


def main():
    ok = True
    # 排除名单：名单内新仓库不进清单，并打跳过日志
    result, conf, readme = run(
        ["Alpha", "Beta"], excluded="# 手动删过\nBeta\n")
    ok &= check("排除不进清单有日志", result.returncode == 0
                and conf == CONF and readme == README
                and "排除名单跳过" in result.stdout
                and "Beta" in result.stdout,
                result.stdout + result.stderr)
    # 非排除：照常进清单与 README
    result, conf, readme = run(
        ["Alpha", "Gamma"], excluded="# 手动删过\nBeta\n")
    ok &= check("非排除照常进", result.returncode == 0
                and "Gamma.sgmodule |" in conf
                and "/xingjiu29/Gamma/main/Gamma.plugin" in conf
                and "xingjiu29 的 2 个 Surge 模块" in readme
                and "| Gamma.sgmodule | Gamma | xingjiu29/Gamma |" in readme,
                result.stdout + result.stderr)
    # 裸路径取仓库名段：someone/Zeta 排除 Zeta，不误排除 someone
    result, conf, readme = run(
        ["Alpha", "Zeta", "someone"], excluded="someone/Zeta\n")
    ok &= check("裸路径取仓库名段", result.returncode == 0
                and "Zeta.sgmodule |" not in conf
                and "someone.sgmodule |" in conf
                and "排除名单跳过" in result.stdout
                and "Zeta" in result.stdout,
                result.stdout + result.stderr)
    # owner 前缀路径仍排除仓库名段
    result, conf, readme = run(
        ["Alpha", "Eta"], excluded="xingjiu29/Eta\n")
    ok &= check("owner路径取仓库名段", result.returncode == 0
                and conf == CONF and "Eta" in result.stdout,
                result.stdout + result.stderr)
    # 空名单与名单缺失：都无影响，非排除照常进
    for name, excluded in [("空名单", "# 只有注释\n"), ("名单缺失", None)]:
        result, conf, readme = run(["Alpha", "Gamma"], excluded=excluded)
        ok &= check(name, result.returncode == 0
                    and "Gamma.sgmodule |" in conf
                    and "排除名单跳过" not in result.stdout,
                    result.stdout + result.stderr)
    print("全部通过" if ok else "有失败")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
