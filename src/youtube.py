"""Đăng video lên YouTube, gắn metadata, lên lịch, set thumbnail, playlist."""

from __future__ import annotations

import time

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from .config import VideoConfig

# Các mã lỗi HTTP có thể thử lại
RETRIABLE_STATUS_CODES = {500, 502, 503, 504}
MAX_RETRIES = 5


class YouTubeClient:
    def __init__(self, credentials, default_language: str = "vi"):
        self.service = build("youtube", "v3", credentials=credentials)
        self.default_language = default_language

    def upload_video(self, file_path: str, video: VideoConfig) -> str:
        """Upload resumable + retry. Trả về video_id."""
        status: dict = {"privacyStatus": video.privacy}
        if video.publish_at:
            # publishAt chỉ có tác dụng khi privacyStatus = private
            status["privacyStatus"] = "private"
            status["publishAt"] = video.publish_at

        body = {
            "snippet": {
                "title": video.title,
                "description": video.description,
                "tags": video.tags,
                "categoryId": video.category_id,
                "defaultLanguage": self.default_language,
            },
            "status": status,
        }

        media = MediaFileUpload(file_path, chunksize=-1, resumable=True)
        request = self.service.videos().insert(
            part="snippet,status", body=body, media_body=media
        )

        response = None
        retry = 0
        while response is None:
            try:
                _, response = request.next_chunk()
            except HttpError as exc:
                if exc.resp.status in RETRIABLE_STATUS_CODES and retry < MAX_RETRIES:
                    retry += 1
                    sleep_s = 2**retry
                    print(f"   Lỗi {exc.resp.status}, thử lại sau {sleep_s}s...")
                    time.sleep(sleep_s)
                    continue
                raise

        return response["id"]

    def get_uploaded_titles(self) -> set[str]:
        """Tập tiêu đề các video đã có trên kênh (gồm cả private & đã lên lịch).

        Dùng để chống đăng trùng mà không phụ thuộc state local — quan trọng khi
        chạy trong môi trường ephemeral (Routines / CI clone lại repo mỗi lần).
        """
        channels = self.service.channels().list(part="contentDetails", mine=True).execute()
        items = channels.get("items", [])
        if not items:
            return set()
        uploads_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

        titles: set[str] = set()
        page_token = None
        while True:
            resp = (
                self.service.playlistItems()
                .list(
                    part="snippet",
                    playlistId=uploads_id,
                    maxResults=50,
                    pageToken=page_token,
                )
                .execute()
            )
            for it in resp.get("items", []):
                titles.add(it["snippet"]["title"])
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
        return titles

    def set_thumbnail(self, video_id: str, thumbnail_path: str) -> None:
        self.service.thumbnails().set(
            videoId=video_id, media_body=MediaFileUpload(thumbnail_path)
        ).execute()

    def add_to_playlist(self, video_id: str, playlist_id: str) -> None:
        self.service.playlistItems().insert(
            part="snippet",
            body={
                "snippet": {
                    "playlistId": playlist_id,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id},
                }
            },
        ).execute()
