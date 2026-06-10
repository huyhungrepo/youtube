#!/usr/bin/env bash
# Setup script cho Claude Code cloud environment (dùng cho Routines/web sessions).
# Trỏ trường "Setup script" của environment tới file này. Kết quả được cache lại.
set -euo pipefail

pip install -r requirements.txt
echo "Setup hoàn tất: dependencies đã cài."
