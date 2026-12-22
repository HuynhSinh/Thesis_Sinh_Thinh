# Kế hoạch tuần 4: PROMETHEE II xếp hạng ưu đãi cho từng phân khúc

Nhóm: Sinh (model-driven), Thịnh (data-driven) · Viết ngày 22/12/2026
Người thực hiện: agent trong VS Code, Sinh duyệt từng bước.

## 0. Quy tắc cho agent

1. Đọc repo trước khi sửa. Tên file trong kế hoạch lấy từ báo cáo tuần 2 và 3, nếu repo khác thì theo repo.
2. Làm trên nhánh `tuan-4`. Không sửa file gốc của Thịnh, chỉ đọc. Repo public: file có `household_key` chỉ ghi vào `data/processed/ho/`, không commit.
3. Dùng lại thư viện `promethee.py` đã có. Các test cũ phải vẫn đạt.
4. Mọi con số đưa vào hệ thống phải có nhãn căn cứ:
   - `PAPER`: có bài báo, sách, hoặc tài liệu cô giao đỡ trực tiếp.
   - `DATA`: tính ra từ Dunnhumby.
   - `TAM`: chưa có căn cứ đủ mạnh, phải hiện rõ trên giao diện và trong báo cáo.
5. Không tự nghĩ thêm công thức, ngưỡng hay trọng số. Thiếu thì ghi `TAM` và hỏi Sinh.
6. Không ghi "tối ưu", "chứng minh" hay "nhân quả" cho các kết quả còn nhãn `TAM`.

## 1. Mục tiêu

Trả lời bài toán tuần 1: **khách nào nên nhận ưu đãi nào**, theo ba bước:

1. Chia khách thành 6 phân khúc RFM.
2. Trong **mỗi phân khúc**, PROMETHEE II xếp hạng **tất cả** ưu đãi hợp lệ và chỉ ra ưu đãi tốt nhất.
3. Quy hoạch tuyến tính chia ngân sách, chọn số hộ được gửi.

Tuần này ưu tiên phần model-driven. Bộ ưu đãi của Thịnh dùng tạm và phải **thay được mà không sửa code**.

**Không làm tuần này:** huấn luyện lại uplift, sửa Qini, làm lại toàn bộ giao diện.

## 2. Các quyết định và căn cứ

| Hạng mục | Quyết định | Nhãn | Căn cứ |
|---|---|---|---|
| Cách chấm RFM | Điểm 1–3 cho mỗi biến, tra bảng 27 tổ hợp ra 6 nhóm | PAPER | Hartmann (2023), tài liệu cô giao. Dẫn kèm Miglautsch (2000), cũng trong thư mục Reference |
| Số phân khúc | 6 | PAPER | Hartmann (2023): 6 nhóm dựa trên thông lệ RFM trong ngành và phỏng vấn người dùng. Akbarpour (2025) cũng chia 6 nhóm. Viết là "áp dụng khung 6 nhóm", không viết "6 là tối ưu" |
| Phương án | Ưu đãi, xếp hạng riêng trong từng phân khúc | PAPER | Ajripour (2020) dùng PROMETHEE II xếp hạng 11 hình thức khuyến mãi |
| Bộ ưu đãi | 28 ưu đãi của Thịnh, dùng tạm | TAM | `offers.csv` |
| Tiêu chí | Hiệu quả, chi phí, độ phù hợp với khách | PAPER | Rajković và cộng sự (2020), f1, f2, f3 |
| Cách tính từng tiêu chí | Mục 5 | DATA + TAM | Rajković không cho công thức, nhóm tự cụ thể hóa |
| Dạng hàm ưu tiên | Type V (linear, có q và p) cho cả 3 tiêu chí | PAPER | Podvezko & Podviezko (2010) |
| Ngưỡng q, p | q = chênh lệch nhỏ nhất, p = chênh lệch lớn nhất giữa các phương án | PAPER | Podvezko & Podviezko (2010) dùng khoảng này làm điểm xuất phát. Thay bằng ý kiến chuyên gia khi có |
| Trọng số mặc định | 0,434 / 0,388 / 0,178 | PAPER | Trọng số 0,330 / 0,295 / 0,135 của Rajković, do 10 chuyên gia marketing bán lẻ cho, chuẩn hóa lại cho 3 tiêu chí |
| Trọng số khi dùng | Người dùng chỉnh trên giao diện | PAPER | Brans & Mareschal (2005) |
| Chia ngân sách | Quy hoạch tuyến tính, mỗi hộ tối đa 1 ưu đãi | PAPER | Albert & Goldenberg (2021) mô hình hóa dạng multiple-choice knapsack |
| Mức ngân sách | 25%, 50%, 75% tổng chi phí | TAM | Chưa có căn cứ, chỉ là kịch bản |

Bỏ hai tiêu chí f4 (tương quan với đối thủ) và f5 (nhân lực) của Rajković vì Dunnhumby không có dữ liệu.

**Tiêu chí thứ 4, uplift theo nhóm hàng (Langen & Huber 2023), để sẵn chỗ nhưng tắt.** Bật khi Thịnh gửi số.

## 3. Luồng và module

```
transaction_data.csv ─► segments_rfm6 ─► household_segment.csv
                              │
offers.csv ───────────────────┼─► eligibility ─► eligibility_v2.csv
offer_eligibility.csv ────────┤
                              └─► evaluation ──► evaluation_table.csv
                                                      │
                                   rank_by_segment (PROMETHEE I, II, III)
                                                      │
                                            ranking_by_segment.csv
                                                      │
                                         allocate_lp ─► allocation.csv
```

| Module đề xuất | Việc |
|---|---|
| `src/model_driven/segments_rfm6.py` | Chia 6 phân khúc |
| `src/model_driven/eligibility.py` | Đọc và kiểm tra bộ ưu đãi |
| `src/model_driven/evaluation.py` | Tính 3 tiêu chí |
| `src/model_driven/rank_by_segment.py` | Gọi `promethee.py` cho từng phân khúc |
| `src/model_driven/allocate_lp.py` | Chia ngân sách |
| `src/config.py` (thêm mục tuần 4) | Trọng số, bật/tắt loại ưu đãi, trần, ngân sách, nhãn căn cứ. Giữ hằng số tuần 3 cho đến khi luồng cũ được thay |

## 4. Bộ ưu đãi của Thịnh

Nguồn: `data/interim/dunnhumby_thinh/offer/` (chép từ Drive `Dunhumby/offer` ngày 22/12/2026), gồm `offers.csv`, `offer_eligibility.csv`, `offer_eligibility_matrix.csv`. Đọc bằng `encoding="utf-8-sig"`.

| Loại | Mã | Nội dung | Cách tính hiệu quả | Mặc định |
|---|---|---|---|---|
| Giảm cả đơn | D1–D6 | 3, 5, 8, 10, 12, 15%, đơn từ 20 USD | Suy ra từ phản ứng theo nhóm hàng (`DATA` + `TAM`) | Bật |
| Giảm theo nhóm hàng | C01–C16 | 10% và 20% cho 8 nhóm hàng, đơn từ 20 USD | Đo từ Dunnhumby (`DATA`) | Bật |
| Nhân điểm | P1–P3 | 2, 3, 5 lần điểm | Quy đổi 1 điểm = 0,01 USD (`TAM`) | Bật, gắn nhãn |
| Miễn phí giao hàng | F1–F3 | Đơn từ 20, 35, 70 USD, trị giá 5 USD | Quy đổi giá trị (`TAM`) | **Tắt** |

**Vì sao tắt F:** dữ liệu Dunnhumby nhóm đang dùng không ghi thông tin giao hàng, nên không đo được. Lewis, Singh & Fay (2006) có nghiên cứu phí giao hàng, nhưng ở nhà bán lẻ online. Người dùng vẫn bật lại được.

### Vấn đề phát hiện trong file

1. **Trần chi phí không áp cho F và P.** `cap_pct` loại D và C vượt trần, nhưng 7 ô F/P vượt trần vẫn `eligible = 1`: Needs Attention F1; At Risk F1, F2; Inactive F1, F2, F3, P3.
   Xử lý: giữ nguyên cột gốc, thêm cột `eligible_v2` áp trần cho mọi loại. Mặc định dùng `eligible_v2`, có nút chuyển về cột gốc.
2. **Chi phí D và C khác mẫu số.** D tính trên mọi giỏ hàng. C tính trên giỏ có mua nhóm hàng đó (tính lại trên dữ liệu ra gần khớp). Vì vậy `g1` của C phải dùng cùng mẫu số, và phần "bao nhiêu hộ dùng được" nằm ở `g3`.
3. **Chi phí giống nhau ở cả 6 phân khúc.** Khác biệt giữa các phân khúc hiện chỉ đến từ `g1`, `g3` và trần.
4. **Chưa có cột hiệu quả**, nên Sinh tạm tính ở mục 5.
5. **Chưa có nguồn** cho trần 15/12/10/8/5/3%, đơn tối thiểu 20 USD, phí giao 5 USD, giá trị điểm. Tất cả gắn `TAM`.
6. **28 ưu đãi, nhiều hơn mức 6–10 đã bàn.** PROMETHEE vẫn chạy được, nhưng giao diện chỉ nên hiện nổi bật 5 hạng đầu.

## 5. Công thức

### 5.1 Phân khúc RFM

Tính trên bản gốc, mốc T = ngày cuối + 1.

- R = T trừ ngày mua cuối. F = số `BASKET_ID` khác nhau. M = tổng `SALES_VALUE`.
- Điểm F: a, b = phân vị 33, 66. F ≤ a được 1; F ≤ max(a+1, b) được 2; còn lại 3.
- Điểm M: phân vị 33 và 66, cao hơn thì điểm cao hơn.
- Điểm R: với mỗi hộ mua từ 2 lần, tính số ngày trung bình giữa hai lần mua. Lấy phân vị 50 và 95 của các giá trị đó. R ≤ P50 được 3; R ≤ P95 được 2; còn lại 1.

| Phân khúc | Các tổ hợp RFM |
|---|---|
| Champions | 333, 332, 323 |
| Loyal | 331, 322, 321, 233, 232 |
| Recent | 313, 312, 311, 223, 222 |
| Needs Attention | 221, 213, 133, 132, 123 |
| At Risk | 231, 212, 211, 131, 122 |
| Inactive | 121, 113, 112, 111 |

Nếu Thịnh đã có file hộ → phân khúc thì so hai bản. Lệch thì báo Sinh, không tự chọn.

### 5.2 Ba tiêu chí

Mỗi dòng của `evaluation_table.csv` là một cặp (phân khúc s, ưu đãi o).

**g1, hiệu quả (max):** mức tăng mua ước tính, theo % giỏ hàng.

Bước 1, ước lượng độ dốc β cho từng phân khúc s và nhóm hàng c, bằng hồi quy Poisson có hiệu ứng cố định theo sản phẩm:

```
E[n_it] = exp(α_i + β_sc · x_it)
n_it = số hộ thuộc s mua sản phẩm i trong tuần t
x_it = tổng tiền giảm thẻ / tổng tiền theo giá gốc của sản phẩm i trong tuần t
```

- Giá gốc = tiền bán cộng lại phần giảm thẻ và giảm khớp coupon. Đọc dữ liệu qua `src/dunnhumby.py`, vì loader này đã đổi `RETAIL_DISC` và `COUPON_MATCH_DISC` sang số dương. Kiểm tra lại dấu trước khi cộng.
- Chỉ dùng sản phẩm bán ở ít nhất 85% số tuần, và x ≤ 0,45.

Bước 2, tính g1:

| Loại | g1 |
|---|---|
| C, giảm x cho nhóm c | `sh_c · (exp(β_sc · x) − 1)`, với `sh_c = cost_pct_of_basket / x` |
| D, giảm x cả đơn | `Σ_c w_sc · (exp(β_sc · x) − 1)`, với `w_sc` là tỷ trọng chi tiêu của s cho nhóm c |
| P, nhân m lần điểm | Như D, với `x = (m − 1) · 1%` |
| F | Như D, với `x = cost_pct_of_basket` |

**g2, chi phí (min):** `cost_pct_of_basket` của Thịnh.

**g3, độ phù hợp (max):** % hộ trong phân khúc dùng được ưu đãi, xét 112 ngày cuối. Hộ đạt khi có ít nhất một giỏ ≥ `min_basket_usd` và, với loại C, đã mua nhóm hàng đó.

**Giới hạn phải ghi trong báo cáo:**
- g1 là tương quan, chưa phải nhân quả. Tuần giảm giá thường đi kèm trưng bày và tờ rơi. Thịnh có thể tách bằng `causal_data.csv`.
- g1 đo ở mức sản phẩm nên gồm cả khách đổi nhãn hàng. Chỉ dùng để **xếp hạng**, không đọc là "% doanh thu tăng thật".
- Dạng hàm mũ là đơn giản hóa. van Heerde, Leeflang & Wittink (2001) cho thấy đường cong linh hoạt tốt hơn, có thể có ngưỡng và bão hòa. Các bài về ngưỡng cũng trái chiều: Gupta & Cooper (1992) thấy có, bản lặp lại năm 2015 thấy không.
- Quy đổi điểm thưởng ngang giá trị tiền là `TAM`. Zhang & Breugelmans (2012) thấy khách thích điểm hơn, còn số liệu của Wei & Xiao (2013) lại nghiêng về giảm giá.

### 5.3 PROMETHEE II trong từng phân khúc

Chạy riêng cho mỗi phân khúc, chỉ gồm ưu đãi hợp lệ và đang bật. Với n phương án:

```
d_j(a,b) = g_j(a) − g_j(b)          (đổi dấu với tiêu chí min)
P_j(d)   = 0                         nếu d ≤ q_j
         = (d − q_j) / (p_j − q_j)   nếu q_j < d < p_j
         = 1                         nếu d ≥ p_j
q_j = min |d_j|,  p_j = max |d_j|    (tính trong chính phân khúc đó)
π(a,b) = Σ_j w_j · P_j(d_j(a,b))
φ+(a) = Σ_b π(a,b) / (n − 1)
φ−(a) = Σ_b π(b,a) / (n − 1)
φ(a)  = φ+(a) − φ−(a)
```

Nếu p_j = q_j thì `promethee.py` sẽ báo lỗi vì hàm linear đòi q < p. Khi đó bỏ qua tiêu chí ấy (P_j = 0) và cảnh báo tiêu chí không phân biệt được.

Gọi hàm có sẵn `chay_promethee(X, huong, w, ham, alpha, kieu_sigma)` trong `src/model_driven/promethee.py`, không viết lại công thức.

- **PROMETHEE II:** xếp hạng đầy đủ theo φ. Hạng 1 là ưu đãi đề xuất.
- **PROMETHEE I:** liệt kê các cặp không so sánh được trong 5 hạng đầu.
- **PROMETHEE III:** dùng khoảng như tuần 2, báo các ưu đãi "ngang nhau" với hạng 1.

**Không so φ giữa các phân khúc**, vì mỗi phân khúc là một lần chạy với tập phương án và ngưỡng riêng.

### 5.4 Chia ngân sách

Biến `y_so ≥ 0` là số hộ thuộc s nhận ưu đãi o. Chỉ xét K ưu đãi đứng đầu của mỗi phân khúc, mặc định K = 1.

```
max   Σ e_so · y_so
s.t.  Σ c_so · y_so ≤ B
      Σ_o y_so ≤ N_s
      0 ≤ y_so ≤ N_s · g3_so

e_so = g1_so · giỏ trung bình của s
c_so = g2_o  · giỏ trung bình của s
```

- B = 25%, 50%, 75% của chi phí khi gửi cho mọi hộ dùng được.
- Nếu K > 1, chỉ xét ưu đãi có φ > 0 (`TAM`).
- Hàm mục tiêu **không dùng tổng φ** vì φ khác thang giữa các phân khúc. Đây là điểm khác PROMETHEE V, cần giải thích trong báo cáo.
- Làm tròn xuống số hộ. Trong mỗi phân khúc, chọn hộ theo uplift tuần 3 từ cao xuống, gắn `TAM` vì Qini đang âm.

## 6. Việc cần làm

### Sinh

| # | Việc | Xong khi |
|---|---|---|
| S1 | Sau khi dọn repo (`prompt-don-dep.md`): đọc `CLAUDE.MD` và code tuần 3, chạy lại test cũ | Test cũ đạt, có danh sách file sẽ đụng tới |
| S2 | `segments_rfm6.py` | Mỗi hộ đúng 1 phân khúc, bảng tra có đủ 27 tổ hợp (tổ hợp không có hộ nào vẫn hợp lệ), tổng 2.500 hộ |
| S3 | `eligibility.py` | Đọc đủ 28 ưu đãi, báo đúng 7 ô vượt trần, có `eligible_v2` |
| S4 | `evaluation.py` | Đủ 168 dòng (6 × 28), không ô trống, mỗi giá trị có nhãn căn cứ |
| S5 | `rank_by_segment.py` | Ra bảng hạng cho 6 phân khúc, có φ+, φ−, φ và nhóm ngang nhau |
| S6 | Kiểm tra độ nhạy | Quét trọng số bước 0,1; bật/tắt F và P; đổi trần. Ghi ưu đãi hạng 1 đổi khi nào |
| S7 | `allocate_lp.py` | Chạy 3 mức ngân sách, không vượt B, không hộ nào nhận 2 ưu đãi |
| S8 | Thêm **một** trang giao diện | Mục 7 |
| S9 | Báo cáo tuần 4 | Có bảng căn cứ mục 2 và phần giới hạn mục 5.2 |

Thứ tự bắt buộc: S1 → S5. Nếu thiếu thời gian, bỏ S8 trước, rồi rút gọn S6.

### Thịnh (song song, không chặn Sinh)

| # | Việc |
|---|---|
| T1 | Trả lời 4 câu hỏi ở mục 10 |
| T2 | Gửi file hộ → phân khúc nếu đã có |
| T3 | Thay `g1` bằng ước lượng có tách trưng bày và tờ rơi (`causal_data.csv`) |
| T4 | Uplift theo nhóm hàng cho tiêu chí thứ 4 |

Để thay số, Thịnh chỉ cần gửi CSV có cột `segment, offer_id, g1_effect, uplift_category, cost_pct_of_basket, source`.

## 7. Trang giao diện "Xếp hạng ưu đãi theo phân khúc"

- Chọn 1 trong 6 phân khúc.
- Bảng hạng 1 đến n: tên ưu đãi, 3 điểm tiêu chí, φ+, φ−, φ, nhãn căn cứ.
- Làm nổi 5 hạng đầu và các ưu đãi ngang nhau với hạng 1.
- 3 thanh trọng số, tự quy về tổng bằng 1, có nút "về mặc định Rajković".
- Bật/tắt từng loại D, C, P, F và cách áp trần.
- Ngân sách, và bảng số hộ được gửi theo phân khúc.
- Dòng cảnh báo khi hạng 1 có nhãn `TAM`.

## 8. Kiểm thử

1. Tổng φ trong mỗi phân khúc bằng 0 (sai số 1e-9), φ nằm trong [−1, 1].
2. Ví dụ tính tay 4 phương án × 3 tiêu chí của tuần 2 vẫn đúng.
3. Nhân một tiêu chí với hằng số dương thì thứ hạng không đổi.
4. Một ưu đãi kém hơn hoặc bằng ở mọi tiêu chí không được xếp trên ưu đãi trội hơn nó.
5. Dồn 100% trọng số vào một tiêu chí thì thứ hạng không được ngược với thứ tự của tiêu chí đó (cho phép bằng nhau).
6. Tổng chi phí của bài toán tuyến tính không vượt B, tăng B thì hiệu quả không giảm.
7. Đổi `offers.csv` sang bộ khác vẫn chạy, không sửa code.

## 9. Số chạy thử để đối chiếu

Chạy trên **bản Dunnhumby công khai một năm** (2.469 hộ), nên số trên bản gốc sẽ khác. Chỉ dùng để phát hiện lỗi lớn, **không đưa vào báo cáo**.

Thiết lập: trọng số mặc định, `eligible_v2`, tắt F.

| Phân khúc | Số hộ | Số ưu đãi | Hạng 1 | Hạng 2 | Hạng 3 |
|---|---|---|---|---|---|
| Champions | 765 | 25 | D6, giảm 15% cả đơn (+0,066) | C04 (+0,049) | P1 (+0,047) |
| Loyal | 460 | 24 | C04, giảm 20% thịt và hải sản (+0,065) | D5 (+0,061) | P1 (+0,059) |
| Recent | 457 | 23 | C04, giảm 20% thịt và hải sản (+0,097) | P3 (+0,077) | D4 (+0,075) |
| Needs Attention | 86 | 22 | C10, giảm 20% đồ uống (+0,095) | P3 (+0,091) | P1 (+0,089) |
| At Risk | 404 | 21 | C10, giảm 20% đồ uống (+0,118) | P1 (+0,098) | P2 (+0,088) |
| Inactive | 297 | 17 | P1, 2 lần điểm (+0,167) | C10 (+0,104) | P2 (+0,079) |

**Ba điều cần để ý:**
- Khoảng cách giữa các hạng đầu rất nhỏ, nên PROMETHEE III có thể báo ngang nhau. Đừng nói "ưu đãi tốt nhất" quá chắc.
- Bật F trở lại thì hạng 1 của Champions đổi từ D6 sang C04.
- P1 hay thắng khi trọng số chi phí hoặc độ phù hợp cao, vì nó gần rẻ nhất và không đòi đơn tối thiểu. Hiệu quả của nó lại là số `TAM`, nên kết quả của Inactive là yếu nhất.

## 10. Câu hỏi đang chờ

**Thịnh**
1. Trần chi phí có định áp cho F và P không?
2. Trần 15/12/10/8/5/3%, đơn tối thiểu 20 USD, phí giao 5 USD và giá trị điểm lấy từ đâu?
3. Có file hộ → phân khúc chưa?
4. Khi nào có hiệu quả theo từng ưu đãi?

**Cô**
1. Ưu đãi không có trong dữ liệu (điểm, giao hàng) có được giữ nếu ghi rõ là giả định không?
2. Dùng ngưỡng theo Podvezko trước, hỏi chuyên gia sau, có ổn không?

**Sinh**
1. Chuyên gia sẽ là ai?
2. Hạn nộp có phải thứ Bảy 26/12 không?

## 11. Tài liệu tham khảo

Cột "Đã đọc" ghi mức mà Claude đã đọc khi viết kế hoạch. **Phải đọc bản đầy đủ trước khi trích vào khóa luận.**

| Tài liệu | Dùng cho | Đã đọc |
|---|---|---|
| Brans & Mareschal (2005). PROMETHEE Methods. *Multiple Criteria Decision Analysis: State of the Art Surveys*, ch. 5 | PROMETHEE I, II, hàm ưu tiên, trọng số | Các đoạn liên quan (có trên Drive) |
| Podvezko & Podviezko (2010). *Technological and Economic Development of Economy* 16(1), 143–158 | Type V, ngưỡng q và p | Tóm tắt nội dung |
| Rajković và cộng sự (2020). *Annals of the Faculty of Economics in Subotica* 56(43), 153–169 | Tiêu chí và trọng số | Tóm tắt nội dung |
| Çiçekli, Ventura & Bilgehan (2018). *Ege Academic Review* 18(4), 727–739 | PROMETHEE cho khuyến mãi, ngưỡng từ giám đốc marketing | Tóm tắt nội dung |
| Ajripour (2020). Kỷ yếu, University of Szeged | PROMETHEE II xếp hạng khuyến mãi | Trích đoạn |
| Hartmann (2023). The Research Behind Our New RFM Feature. Klaviyo Engineering | 6 phân khúc | Toàn văn (có trên Drive) |
| Miglautsch (2000). *Journal of Database Marketing* 8(1), 67–72 | Chấm điểm RFM | Toàn văn (có trên Drive) |
| Akbarpour và cộng sự (2025). *Advances in Industrial Engineering* 59(2), 343–358 | Tiền lệ 6 nhóm từ RFM | Tóm tắt nội dung |
| Langen & Huber (2023). *PLOS ONE* | Uplift theo nhóm hàng | Các đoạn liên quan (có trên Drive) |
| Albert & Goldenberg (2021). E-Commerce Promotions Personalization via Online Multiple-Choice Knapsack with Uplift Modeling | Chia ngân sách | Các đoạn liên quan (có trên Drive) |
| van Heerde, Leeflang & Wittink (2001). *Journal of Marketing Research* 38, 197–215 | Quan hệ mức giảm và doanh số | Tóm tắt |
| Gupta & Cooper (1992). *Journal of Consumer Research* 19(3), 401–411 | Ngưỡng khuyến mãi | Tóm tắt |
| Kukar-Kinney & Carlson (2015). *IJRM* 32(4), 442–444 | Kết quả trái chiều về ngưỡng | Tóm tắt |
| Zhang & Breugelmans (2012). *Journal of Marketing Research* 49(1), 50–65 | Điểm thưởng so với giảm giá | Bài giới thiệu của trường |
| Wei & Xiao (2013). Are points like money? *Marketing Letters* | Quy đổi điểm và giảm giá | Tóm tắt nội dung |
| Lewis, Singh & Fay (2006). *Marketing Science* 25(1), 51–64 | Miễn phí giao hàng | Tóm tắt |
