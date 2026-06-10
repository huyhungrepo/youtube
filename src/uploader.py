"""Điều phối: lọc video chưa đăng → tải từ Drive → upload → ghi trạng thái."""

from __future__ import annotations

import json
import os
from typing import Iterable

from .config import Settings, VideoConfig, load_settings, load_videos


def _load_state(path: str) -> dict:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def _save_state(path: str, state: dict) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)


def _select(videos: list[VideoConfig], only_id: str | None) -> list[VideoConfig]:
    if only_id:
        chosen = [v for v in videos if v.drive_file_id == only_id or v.drive_file_name == only_id]
        if not chosen:
            raise SystemExit(f"Không tìm thấy video '{only_id}' trong config.")
        return chosen
    return videos


def run(
    *,
    dry_run: bool = False,
    only_id: str | None = None,
    settings_path: str = "config/settings.yaml",
    videos_path: str = "config/videos.yaml",
) -> None:
    settings: Settings = load_settings(settings_path)
    videos = load_videos(videos_path, settings)
    state = _load_state(settings.state_file)

    targets = _select(videos, only_id)
    print(f"Tìm thấy {len(targets)} video trong config.\n")

    if dry_run:
        _print_dry_run(targets, state)
        return

    # Import nặng (Google libs) chỉ khi thật sự cần đăng.
    from .auth import get_credentials
    from .drive import DriveClient
    from .youtube import YouTubeClient

    creds = get_credentials()
    drive = DriveClient(creds)
    yt = YouTubeClient(creds, default_language=settings.default_language)

    # Chống trùng dựa trên kênh (an toàn cho môi trường ephemeral như Routines):
    # nếu kênh đã có video cùng tiêu đề thì bỏ qua.
    try:
        existing_titles = yt.get_uploaded_titles()
    except Exception as exc:  # noqa: BLE001
        print(f"⚠  Không lấy được danh sách video đã đăng trên kênh: {exc}")
        existing_titles = set()

    for video in targets:
        ref = video.ref
        if state.get(ref, {}).get("video_id"):
            print(f"⏭  Bỏ qua '{video.title}' (đã đăng: {state[ref]['video_id']}).")
            continue
        if video.title in existing_titles:
            print(f"⏭  Bỏ qua '{video.title}' (kênh đã có video cùng tiêu đề).")
            continue

        print(f"▶  Đang xử lý: {video.title}")
        try:
            file_id = drive.resolve_file_id(
                file_id=video.drive_file_id,
                file_name=video.drive_file_name,
                folder_id=settings.drive_folder_id,
            )
            local_path = drive.download(file_id, settings.download_dir)
            video_id = yt.upload_video(local_path, video)
            print(f"   ✅ Đã đăng: https://youtu.be/{video_id}")

            if video.thumbnail and os.path.exists(video.thumbnail):
                yt.set_thumbnail(video_id, video.thumbnail)
                print("   ✅ Đã set thumbnail.")
            if video.playlist_id:
                yt.add_to_playlist(video_id, video.playlist_id)
                print("   ✅ Đã thêm vào playlist.")

            state[ref] = {"video_id": video_id, "title": video.title}
            _save_state(settings.state_file, state)

            # Dọn file tạm
            try:
                os.remove(local_path)
            except OSError:
                pass
        except Exception as exc:  # noqa: BLE001 - báo lỗi rõ rồi tiếp tục video sau
            print(f"   ❌ Lỗi khi xử lý '{video.title}': {exc}")

    print("\nHoàn tất.")


def _print_dry_run(videos: Iterable[VideoConfig], state: dict) -> None:
    print("=== DRY RUN (không gọi API ghi) ===")
    for v in videos:
        done = state.get(v.ref, {}).get("video_id")
        flag = f"[đã đăng: {done}]" if done else "[sẽ đăng]"
        sched = f" | lịch: {v.publish_at}" if v.publish_at else ""
        print(f" {flag} {v.title}  (privacy={v.privacy}{sched})")
        print(f"        nguồn: {v.drive_file_id or v.drive_file_name} | tags={v.tags}")
