# Báo cáo chạy tự động tuần 4

Agent chạy theo `task-tu-dong.md`, đêm 22 rạng sáng 23/12/2026. File này vừa là nhật ký vừa là báo cáo.

## 1. Tóm tắt

Đang chạy. Xem bảng trạng thái.

## 2. Bảng trạng thái

| Bước | Trạng thái | Commit | Ghi chú |
|---|---|---|---|
| 0. Chuẩn bị | xong | `e2a0e3e` | 93 test cũ đạt. Script tham khảo khớp mục 9 của kế hoạch |
| 1. Phân khúc | xong | `05c06ad` | 2.500 hộ, số hộ 6 phân khúc khớp mục 9. 6 test mới |
| 2. Ưu đãi | xong | `53ab11a` | 28 ưu đãi, đúng 7 ô vượt trần, eligible_v2 cho 25/24/23/22/21/17 ưu đãi. 8 test mới |
| 3. Ba tiêu chí | xong | `9b72947` | beta.csv 54 dòng, evaluation_table.csv 168 dòng, không ô trống, lệch 0 so với file tham khảo. 18 test mới |
| 4. Xếp hạng | xong | `834b58e` | Hạng, φ, khoảng PROMETHEE III lệch 0 so với file tham khảo. 36 test mới |
| 5. Chia ngân sách | xong | `425fd67` | LP 3 mức ngân sách khớp mục 9. `python -m src.run_tuan4` chạy được. Toàn bộ test đạt. 49 test mới |
| 6. Độ nhạy | xong | `dbe8574` | 4 phần độ nhạy, số đếm khớp mục 9. 5 test mới. Viết `them_g1` dạng vector cho nhanh, kết quả lệch 0 |
| 7. Báo cáo kết quả | xong | `6bd044c` | `docs/tuan-4-ket-qua.md`, số lấy từ CSV |
| 8. Trang giao diện | chưa làm | | |
| 9. Kết thúc | chưa làm | | |

## 3. Kết quả (bản nháp sau bước 4)

Trọng số mặc định, `eligible_v2`, tắt F. Số từ `data/processed/tuan-4/ranking_by_segment.csv`, trùng khớp file tham khảo.

| Phân khúc | Số hộ | Số ưu đãi | Hạng 1 | Hạng 2 | Hạng 3 | Ngang hạng 1 |
|---|---|---|---|---|---|---|
| Champions | 824 | 25 | C04 (+0,136) | C08 (+0,065) | D6 (+0,055) | không |
| Loyal | 480 | 24 | C04 (+0,180) | C08 (+0,067) | P1 (+0,057) | không |
| Recent | 456 | 23 | C04 (+0,208) | P3 (+0,062) | P1 (+0,059) | không |
| Needs Attention | 92 | 22 | C04 (+0,232) | P1 (+0,076) | C03 (+0,066) | không |
| At Risk | 385 | 21 | C04 (+0,146) | P1 (+0,130) | P2 (+0,086) | P1 |
| Inactive | 263 | 17 | P1 (+0,161) | C10 (+0,085) | P2 (+0,072) | không |
