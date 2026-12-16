"""本地模拟站点，用于验证 checkin.py 的登录 + 签到流程。

用法：python auto-checkin/tests/mock_site.py [端口]
账号：demo / demo123
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

USERS = {"demo": "demo123"}


class Handler(BaseHTTPRequestHandler):
    def _json(self, status, payload, headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        ctype = self.headers.get("Content-Type", "")
        if "json" in ctype:
            try:
                data = json.loads(raw or b"{}")
            except json.JSONDecodeError:
                return self._json(400, {"success": False, "message": "bad json"})
        else:
            data = {k: v[0] for k, v in parse_qs(raw.decode()).items()}

        if self.path == "/login":
            if USERS.get(data.get("username")) != data.get("password"):
                return self._json(200, {"success": False, "message": "用户名或密码错误"})
            return self._json(
                200,
                {"success": True, "token": "mock-token"},
                {"Set-Cookie": "session=mock; Path=/"},
            )

        if self.path == "/sign":
            cookie = self.headers.get("Cookie", "")
            auth = self.headers.get("Authorization", "")
            if "session=mock" not in cookie and auth != "Bearer mock-token":
                return self._json(401, {"success": False, "message": "未登录"})
            return self._json(200, {"success": True, "message": "签到成功", "days": 1})

        return self._json(404, {"success": False, "message": "not found"})

    def log_message(self, fmt, *args):
        print("[mock] " + fmt % args, flush=True)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"mock site: http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
