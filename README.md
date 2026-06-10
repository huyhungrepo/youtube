# YouTube Auto Uploader

Công cụ Python tự động **đăng video lên YouTube** từ **Google Drive**, gắn metadata
(tiêu đề, mô tả, tag, category, thumbnail) **nhập thủ công qua file config**, và
**lên lịch đăng** theo thời gian định sẵn.

Cách lên lịch: video được upload ở chế độ `private` kèm `publishAt`. YouTube sẽ tự
công khai đúng giờ — bạn không cần máy chạy nền 24/7, chỉ cần chạy script một lần
để đẩy video + lịch lên.

## 1. Cài đặt

```bash
pip install -r requirements.txt
```

## 2. Tạo OAuth Client (một lần)

1. Vào [Google Cloud Console](https://console.cloud.google.com/) → tạo (hoặc chọn) một project.
2. **APIs & Services → Library**: bật **YouTube Data API v3** và **Google Drive API**.
3. **APIs & Services → OAuth consent screen**: cấu hình (chọn External, thêm email của
   bạn vào Test users nếu app ở chế độ Testing).
4. **APIs & Services → Credentials → Create Credentials → OAuth client ID**:
   chọn loại **Desktop app**, tải file JSON về.
5. Đổi tên file thành `client_secret.json` và đặt vào thư mục `credentials/`.

> ⚠️ `credentials/client_secret.json` và `credentials/token.json` đã được `.gitignore`
> bỏ qua — **không bao giờ commit** các file này.

## 3. Cấu hình

- `config/settings.yaml` — cấu hình chung (folder Drive, privacy mặc định, category...).
- `config/videos.yaml` — danh sách video + metadata + lịch đăng. File đã có chú thích
  gợi ý SEO cho từng trường.

Lấy `drive_file_id`: mở video trên Google Drive, ID nằm trong URL
`https://drive.google.com/file/d/<DRIVE_FILE_ID>/view`.

## 4. Chạy

```bash
# Xem trước những gì sẽ đăng (không gọi API ghi):
python scripts/run.py --dry-run

# Đăng tất cả video chưa đăng:
python scripts/run.py --all

# Chỉ đăng 1 video cụ thể:
python scripts/run.py --video <drive_file_id>
```

Lần chạy thật đầu tiên sẽ mở trình duyệt để bạn cấp quyền; token được lưu vào
`credentials/token.json` cho các lần sau (tự refresh khi hết hạn).

Trạng thái đã đăng được lưu trong `state.json` để tránh đăng trùng.

## 5. Category ID thường dùng

| ID | Danh mục            | ID | Danh mục            |
|----|---------------------|----|---------------------|
| 1  | Film & Animation    | 22 | People & Blogs      |
| 10 | Music               | 23 | Comedy              |
| 17 | Sports              | 24 | Entertainment       |
| 20 | Gaming              | 27 | Education           |
| 26 | Howto & Style       | 28 | Science & Technology|

## 6. Lưu ý quota

YouTube Data API mặc định cấp **10.000 units/ngày**. Mỗi lần upload tốn khoảng
**1.600 units** → đăng được ~6 video/ngày. Cần thêm thì xin tăng quota trong Cloud Console.

## 7. Tự động hóa

Có 2 cách chạy tự động:

- **Routines (Claude Code on the web)** — khuyên dùng nếu bạn dùng app Claude Code.
  Xem hướng dẫn chi tiết trong [ROUTINES.md](ROUTINES.md).
- **GitHub Actions** — xem bên dưới.

### 7a. GitHub Actions

Repo đã có sẵn workflow `.github/workflows/upload.yml` chạy mỗi ngày (và cho phép bấm
chạy thủ công). Vì dùng `publishAt`, workflow chỉ cần đẩy các video chưa đăng lên —
YouTube sẽ tự công khai đúng giờ.

Vì CI không có trình duyệt, ta xác thực bằng **refresh token** qua biến môi trường:

1. Trên máy cá nhân (đã có `credentials/client_secret.json`), chạy:
   ```bash
   python scripts/get_token.py
   ```
   Cấp quyền trong trình duyệt; script in ra 3 giá trị.
2. Vào GitHub repo → **Settings → Secrets and variables → Actions**, tạo 3 secret:
   `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`.
3. Workflow tự dùng các secret này (không cần `client_secret.json` / `token.json` trên CI).

Chạy thủ công: tab **Actions → Đăng video YouTube → Run workflow** (tick *dry_run* để xem trước).

> Lịch chạy mặc định: 01:00 UTC (08:00 giờ VN) mỗi ngày — sửa dòng `cron` trong workflow nếu cần.
> Trạng thái `state.json` được cache giữa các lần chạy để tránh đăng trùng.

Chạy bằng `cron` trên máy/VPS riêng cũng được — chỉ cần đặt 3 biến môi trường trên rồi
gọi `python scripts/run.py --all`.

## 8. Kiểm thử

```bash
pytest tests/
python scripts/run.py --dry-run
```
