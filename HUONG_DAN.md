# Bot tiền ảo BTC + ETH: cách cài (miễn phí, khoảng 15 phút, làm trên laptop)

Bot chạy mỗi giờ trên GitHub, máy của bạn tắt vẫn chạy. Dashboard là một link mở được trên điện thoại và laptop.
Bot chỉ mô phỏng: không cần tài khoản sàn, không cần API key, không gửi lệnh thật.

## 1. Tạo kho trên GitHub
1. Đăng ký hoặc đăng nhập github.com.
2. Bấm **+ > New repository**. Tên: `bot-tien-ao`. Chọn **Public**. Bấm **Create repository**.
   Public là để dùng miễn phí. Ai có link đều xem được, nhưng trong đó chỉ có số liệu tiền ảo.

## 2. Tải file lên
1. Giải nén zip trên laptop.
2. Trong kho mới bấm **uploading an existing file**, kéo tất cả file và thư mục vào, bấm **Commit changes**.
3. Thư mục `.github` hay bị ẩn nên có thể chưa lên. Nếu không thấy nó trong kho:
   **Add file > Create new file**, đặt tên đúng là `.github/workflows/bot.yml`,
   dán toàn bộ nội dung file `bot.yml.txt` vào, bấm **Commit changes**.

## 3. Bật trang web
**Settings > Pages > Source**: chọn **GitHub Actions**.

## 4. Chạy lần đầu
**Actions > bot > Run workflow**. Đợi dấu tích xanh. Link dashboard hiện ngay trong lần chạy đó,
thường là `https://TEN-CUA-BAN.github.io/bot-tien-ao/`.
Trên điện thoại: mở link, chọn **Thêm vào màn hình chính**.

## 5. Nhận cảnh báo
Khi có lệnh ảo, khi bot tự dừng, và đầu mỗi tuần, bot tạo một Issue có nhắc tên bạn, GitHub sẽ gửi email.
Muốn báo trên điện thoại thì cài app GitHub và bật thông báo.

## Dừng khẩn cấp
Sửa `config.json`: đổi `"dung_khan_cap_tu": null` thành thời điểm muốn dừng, ví dụ `"2027-01-05T10:00"`.
Bot bán hết từ giờ đó và đứng ngoài. Đổi lại `null` thì lịch sử được tính như chưa từng dừng.
Không sửa các số khác giữa kỳ, vì bot tính lại từ đầu nên kết quả cũ cũng sẽ đổi theo.

## Nếu lỗi
- Dấu X đỏ trong Actions: mở ra, chụp dòng lỗi gửi cho Claude.
- "Pages not enabled" hoặc 404: làm lại bước 3 rồi chạy lại bước 4.
- Dashboard báo dữ liệu cũ: GitHub đôi khi chạy trễ. Lần sau bot tự tính bù, không mất lệnh.

## Trong gói có gì
`bot.py` lấy giá và ghi kết quả. `engine.py` là luật giao dịch. `payload.py` gom số liệu cho trang web.
`docs/` là dashboard. `test_bot.py` là kiểm thử. `make_backtest.py` tạo lại phần backtest.
