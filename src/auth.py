"""Xác thực Google OAuth2 dùng chung cho Drive và YouTube Data API."""

from __future__ import annotations

import os

import httplib2
import google_auth_httplib2
from googleapiclient.discovery import build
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

    Thứ tự ưu tiên:
      1. Biến môi trường (YOUTUBE_CLIENT_ID/SECRET + YOUTUBE_REFRESH_TOKEN)
         — dùng cho CI/headless, không cần trình duyệt.
      2. token.json đã lưu (tự refresh khi hết hạn).
      3. OAuth flow mở trình duyệt (lần đầu, trên máy cá nhân).
    """
    creds: Credentials | None = None

    env_creds = _credentials_from_env()
    if env_creds is not None:
        env_creds.refresh(Request())
        return env_creds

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


def build_service(api_name: str, version: str, credentials: Credentials):
    """Dựng Google API service, tôn trọng CA hệ thống nếu chạy sau egress proxy.

    httplib2 không tự đọc SSL_CERT_FILE/REQUESTS_CA_BUNDLE, nên ta truyền ca_certs
    thủ công. Vô hại ở môi trường thường; cần thiết khi chạy sau proxy có CA riêng
    (ví dụ môi trường Claude Code Routines / CI doanh nghiệp).
    """
    ca_certs = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    base_http = httplib2.Http(ca_certs=ca_certs) if ca_certs else httplib2.Http()
    authed_http = google_auth_httplib2.AuthorizedHttp(credentials, http=base_http)
    return build(api_name, version, http=authed_http, cache_discovery=False)


def _credentials_from_env() -> Credentials | None:
    """Dựng credentials từ biến môi trường (cho CI/headless).

    Cần cả 3 biến: YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN.
    Trả về None nếu thiếu bất kỳ biến nào (để rơi về luồng file/trình duyệt).
    """
    client_id = os.environ.get("YOUTUBE_CLIENT_ID")
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")
    if not (client_id and client_secret and refresh_token):
        return None

    return Credentials(
        token=None,
        refresh_token=refresh_token,
        client_id=client_id,
        client_secret=client_secret,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES,
    )
