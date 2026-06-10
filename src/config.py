"""Đọc và kiểm tra (validate) các file cấu hình YAML."""

from __future__ import annotations

import datetime as _dt
import os
from dataclasses import dataclass, field
from typing import Any

import yaml

# Giới hạn của YouTube Data API
MAX_TITLE_LEN = 100
MAX_DESCRIPTION_LEN = 5000
MAX_TAGS_TOTAL_LEN = 500
VALID_PRIVACY = {"private", "public", "unlisted"}


class ConfigError(ValueError):
    """Lỗi cấu hình với thông điệp dễ hiểu cho người dùng."""


@dataclass
class Settings:
    drive_folder_id: str = ""
    default_privacy: str = "private"
    default_category_id: str = "22"  # People & Blogs
    default_language: str = "vi"
    download_dir: str = "downloads"
    state_file: str = "state.json"


@dataclass
class VideoConfig:
    drive_file_id: str = ""
    drive_file_name: str = ""
    title: str = ""
    description: str = ""
    tags: list[str] = field(default_factory=list)
    category_id: str = "22"
    privacy: str = "private"
    publish_at: str | None = None
    thumbnail: str | None = None
    playlist_id: str | None = None

    @property
    def ref(self) -> str:
        """Định danh duy nhất của video để theo dõi trạng thái."""
        return self.drive_file_id or self.drive_file_name


def _load_yaml(path: str) -> dict[str, Any]:
    if not os.path.exists(path):
        raise ConfigError(f"Không tìm thấy file cấu hình: {path}")
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ConfigError(f"File {path} phải là một YAML dạng object (mapping).")
    return data


def load_settings(path: str = "config/settings.yaml") -> Settings:
    data = _load_yaml(path)
    s = Settings(**{k: v for k, v in data.items() if k in Settings().__dict__})
    if s.default_privacy not in VALID_PRIVACY:
        raise ConfigError(
            f"default_privacy='{s.default_privacy}' không hợp lệ. "
            f"Phải là một trong {sorted(VALID_PRIVACY)}."
        )
    return s


def _validate_video(idx: int, raw: dict[str, Any], settings: Settings) -> VideoConfig:
    where = f"videos[{idx}]"
    if not isinstance(raw, dict):
        raise ConfigError(f"{where} phải là một object (mapping).")

    v = VideoConfig(
        drive_file_id=str(raw.get("drive_file_id", "") or ""),
        drive_file_name=str(raw.get("drive_file_name", "") or ""),
        title=str(raw.get("title", "") or ""),
        description=str(raw.get("description", "") or ""),
        tags=list(raw.get("tags", []) or []),
        category_id=str(raw.get("category_id", settings.default_category_id)),
        privacy=str(raw.get("privacy", settings.default_privacy)),
        publish_at=raw.get("publish_at"),
        thumbnail=raw.get("thumbnail"),
        playlist_id=raw.get("playlist_id") or None,
    )

    if not v.drive_file_id and not v.drive_file_name:
        raise ConfigError(f"{where}: cần có 'drive_file_id' hoặc 'drive_file_name'.")
    if not v.title:
        raise ConfigError(f"{where}: thiếu 'title'.")
    if len(v.title) > MAX_TITLE_LEN:
        raise ConfigError(
            f"{where}: title dài {len(v.title)} ký tự, vượt giới hạn {MAX_TITLE_LEN}."
        )
    if len(v.description) > MAX_DESCRIPTION_LEN:
        raise ConfigError(
            f"{where}: description dài {len(v.description)} ký tự, "
            f"vượt giới hạn {MAX_DESCRIPTION_LEN}."
        )
    if not all(isinstance(t, str) for t in v.tags):
        raise ConfigError(f"{where}: tags phải là danh sách chuỗi.")
    tags_total = sum(len(t) for t in v.tags)
    if tags_total > MAX_TAGS_TOTAL_LEN:
        raise ConfigError(
            f"{where}: tổng độ dài tags là {tags_total} ký tự, "
            f"vượt giới hạn {MAX_TAGS_TOTAL_LEN}."
        )
    if v.privacy not in VALID_PRIVACY:
        raise ConfigError(
            f"{where}: privacy='{v.privacy}' không hợp lệ, "
            f"phải là một trong {sorted(VALID_PRIVACY)}."
        )

    if v.publish_at is not None:
        v.publish_at = _normalize_publish_at(where, v.publish_at)
        if v.privacy != "private":
            raise ConfigError(
                f"{where}: để lên lịch (publish_at) thì privacy phải là 'private'. "
                "YouTube sẽ tự công khai video đúng giờ."
            )

    return v


def _normalize_publish_at(where: str, value: Any) -> str:
    """Chuẩn hóa publish_at về chuỗi ISO 8601 (RFC 3339) mà YouTube chấp nhận."""
    if isinstance(value, _dt.datetime):
        dt = value
    elif isinstance(value, str):
        try:
            dt = _dt.datetime.fromisoformat(value)
        except ValueError as exc:
            raise ConfigError(
                f"{where}: publish_at='{value}' không phải ISO 8601 hợp lệ "
                "(ví dụ: 2026-06-15T09:00:00+07:00)."
            ) from exc
    else:
        raise ConfigError(f"{where}: publish_at phải là chuỗi ISO 8601.")

    if dt.tzinfo is None:
        # Không có timezone -> coi là UTC để tránh nhập nhằng.
        dt = dt.replace(tzinfo=_dt.timezone.utc)
    return dt.isoformat()


def load_videos(
    path: str = "config/videos.yaml",
    settings: Settings | None = None,
) -> list[VideoConfig]:
    settings = settings or Settings()
    data = _load_yaml(path)
    raw_videos = data.get("videos")
    if not isinstance(raw_videos, list) or not raw_videos:
        raise ConfigError(f"{path}: cần có khóa 'videos' là một danh sách không rỗng.")
    return [_validate_video(i, raw, settings) for i, raw in enumerate(raw_videos)]
