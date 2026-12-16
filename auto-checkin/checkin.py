#!/usr/bin/env python3
"""通用网页自动签到：账号 + 密码登录，然后调用签到接口。

适配绝大多数「POST 表单/JSON 登录 -> 用会话 Cookie 或 Token -> POST 签到」的站点。
所有参数通过环境变量传入，方便在 GitHub Actions 中用 Secrets / Variables 注入。

必填：
  CHECKIN_BASE_URL   站点根地址，如 https://example.com
  CHECKIN_USERNAME   账号
  CHECKIN_PASSWORD   密码

常用可选项：
  CHECKIN_LOGIN_PATH / CHECKIN_ACTION_PATH       默认 /login、/sign
  CHECKIN_USERNAME_FIELD / CHECKIN_PASSWORD_FIELD 登录字段名，默认 username、password
  CHECKIN_LOGIN_FORMAT  json|form，默认 json
  CHECKIN_ACTION_METHOD GET|POST，默认 POST
  CHECKIN_ACTION_FORMAT json|form，默认 json
  CHECKIN_TOKEN_PATH    登录响应里的 token 路径，如 data.token（不填则依赖 Cookie）
  CHECKIN_AUTH_HEADER / CHECKIN_AUTH_PREFIX       默认 Authorization、Bearer
  CHECKIN_SUCCESS_KEY   签到结果校验路径，如 data.signed
  CHECKIN_SUCCESS_VALUE 期望值，如 true
  CHECKIN_EXTRA_JSON    签到请求附加参数，JSON 对象字符串
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

CST = timezone(timedelta(hours=8))
RETRY_STATUS = {429, 500, 502, 503, 504}


def log(message: str) -> None:
    print(f"[{datetime.now(CST):%Y-%m-%d %H:%M:%S}] {message}", flush=True)


def env(name: str, default: str | None = None, required: bool = False) -> str | None:
    value = os.environ.get(name) or default
    if required and not value:
        sys.exit(f"[config] 缺少环境变量 {name}")
    return value


def pick(data, path: str):
    """按 a.b.c 从嵌套字典取值。"""
    for key in path.split("."):
        if not isinstance(data, dict) or key not in data:
            return None
        data = data[key]
    return data


def parse_json(resp: requests.Response):
    try:
        return resp.json()
    except ValueError:
        return None


class CheckinClient:
    def __init__(self) -> None:
        self.base = (env("CHECKIN_BASE_URL", required=True) or "").rstrip("/")
        self.username = env("CHECKIN_USERNAME", required=True)
        self.password = env("CHECKIN_PASSWORD", required=True)
        self.login_path = env("CHECKIN_LOGIN_PATH", "/login")
        self.action_path = env("CHECKIN_ACTION_PATH", "/sign")
        self.username_field = env("CHECKIN_USERNAME_FIELD", "username")
        self.password_field = env("CHECKIN_PASSWORD_FIELD", "password")
        self.login_format = (env("CHECKIN_LOGIN_FORMAT", "json") or "json").lower()
        self.action_method = (env("CHECKIN_ACTION_METHOD", "POST") or "POST").upper()
        self.action_format = (env("CHECKIN_ACTION_FORMAT", "json") or "json").lower()
        self.token_path = env("CHECKIN_TOKEN_PATH")
        self.auth_header = env("CHECKIN_AUTH_HEADER", "Authorization")
        self.auth_prefix = env("CHECKIN_AUTH_PREFIX", "Bearer ")
        self.success_key = env("CHECKIN_SUCCESS_KEY")
        self.success_value = env("CHECKIN_SUCCESS_VALUE")
        self.timeout = float(env("CHECKIN_TIMEOUT", "15") or "15")
        self.attempts = int(env("CHECKIN_ATTEMPTS", "3") or "3")

        try:
            self.extra = json.loads(env("CHECKIN_EXTRA_JSON", "{}") or "{}")
        except json.JSONDecodeError:
            sys.exit("[config] CHECKIN_EXTRA_JSON 不是合法的 JSON 对象")
        if not isinstance(self.extra, dict):
            sys.exit("[config] CHECKIN_EXTRA_JSON 必须是 JSON 对象")

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": env(
                    "CHECKIN_USER_AGENT",
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                ),
                "Accept": "application/json, text/plain, */*",
            }
        )

    def request(self, method: str, url: str, **kwargs) -> requests.Response:
        last_error: Exception | None = None
        for attempt in range(1, self.attempts + 1):
            try:
                resp = self.session.request(method, url, timeout=self.timeout, **kwargs)
                if resp.status_code in RETRY_STATUS and attempt < self.attempts:
                    log(f"{method} {url} 返回 {resp.status_code}，{attempt} 秒后重试")
                    time.sleep(attempt)
                    continue
                return resp
            except (requests.ConnectionError, requests.Timeout) as exc:
                last_error = exc
                if attempt >= self.attempts:
                    break
                log(f"{method} {url} 网络异常：{exc.__class__.__name__}，{attempt} 秒后重试")
                time.sleep(attempt)
        assert last_error is not None
        raise last_error

    def login(self) -> None:
        url = self.base + self.login_path
        payload = {self.username_field: self.username, self.password_field: self.password}
        if self.login_format == "form":
            resp = self.request("POST", url, data=payload)
        else:
            resp = self.request("POST", url, json=payload)

        if resp.status_code >= 400:
            raise RuntimeError(f"登录失败：HTTP {resp.status_code} {resp.text[:200]}")

        data = parse_json(resp)
        if isinstance(data, dict) and data.get("success") is False:
            raise RuntimeError(f"登录失败：{json.dumps(data, ensure_ascii=False)[:300]}")

        if self.token_path:
            token = pick(data, self.token_path)
            if not token:
                raise RuntimeError(f"登录响应里找不到 {self.token_path}，请检查 CHECKIN_TOKEN_PATH")
            self.session.headers[self.auth_header] = f"{self.auth_prefix}{token}"

        log("登录成功")

    def checkin(self) -> str:
        url = self.base + self.action_path
        kwargs = {}
        if self.action_method == "POST":
            kwargs = {"data": self.extra} if self.action_format == "form" else {"json": self.extra}

        resp = self.request(self.action_method, url, **kwargs)
        body = resp.text.strip()

        if resp.status_code >= 400:
            raise RuntimeError(f"签到失败：HTTP {resp.status_code} {body[:200]}")

        data = parse_json(resp)
        if isinstance(data, dict) and data.get("success") is False:
            raise RuntimeError(f"签到失败：{body[:300]}")

        if self.success_key:
            actual = pick(data, self.success_key)
            if actual is None:
                raise RuntimeError(f"签到响应缺少字段 {self.success_key}：{body[:300]}")
            if self.success_value is not None and str(actual).lower() != str(self.success_value).lower():
                raise RuntimeError(
                    f"签到结果不符：{self.success_key}={actual!r}，期望 {self.success_value!r}"
                )

        return body[:300] or "(空响应)"


def main() -> int:
    try:
        client = CheckinClient()
        client.login()
        result = client.checkin()
        log(f"签到成功：{result}")
        return 0
    except Exception as exc:  # noqa: BLE001 - Actions 需要非零退出码来标红
        log(f"签到失败：{exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
