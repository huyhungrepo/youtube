#!/usr/bin/env python3
"""Lấy refresh token để dùng cho CI/headless (GitHub Actions).

Chạy MỘT LẦN trên máy cá nhân (có trình duyệt):

    python scripts/get_token.py

Script sẽ mở trình duyệt để bạn cấp quyền, rồi in ra 3 giá trị cần đặt làm
secret trong GitHub Actions: client_id, client_secret, refresh_token.
KHÔNG in/lưu các giá trị này vào nơi công khai.
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google_auth_oauthlib.flow import InstalledAppFlow  # noqa: E402

from src.auth import CLIENT_SECRET_FILE, SCOPES  # noqa: E402


def main() -> None:
    if not os.path.exists(CLIENT_SECRET_FILE):
        raise SystemExit(
            f"Không tìm thấy {CLIENT_SECRET_FILE}. Hãy đặt client_secret.json "
            "vào thư mục credentials/ trước (xem README mục 2)."
        )

    flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES)
    creds = flow.run_local_server(port=0)

    if not creds.refresh_token:
        raise SystemExit(
            "Không nhận được refresh_token. Hãy thu hồi quyền cũ tại "
            "https://myaccount.google.com/permissions rồi chạy lại."
        )

    with open(CLIENT_SECRET_FILE, encoding="utf-8") as fh:
        secret = json.load(fh)
    info = secret.get("installed", secret.get("web", {}))

    print("\n=== Đặt các giá trị sau làm GitHub Actions secrets ===\n")
    print(f"YOUTUBE_CLIENT_ID     = {info.get('client_id')}")
    print(f"YOUTUBE_CLIENT_SECRET = {info.get('client_secret')}")
    print(f"YOUTUBE_REFRESH_TOKEN = {creds.refresh_token}")
    print("\n⚠️  Giữ bí mật các giá trị này — không commit, không chia sẻ.")


if __name__ == "__main__":
    main()
