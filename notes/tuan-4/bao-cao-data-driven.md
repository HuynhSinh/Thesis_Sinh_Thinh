# Báo cáo chạy tự động: uplift bằng Double ML, đưa vào PROMETHEE

Bắt đầu 24/12/2026, nhánh `tuan-4-uplift` (tạo từ `tuan-4`, commit `cd4a39d`). Chưa push gì.

## 1. Tóm tắt

Đang chạy.

## 2. Bảng trạng thái

| Bước | Nội dung | Trạng thái | Commit | Ghi chú |
|---|---|---|---|---|
| 0 | Chuẩn bị, mốc test, bản chuẩn | xong | `9917eff` | 222 test cũ đạt. Script tham khảo ra 976 nhóm hàng nhỏ, 88.918 dòng, mọi số khớp mục 4 của kế hoạch. Chạy mất 1.361 giây |
| 1 | Bảng tuần | xong | `481861f` | 976 nhóm hàng nhỏ, 88.918 dòng sau khi lọc 85%, đúng như kế hoạch. Chạy 30 giây |
| 2 | Double ML | xong | `57c7831` | Ba CSV khớp bản chuẩn từng chữ số. Giữ 7 trong 9 nhóm hàng, đúng như kế hoạch. Chạy 1.128 giây |
| 3 | Đánh giá và PROMETHEE | xong |  | Ba CSV trùng bản chuẩn, tổng φ = −1e-10. Phải lưu thêm β đủ chữ số, vì đọc β từ CSV đã làm tròn thì q lệch 6e-6 |
| 4 | Độ nhạy, lệnh `run_uplift` | chưa làm | | |
| 5 | Báo cáo kết quả | chưa làm | | |
| 6 | Trang giao diện | chưa làm | | |
| 7 | Chạy lại từ đầu, hoàn thiện | chưa làm | | |
