#!/usr/bin/env python3
"""Lấy refresh token theo luồng copy/paste mã (dùng cho môi trường headless).

Dùng khi không có trình duyệt trên cùng máy (ví dụ chạy trong container/web).

Bước 1 — in URL cấp quyền:
    python scripts/get_token_manual.py url

Mở URL trong trình duyệt, đăng nhập & cấp quyền. Google chuyển hướng tới
redirect URI dạng:  http://localhost:8080/?code=XXXXX&scope=...
Trang có thể KHÔNG tải được (không sao) — chỉ cần copy giá trị 'code' trên thanh địa chỉ
(hoặc copy toàn bộ URL chuyển hướng).

Bước 2 — đổi mã lấy token (lưu credentials/token.json + in 3 secret):
    python scripts/get_token_manual.py exchange "PASTE_CODE_HOẶC_URL"

LƯU Ý: client loại "web" cần đăng ký redirect URI này trong Google Cloud Console
(APIs & Services > Credentials > OAuth client > Authorized redirect URIs):
    http://localhost:8080/
"""

from __future__ import annotations

import json
import os
import sys
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google_auth_oauthlib.flow import Flow  # noqa: E402

from src.auth import CLIENT_SECRET_FILE, SCOPES, TOKEN_FILE  # noqa: E402

REDIRECT_URI = "http://localhost:8080/"
STATE_FILE = os.path.join(os.path.dirname(TOKEN_FILE), ".oauth_state.json")


def _make_flow() -> Flow:
    if not os.path.exists(CLIENT_SECRET_FILE):
        raise SystemExit(f"Không tìm thấy {CLIENT_SECRET_FILE}.")
    return Flow.from_client_secrets_file(
        CLIENT_SECRET_FILE, scopes=SCOPES, redirect_uri=REDIRECT_URI
    )


def cmd_url() -> None:
    flow = _make_flow()
    auth_url, _ = flow.authorization_url(
        access_type="offline", prompt="consent", include_granted_scopes="true"
    )
    # Lưu code_verifier (PKCE) để bước exchange ở tiến trình khác dùng lại.
    with open(STATE_FILE, "w", encoding="utf-8") as fh:
        json.dump({"code_verifier": flow.code_verifier}, fh)
    print("\nMở URL sau trong trình duyệt và cấp quyền:\n")
    print(auth_url)
    print(
        "\nSau khi cấp quyền, copy 'code' trên thanh địa chỉ rồi chạy:\n"
        '    python scripts/get_token_manual.py exchange "<code hoặc URL>"\n'
    )


def _extract_code(arg: str) -> str:
    arg = arg.strip()
    if arg.startswith("http"):
        qs = parse_qs(urlparse(arg).query)
        if "code" not in qs:
            raise SystemExit("URL không chứa tham số 'code'.")
        return qs["code"][0]
    return arg


def cmd_exchange(raw: str) -> None:
    code = _extract_code(raw)
    flow = _make_flow()
    # Khôi phục code_verifier (PKCE) từ bước 'url'.
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as fh:
            flow.code_verifier = json.load(fh).get("code_verifier")
    flow.fetch_token(code=code)
    creds = flow.credentials

    if not creds.refresh_token:
        raise SystemExit(
            "Không nhận được refresh_token. Hãy thu hồi quyền cũ tại "
            "https://myaccount.google.com/permissions rồi chạy lại từ bước 'url'."
        )

    with open(TOKEN_FILE, "w", encoding="utf-8") as fh:
        fh.write(creds.to_json())
    print(f"Đã lưu {TOKEN_FILE}.\n")

    print("=== 3 giá trị để đặt làm secret (Routines / GitHub Actions) ===\n")
    print(f"YOUTUBE_CLIENT_ID     = {creds.client_id}")
    print(f"YOUTUBE_CLIENT_SECRET = {creds.client_secret}")
    print(f"YOUTUBE_REFRESH_TOKEN = {creds.refresh_token}")
    print("\n⚠️  Giữ bí mật — không commit, không chia sẻ.")


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in {"url", "exchange"}:
        print(__doc__)
        raise SystemExit(1)
    if sys.argv[1] == "url":
        cmd_url()
    else:
        if len(sys.argv) < 3:
            raise SystemExit('Thiếu mã. Dùng: exchange "<code hoặc URL>"')
        cmd_exchange(sys.argv[2])


if __name__ == "__main__":
    main()
