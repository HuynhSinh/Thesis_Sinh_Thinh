# Giả định và câu hỏi (chạy tự động tuần 3, 18/12/2026)

Mỗi mục: quyết định → lý do. Các câu cần người chốt nằm ở cuối file và trong báo cáo chạy tự động.

## Quyết định đã tự chọn

**D1. Dữ liệu.** Có đủ 8 file gốc trong `data/raw/dunnhumby/` và 10 file của Thịnh trong `data/interim/dunnhumby_thinh/`;
không cần tìm trong Downloads/Desktop.

**D2. `hh_campaign.csv` thay vì `hh_campaign_pre112.csv`.** Hai file chỉ khác 6 cột `PRE_*` (cửa sổ 56 ngày so với 112 ngày
trước START_DAY). Đã tái tạo lại từ dữ liệu gốc: mọi cột `PRE_*`, `PRE_RECENCY`, `PAST_REDEMPTIONS` chỉ dùng `DAY < START_DAY`,
nên **cả hai đều không rò rỉ** thông tin sau ngày bắt đầu → theo quy tắc 0.1 dùng `hh_campaign.csv`.
Ghi chú: `OTHER_ACTIVE_CAMPAIGNS` đếm cả chiến dịch bắt đầu *sau* START_DAY nhưng chồng cửa sổ (biết trước lịch gửi
của nhà bán lẻ, không phải hành vi của hộ) → giữ, ghi chú cho Thịnh.

**D3. Chi phí chiến dịch của Thịnh:** dùng `campaign_cost_v2.csv` / `campaign_type_cost_v2.csv` (bản mới nhất) để đối chiếu.
Chi phí trong luồng chính vẫn theo phương pháp mục 3.2–3.3 của task (mệnh giá coupon thật × p_redeem theo hạng).

**D4. Kết quả Y của phần A = `SPEND_PER_WEEK`** (chi tiêu USD/tuần trong cửa sổ chiến dịch). Lý do: `REDEEMED` của nhóm
không được gửi luôn bằng 0, nên không đo được tác động nhân quả; `SPEND` thô phụ thuộc độ dài cửa sổ (33–162 ngày).

**D5. Uplift "mỗi hộ một giá trị".** Mô hình học trên 75.000 cặp (hộ, chiến dịch) với đặc trưng tại START_DAY; sau đó
fit lại trên toàn bộ và dự đoán cho **một chiến dịch giả định bắt đầu ngày ref = DAY lớn nhất + 1 = 712**, đặc trưng tính
tại 712 bằng đúng công thức của Thịnh (đã kiểm tra tái tạo). Đặc trưng riêng của chiến dịch giả định đặt trong config:
loại TypeA, độ dài cửa sổ = trung vị của TypeA, `OTHER_ACTIVE_CAMPAIGNS = 0`.

**D6. Bỏ hai cột phụ thuộc danh sách sản phẩm của từng chiến dịch** khỏi đặc trưng (`PRE_COUPON_PRODUCT_SPEND`) vì không
định nghĩa được cho chiến dịch giả định; `COUPON_PRODUCT_SPEND`, `SPEND`, `BASKETS`, `REDEEMED` là kết quả nên không làm đặc trưng.

**D7. Chia fold theo hộ** (`StratifiedGroupKFold`, nhóm = household_key, phân tầng theo T và Y > 0) thay cho
`StratifiedKFold` theo dòng: mỗi hộ có 30 dòng, chia theo dòng thì cùng hộ nằm ở cả train và test. Thuật toán học giữ nguyên.

**D8. PROMETHEE chạy trên toàn bộ hộ có RFM** (không chỉ hộ uplift > 0); c_i của mọi hộ tính với gói "nếu được gửi"
(hạng Ngủ đông = P10), giống `expected_cost` trong bản tham khảo. LP mới loại hộ uplift ≤ 0.

**D9. Ngân sách mặc định B** = 50% tổng chi phí kỳ vọng nếu gửi mọi hộ có uplift > 0 (gợi ý của task), tính lúc chạy;
`B_TY_LE = 0.5` trong config, có thể ghi đè bằng `--B`.

**D10. Trọng số PROMETHEE mặc định** uplift 0,5 – S 0,25 – c_i 0,25 (tiêu chí nhân quả là chính, giống 0,4/0,2/0,2/0,2 tuần 2
nhưng còn 3 tiêu chí). Hàm ưu tiên: uplift Linear (q = 0,1·σ, p = σ); S Linear (q = 1 điểm, p = 5 điểm = một hạng);
c_i V-shape (p = σ). Đều là đề xuất, chưa có trong tài liệu.

**D11. Vector hóa ma trận quan hệ PROMETHEE I/III** trong `promethee.py` (cùng kết quả, 20 test cũ vẫn pass) vì vòng lặp
Python n² với n ≈ 2.500 quá chậm. Công thức flow, profile, khoảng III giữ nguyên.

**D12. Code X5 tuần 2** chuyển sang `archive/x5_tuan2/` (code + CSV kết quả đã commit). Dữ liệu X5 trong `data/raw/` giữ nguyên trên ổ đĩa.

**D13. Kết quả từng hộ** (có household_key) ghi vào `data/processed/ho/` (gitignore). Chỉ commit CSV tổng hợp theo hạng / kịch bản.

**D14. Loader:** giảm giá đổi sang dương bằng **đổi dấu** (−x), không dùng `abs()` như bản tham khảo: bản gốc có 36 dòng
`RETAIL_DISC > 0`; đổi dấu giữ chúng là số âm, khớp công thức `PRE_DISCOUNT_SHARE` của Thịnh. Với `COUPON_DISC` (luôn ≤ 0) hai cách như nhau.

## Câu hỏi mở (cần Thịnh hoặc cô)

(được bổ sung trong quá trình chạy, xem thêm báo cáo `bao-cao-chay-tu-dong.md`)
