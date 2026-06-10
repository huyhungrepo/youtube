"""Xác thực Google OAuth2 dùng chung cho Drive và YouTube Data API."""

from __future__ import annotations

import os

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# Scopes cần thiết:
#  - youtube.upload : đăng video
#  - youtube        : set thumbnail, thêm vào playlist
#  - drive.readonly : đọc & tải video nguồn từ Google Drive
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/drive.readonly",
]

CREDENTIALS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "credentials")
CLIENT_SECRET_FILE = os.path.join(CREDENTIALS_DIR, "client_secret.json")
TOKEN_FILE = os.path.join(CREDENTIALS_DIR, "token.json")


def get_credentials(
    client_secret_file: str = CLIENT_SECRET_FILE,
    token_file: str = TOKEN_FILE,
) -> Credentials:
    """Lấy credentials hợp lệ, làm mới hoặc chạy OAuth flow nếu cần.

    Lần chạy đầu tiên sẽ mở trình duyệt để người dùng cấp quyền, sau đó lưu
    token vào ``token.json`` để các lần sau dùng lại (tự refresh khi hết hạn).
    """
    creds: Credentials | None = None

    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(client_secret_file):
                raise FileNotFoundError(
                    f"Không tìm thấy {client_secret_file}. Hãy tải OAuth client "
                    "secret (Desktop app) từ Google Cloud Console và đặt vào "
                    "thư mục credentials/. Xem README để biết chi tiết."
                )
            flow = InstalledAppFlow.from_client_secrets_file(client_secret_file, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(token_file, "w", encoding="utf-8") as fh:
            fh.write(creds.to_json())

    return creds
