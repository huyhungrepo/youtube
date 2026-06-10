#!/usr/bin/env python3
"""CLI: tự động đăng & tối ưu video YouTube từ Google Drive theo lịch.

Ví dụ:
    python scripts/run.py --dry-run          # xem trước, không đăng
    python scripts/run.py --all              # đăng tất cả video chưa đăng
    python scripts/run.py --video 1AbC...    # chỉ đăng 1 video theo Drive id/tên
"""

from __future__ import annotations

import argparse
import os
import sys

# Cho phép chạy trực tiếp `python scripts/run.py` từ thư mục gốc dự án.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.uploader import run  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Tự động đăng video YouTube từ Google Drive.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="Đăng tất cả video chưa đăng.")
    group.add_argument("--video", metavar="DRIVE_ID", help="Chỉ đăng 1 video (theo drive id/tên).")
    parser.add_argument("--dry-run", action="store_true", help="Xem trước, không gọi API ghi.")
    parser.add_argument("--settings", default="config/settings.yaml", help="Đường dẫn settings.yaml.")
    parser.add_argument("--videos", default="config/videos.yaml", help="Đường dẫn videos.yaml.")
    args = parser.parse_args()

    if not (args.all or args.video or args.dry_run):
        parser.error("Hãy chọn một trong: --all, --video <id>, hoặc --dry-run.")

    run(
        dry_run=args.dry_run,
        only_id=args.video,
        settings_path=args.settings,
        videos_path=args.videos,
    )


if __name__ == "__main__":
    main()
