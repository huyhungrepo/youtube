# Chạy tự động bằng Routines (Claude Code on the web)

[Routines](https://code.claude.com/docs/en/routines) cho phép một phiên Claude Code
chạy tự động trên hạ tầng cloud theo lịch. Mỗi lần chạy, Claude clone lại repo này,
thiết lập môi trường, rồi thực thi prompt bạn định nghĩa.

> ⚠️ Mỗi lần chạy là môi trường **mới tinh, clone lại từ branch mặc định** → `state.json`
> không tồn tại giữa các lần. Công cụ này đã xử lý bằng cách **chống trùng dựa trên kênh
> YouTube** (bỏ qua video nếu kênh đã có video cùng tiêu đề), nên chạy lặp lại vẫn an toàn.

## Yêu cầu trước

1. Đã có OAuth client (Desktop app) — xem [README mục 2](README.md).
2. Đã lấy refresh token bằng `python scripts/get_token.py` (chạy 1 lần ở máy cá nhân).
   Bạn sẽ có 3 giá trị: `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`.
3. Đã điền `config/videos.yaml` với các video cần đăng (kèm `publish_at` để lên lịch),
   và **đã commit + push lên branch mặc định** của repo (vì routine clone từ đó).

## Tạo routine

Tại [claude.ai/code/routines](https://claude.ai/code/routines) → **New routine**, hoặc gõ
`/schedule` trong một phiên CLI.

### 1. Prompt (tự chứa, rõ ràng)

```
Đăng các video YouTube đang chờ.

Chạy: python scripts/run.py --all

Script đọc config/videos.yaml, tải video từ Google Drive và đăng lên YouTube với
metadata + lịch (publish_at) đã định nghĩa. Nó tự bỏ qua video mà kênh đã có cùng
tiêu đề, nên an toàn khi chạy lặp lại.

Sau khi chạy, tóm tắt video nào đã đăng / bị bỏ qua / lỗi (kèm link nếu có).
KHÔNG sửa file config. KHÔNG tạo pull request.
```

### 2. Repository

Chọn repo này (`huyhungrepo/youtube`). Không cần bật "Allow unrestricted branch pushes"
(routine không cần ghi gì vào repo).

### 3. Environment

Mở environment (mặc định là **Default**) → settings:

- **Environment variables** — thêm 3 secret:
  - `YOUTUBE_CLIENT_ID`
  - `YOUTUBE_CLIENT_SECRET`
  - `YOUTUBE_REFRESH_TOKEN`
  Công cụ tự dùng các biến này để xác thực headless (không cần trình duyệt).

- **Setup script** — đặt:
  ```bash
  pip install -r requirements.txt
  ```
  (hoặc `bash scripts/setup.sh`). Kết quả được cache nên không chạy lại mỗi lần.

- **Network access** — đổi sang **Custom**, tick *"Also include default list of common
  package managers"* (để pip chạy được), và thêm các domain Google API vào **Allowed domains**:
  ```
  oauth2.googleapis.com
  www.googleapis.com
  youtube.googleapis.com
  googleapis.com
  ```
  (Truy cập Google Drive + YouTube đều qua các host này. Nếu chọn **Full** thì không cần
  liệt kê, nhưng **Custom** an toàn hơn.)

### 4. Trigger (lịch)

Chọn **Schedule** → preset (Daily/Weekly...). Vì dùng `publish_at`, chạy **mỗi ngày 1 lần
là đủ** — YouTube tự công khai video đúng giờ. Tối thiểu là 1 giờ/lần; cần cron tùy chỉnh
thì dùng `/schedule update` trong CLI.

### 5. Tạo & chạy thử

Bấm **Create**, rồi **Run now** để chạy thử ngay. Mở session để xem Claude đã đăng gì.

> Lưu ý: trạng thái xanh chỉ nghĩa là phiên chạy xong không lỗi hạ tầng — hãy mở
> transcript để xác nhận video thực sự đã được đăng.

## Quy trình dùng hằng ngày

1. Thêm video mới vào Google Drive.
2. Thêm mục tương ứng vào `config/videos.yaml` (tiêu đề, mô tả, tag, `publish_at`...).
3. Commit + push lên branch mặc định.
4. Routine sẽ tự đăng ở lần chạy theo lịch kế tiếp (hoặc bấm **Run now**).
