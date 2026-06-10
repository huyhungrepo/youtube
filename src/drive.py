"""Tìm và tải video nguồn từ Google Drive."""

from __future__ import annotations

import io
import os

from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload


class DriveClient:
    def __init__(self, credentials):
        self.service = build("drive", "v3", credentials=credentials)

    def resolve_file_id(
        self,
        file_id: str = "",
        file_name: str = "",
        folder_id: str = "",
    ) -> str:
        """Trả về file_id của video. Ưu tiên file_id; nếu không có thì tìm theo tên."""
        if file_id:
            return file_id
        if not file_name:
            raise ValueError("Cần file_id hoặc file_name để xác định video trên Drive.")

        query = f"name = '{file_name}' and trashed = false"
        if folder_id:
            query += f" and '{folder_id}' in parents"
        resp = (
            self.service.files()
            .list(q=query, spaces="drive", fields="files(id, name)", pageSize=10)
            .execute()
        )
        files = resp.get("files", [])
        if not files:
            raise FileNotFoundError(
                f"Không tìm thấy file '{file_name}' trên Drive"
                + (f" trong folder {folder_id}." if folder_id else ".")
            )
        if len(files) > 1:
            raise ValueError(
                f"Có {len(files)} file trùng tên '{file_name}' trên Drive. "
                "Hãy dùng 'drive_file_id' cho chính xác."
            )
        return files[0]["id"]

    def get_name(self, file_id: str) -> str:
        meta = self.service.files().get(fileId=file_id, fields="name").execute()
        return meta.get("name", file_id)

    def download(self, file_id: str, dest_dir: str) -> str:
        """Tải file về dest_dir, trả về đường dẫn file đã tải."""
        os.makedirs(dest_dir, exist_ok=True)
        name = self.get_name(file_id)
        dest_path = os.path.join(dest_dir, name)

        request = self.service.files().get_media(fileId=file_id)
        with io.FileIO(dest_path, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request, chunksize=1024 * 1024 * 10)
            done = False
            while not done:
                status, done = downloader.next_chunk()
                if status:
                    pct = int(status.progress() * 100)
                    print(f"   Đang tải '{name}': {pct}%", end="\r")
        print(f"   Đã tải '{name}' xong.            ")
        return dest_path
