# Thay đổi phần A (`src/data_driven/`) ở tuần 3 — để Thịnh review

> Sinh (qua Claude, chạy tự động 18/12/2026), nhánh `tuan-3-dunnhumby`. Bản X5 gốc của Thịnh: commit `8aa9d31`,
> bản sao ở `archive/x5_tuan2/src/data_driven/`. Xem diff: `git diff 8aa9d31 -- src/data_driven/`.
> Nguyên tắc: **chỉ đổi đầu vào và đầu ra sang Dunnhumby, giữ nguyên thuật toán.**

## 1. `features.py` — viết lại phần đọc dữ liệu

| Trước (X5) | Sau (Dunnhumby) |
| --- | --- |
| Đọc `purchases.csv` (polars streaming), `clients.csv`, `uplift_train.csv`; 1 dòng / `client_id` | Đọc **`hh_campaign.csv` của Thịnh** (75.000 cặp hộ × chiến dịch); `TREATED` → `T`, `SPEND_PER_WEEK` → `Y` |
| 15 đặc trưng mua hàng + hồ sơ | Giữ các cột đặc trưng của Thịnh: `WINDOW_DAYS, OTHER_ACTIVE_CAMPAIGNS, PRE_SPEND, PRE_BASKETS, PRE_AVG_BASKET, PRE_DISTINCT_PRODUCTS, PRE_DISCOUNT_SHARE, PRE_RECENCY, PAST_CAMPAIGNS, PAST_REDEMPTIONS, HAS_DEMO` + one-hot `CAMPAIGN_TYPE` và 7 cột `DEMO_*` |
| — | **Thêm** 8 cột RFM tính tại `START_DAY` (chỉ giao dịch `DAY < START_DAY`): `RFM_recency_days, RFM_frequency, RFM_monetary, RFM_R, RFM_F, RFM_M, RFM_S, RFM_tier` (hàm `rfm_tai_ngay` trong `src/model_driven/rfm.py`). Hộ chưa mua trước START_DAY: F = M = 0, điểm 1/1/1 |
| — | **Bỏ** `PRE_COUPON_PRODUCT_SPEND` (phụ thuộc danh sách sản phẩm của từng chiến dịch, không có cho chiến dịch giả định). Các cột kết quả (`SPEND, BASKETS, COUPON_PRODUCT_SPEND, REDEEMED`) không làm đặc trưng |
| Điền thiếu: tuổi, recency | `PRE_AVG_BASKET`, `PRE_DISCOUNT_SHARE` thiếu (không mua trong 56 ngày) → 0; `PRE_RECENCY` thiếu (chưa từng mua, 70 dòng) → số ngày từ đầu dữ liệu |
| Ghi `data/processed/features.parquet` | Ghi `data/processed/ho/features_train.parquet` (75.000 dòng) và **`ho/features_score.parquet`** (2.500 hộ) — local, gitignore |

**Bảng chấm điểm (mới).** Để có **một uplift cho mỗi hộ**, tính đặc trưng của từng hộ tại `ref = 712` (DAY lớn nhất + 1)
cho một chiến dịch giả định: loại `TypeA`, `WINDOW_DAYS` = trung vị của TypeA (48 ngày), `OTHER_ACTIVE_CAMPAIGNS = 0`
(cả ba trong `src/config.py`). Hàm `dac_trung_truoc()` **tái tạo công thức của Thịnh** (suy ra từ dữ liệu, chưa có
tài liệu mô tả):

- `PRE_*` trên cửa sổ `[ref − 56, ref)`; `PRE_AVG_BASKET = PRE_SPEND / PRE_BASKETS`;
- `PRE_DISCOUNT_SHARE = giảm / (doanh thu + giảm)`, giảm = RETAIL_DISC + COUPON_DISC + COUPON_MATCH_DISC (đã đổi dấu);
- `PRE_RECENCY = ref − DAY mua cuối`; `PAST_CAMPAIGNS` = số chiến dịch được gửi có `START_DAY < ref`;
  `PAST_REDEMPTIONS` = số lượt đổi có `DAY < ref`.

`kiem_tra_tai_tao()` so công thức này với `hh_campaign.csv` trên **cả 75.000 dòng**: khớp hết (sai lệch lớn nhất
0,009 ở `PRE_DISCOUNT_SHARE`, 0,005 ở `PRE_AVG_BASKET` — do làm tròn / float32; 0 dòng lệch quá 0,011).
**Nhờ Thịnh xác nhận** đây đúng là cách anh tính.

## 2. `run.py` — đổi đầu vào/ra, thuật toán giữ nguyên

Giữ nguyên: `lgbm()`, `logreg()`, X-learner, DR-learner (`min_propensity=0.02, cv=5`), response model, xếp ngẫu nhiên,
5 fold, thứ hạng % trong fold, Qini, uplift top 30%, bootstrap 500 lần, ma trận PROMETHEE chọn mô hình, đồ thị Qini.

Đổi:

1. `load_data()`: đọc `ho/features_train.parquet`, `ho/features_score.parquet`; `assert len(df) == 75_000`.
2. **Fold chia theo hộ**: `StratifiedGroupKFold(groups=household_key)` thay cho `StratifiedKFold` theo dòng.
   Lý do: mỗi hộ có 30 dòng; chia theo dòng thì cùng một hộ ở cả train và test (rò rỉ). Phân tầng `2T + (Y > 0)`
   thay cho `2T + Y` vì Y giờ liên tục.
3. Đơn vị: Y là USD/tuần → bỏ nhân 100 trong đồ thị, nhãn trục, đơn vị `promethee_criteria.csv` = USD/tuần.
4. `predictions.csv` (có id) → `ho/predictions_pairs.csv` (local; thêm cột `CAMPAIGN`, `fold`).
5. **Thêm Bước 4b `fit_full_predict()`**: fit X-learner và DR-learner (cùng cấu hình) trên toàn bộ 75.000 cặp, dự đoán
   cho bảng chấm điểm → `ho/hh_uplift.csv` (`household_key, uplift_x, uplift_dr`). Đây là đầu vào của phần B, C.

Kết quả lần chạy 18/12/2026 (≈ 45 giây):

| | X-learner | DR-learner | Response | Ngẫu nhiên |
| --- | --- | --- | --- | --- |
| Qini (USD/tuần) [KTC 95%] | −1,39 [−1,90; −0,84] | −1,40 [−1,96; −0,82] | −1,56 | +0,34 |
| Uplift từng hộ (Bước 4b): TB / trung vị / % > 0 | +0,42 / +0,09 / 51,3% | +1,69 / +0,66 / 89,8% | | |

Chênh lệch thô T1 − T0 = +34,8 USD/tuần (chưa hiệu chỉnh) trong khi uplift ước lượng chỉ ~0,4–1,7: phần lớn chênh lệch
là do **chọn hộ để gửi** (TypeA gửi 32% hộ, chủ yếu hộ chi tiêu cao), không phải tác động của chiến dịch.

## 3. Câu hỏi cho Thịnh

1. **Qini âm cho cả X và DR** (thấp hơn xếp ngẫu nhiên). Dunnhumby là dữ liệu quan sát: Qini so sánh nhóm T và C trong
   từng phần được nhắm mà không hiệu chỉnh propensity, nên bị nhiễu bởi việc chọn hộ. Có nên đổi sang Qini có trọng số
   IPW / AUUC dựa trên điểm DR (doubly robust) để đánh giá? Trong lúc chờ, luồng vẫn dùng X-learner (`MODEL = "x"`).
2. Y = `SPEND_PER_WEEK` có hợp lý không, hay anh muốn Y = `SPEND` / `BASKETS` / chi tiêu sản phẩm có coupon?
3. Nhóm chứng của chiến dịch c gồm cả hộ đang nhận chiến dịch khác (`OTHER_ACTIVE_CAMPAIGNS` > 0). Có nên loại các
   dòng này, hay giữ và coi là đặc trưng như hiện tại? `OTHER_ACTIVE_CAMPAIGNS` đếm cả chiến dịch bắt đầu sau START_DAY.
4. Bootstrap đang lấy mẫu theo dòng; với dữ liệu bảng (30 dòng / hộ) có nên bootstrap theo hộ?
5. Đặc trưng chiến dịch giả định (TypeA, 48 ngày) để chấm uplift từng hộ: anh có cách khác không (ví dụ trung bình
   uplift của hộ qua 3 loại chiến dịch)?
6. Ngoài `hh_campaign.csv`, các file `campaign_cost*_v2`, `unmatched_diagnosis.csv`, `priceProduct.csv` chỉ dùng để đối
   chiếu; `hh_campaign_pre112.csv` không dùng (cả hai bản đều không rò rỉ, theo quy tắc chọn `hh_campaign.csv`).
