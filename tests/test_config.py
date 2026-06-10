"""Test cho module config: validate dữ liệu mẫu đúng/sai."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import (  # noqa: E402
    ConfigError,
    Settings,
    _normalize_publish_at,
    _validate_video,
)

SETTINGS = Settings()


def _base_video(**overrides):
    raw = {
        "drive_file_id": "abc123",
        "title": "Một tiêu đề hợp lệ",
        "description": "Mô tả ngắn.",
        "tags": ["a", "b"],
    }
    raw.update(overrides)
    return raw


def test_valid_video():
    v = _validate_video(0, _base_video(), SETTINGS)
    assert v.title == "Một tiêu đề hợp lệ"
    assert v.tags == ["a", "b"]
    assert v.privacy == "private"


def test_missing_source_raises():
    raw = _base_video()
    del raw["drive_file_id"]
    with pytest.raises(ConfigError, match="drive_file_id"):
        _validate_video(0, raw, SETTINGS)


def test_missing_title_raises():
    with pytest.raises(ConfigError, match="title"):
        _validate_video(0, _base_video(title=""), SETTINGS)


def test_title_too_long():
    with pytest.raises(ConfigError, match="vượt giới hạn 100"):
        _validate_video(0, _base_video(title="x" * 101), SETTINGS)


def test_tags_too_long():
    with pytest.raises(ConfigError, match="vượt giới hạn 500"):
        _validate_video(0, _base_video(tags=["x" * 100] * 6), SETTINGS)


def test_invalid_privacy():
    with pytest.raises(ConfigError, match="privacy"):
        _validate_video(0, _base_video(privacy="secret"), SETTINGS)


def test_publish_at_requires_private():
    raw = _base_video(privacy="public", publish_at="2026-06-15T09:00:00+07:00")
    with pytest.raises(ConfigError, match="privacy phải là 'private'"):
        _validate_video(0, raw, SETTINGS)


def test_publish_at_invalid_format():
    with pytest.raises(ConfigError, match="ISO 8601"):
        _validate_video(0, _base_video(publish_at="15/06/2026"), SETTINGS)


def test_normalize_publish_at_adds_utc_when_naive():
    out = _normalize_publish_at("v", "2026-06-15T09:00:00")
    assert out.endswith("+00:00")


def test_normalize_publish_at_keeps_offset():
    out = _normalize_publish_at("v", "2026-06-15T09:00:00+07:00")
    assert out.endswith("+07:00")
