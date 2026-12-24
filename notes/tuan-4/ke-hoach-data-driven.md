# Kế hoạch data-driven tuần 4: uplift bằng Double Machine Learning, đưa vào PROMETHEE

Ngày 24/12/2026. **Mô hình đã chốt: Double Machine Learning** (Sinh quyết định).
Phần data-driven của **Thịnh** là mục 3.1 đến 3.6. Phần model-driven của **Sinh** là mục 3.7 đến 3.9.

| File | Dùng để |
|---|---|
| `ke-hoach-data-driven.md` (file này) | Quyết định, công thức, số để đối chiếu, giới hạn |
| `task-tu-dong-uplift.md` | Agent tự chạy từng bước |
| `tham_khao_uplift.py` | Code mẫu đã chạy đúng trên dữ liệu gốc |

File này thay mục 2 (bộ ưu đãi, cách đo hiệu quả, ngân sách) và mục 5 của `ke-hoach-tuan-4.md`. Các mục khác giữ nguyên.
Nhãn căn cứ: `PAPER` là có bài báo hoặc sách, `DATA` là tính từ Dunnhumby, `TAM` là chưa có căn cứ.

## 1. Luồng DSS lai

```
transaction_data + causal_data ─► bảng nhóm hàng nhỏ x tuần ─► Double ML ─► uplift theo nhóm hàng   [Thịnh, data-driven]
                                                                                   │
6 phân khúc RFM + giỏ hàng ─► bảng phân khúc x ưu đãi (uplift, chi phí, độ phù hợp)◄┘               [Sinh, model-driven]
                                          │
                       PROMETHEE I, II, III (xếp hạng) ─► PROMETHEE V (chia ngân sách) ─► danh sách hộ
```

## 2. Quyết định và căn cứ

### 2.1 Vì sao Double ML, không phải X-learner hay DR-learner

| | X-learner, DR-learner (tuần 3) | Double ML (tuần 4) |
|---|---|---|
| Trả lời câu hỏi | Gửi *một chiến dịch* thì hộ này mua thêm bao nhiêu | Giảm giá *nhóm hàng này* x% thì lượng mua tăng bao nhiêu |
| Tác động | Có gửi hoặc không gửi | Mức giảm giá, là số liên tục |
| Lấp được bảng phân khúc × ưu đãi | Không, vì không tách theo từng ưu đãi | Có |
| Kết quả kiểm tra | Qini −1,39 và −1,40, thấp hơn chọn ngẫu nhiên (0,34), khoảng tin cậy không chồng nhau | Giả dược đạt ở cả 7 nhóm hàng được giữ |
| Vai trò trong khóa luận | Để so sánh | Tính tiêu chí uplift cho PROMETHEE |

Nguồn: X-learner của Künzel và cộng sự (2019), DR-learner của Kennedy (2023), Double ML của Chernozhukov và cộng sự (2018).

### 2.2 Số cũ không có nguồn, đã bỏ

| Con số | Quyết định | Lý do |
|---|---|---|
| Trần chi phí 15/12/10/8/5/3% theo phân khúc | **Bỏ** | Không tìm thấy tài liệu nào đỡ các mức này. Ngân sách chung trong PROMETHEE V làm thay (Brans & Mareschal 2005). Một nhà bán lẻ thật cũng dùng một ngân sách chung cho tổng tiền giảm (Baek, Ma & Mitrofanov 2025) |
| Đơn tối thiểu 20 USD | **Bỏ** | Uplift đo từ giảm giá thẻ thành viên, dữ liệu không ghi điều kiện này |
| 1 điểm = 0,01 USD, nhân 2/3/5 điểm (P1–P3) | **Bỏ khỏi xếp hạng** | Dữ liệu không có điểm nên không đo được uplift. Ghi vào hướng mở rộng, dẫn Zhang & Breugelmans (2012) |
| Phí giao 5 USD (F1–F3) | **Bỏ khỏi xếp hạng** | Dữ liệu không có giao hàng |
| Mỗi hộ dùng ưu đãi 1 lần | **Bỏ** | Chi phí tính trên chi tiêu thật của phân khúc trong một đợt (mục 3.7) |
| Ngân sách 25/50/75% | **Bỏ** | Ngân sách là số người dùng nhập (Albert & Goldenberg 2021). Báo cáo chỉ minh họa 5 mức cách đều |

### 2.3 Số đang dùng

| Hạng mục | Quyết định | Nhãn | Căn cứ |
|---|---|---|---|
| Mức giảm | 10% và 20% | PAPER + DATA | Dưới khoảng 10% thường gần như không tăng, trên khoảng 25% tăng thêm rất ít (van Heerde và cộng sự 2002, tr. 212–213). Một nhà bán lẻ lớn ở Mỹ dùng đúng dải 10–20% (Baek và cộng sự 2025). Mức 20% có thật trong dữ liệu: ở các nhóm được giữ, 8% đến 29% số dòng có mức giảm từ 20% trở lên |
| Đo cái gì | Lượng mua tính bằng tiền theo giá gốc (giá chưa giảm × số lượng) | PAPER + DATA | Mô hình SCAN*PRO đo lượng bán, không đếm người mua. Nếu chỉ đếm số hộ mua thì bỏ sót phần mỗi hộ mua nhiều hơn: uplift 20% của thịt, hải sản chỉ còn 21% thay vì 40% |
| Nhóm hàng | Theo cây ngành hàng của Dunnhumby, hàm `nhom_hang` | DATA | Gộp sản phẩm thành vài nhóm lớn có tiền lệ ở Langen & Huber (2023) |
| Mô hình | Double ML, phần dư hồi quy theo phần dư | PAPER | Chernozhukov và cộng sự (2018) |
| Dữ liệu bảng | Khử đặc điểm cố định bằng sai phân, chia mẫu theo nhóm hàng nhỏ, kết hợp nhiều mô hình học | PAPER | Clarke & Polselli (2026) |
| Số phần chia mẫu | 5 | PAPER | Chernozhukov và cộng sự (2018), Remark 3.1: 4 hoặc 5 phần tốt hơn 2 |
| Lặp lại cách chia | 11 lần, lấy trung vị | PAPER, số lần `TAM` | Cùng bài, Definition 3.3. Xét riêng từng lần chia, 7 trong 9 nhóm hàng cho cùng kết luận ở cả 11 lần; đồ uống được giữ ở 1/11 lần, sữa trứng được giữ ở 10/11 lần |
| Ba mô hình học | HistGradientBoosting, ExtraTrees, Lasso | PAPER, siêu tham số `TAM` | Dùng riêng từng mô hình thì β lệch bản chính nhiều nhất 0,12 ở các nhóm được giữ |
| Dạng hàm | Lũy thừa theo chỉ số giá | PAPER | SCAN*PRO, van Heerde và cộng sự (2002), tr. 203–204. Thêm số hạng bậc hai: không có ý nghĩa ở 6/7 nhóm được giữ, có ý nghĩa ở chăm sóc cá nhân |
| Yếu tố gây nhiễu | Trưng bày, tờ rơi, tuần, nhóm hàng | PAPER | Có đủ trong SCAN*PRO |
| Mua trữ | Kiểm tra bằng tổng tác động 3 tuần và 5 tuần | PAPER | van Heerde, Leeflang & Wittink (2000) dùng giá các tuần trước và sau để đo phần này |
| Trọng số khi ước lượng | Số hộ mua trung bình của nhóm hàng nhỏ | PAPER | Nhóm ít người mua thì số liệu dao động mạnh hơn. Solon, Haider & Wooldridge (2015) nêu đây là một lý do để dùng trọng số, gợi ý cách kiểm tra, và khuyên báo cả bản không trọng số (mục 4.2) |
| Giữ hay loại nhóm hàng | Uplift khác 0 ở mức 5% **và** qua phép thử giả dược | PAPER | Athey & Imbens (2017), mục 3.1 |
| Một β cho cả 6 phân khúc | Dùng chung | DATA | Kiểm định ở mục 4.3: 5/7 nhóm được giữ không thấy khác biệt giữa các phân khúc |
| Một đợt ưu đãi | 39 ngày | DATA | Trung vị độ dài của 30 chiến dịch là 38,5 ngày |
| Cửa sổ "gần đây" | 112 ngày | TAM | Lấy theo file ưu đãi. Thử 39 và 56 ngày: tương quan hạng từ 0,96 |
| Nhóm hàng nhỏ phải bán ở ≥ 85% số tuần | 85% | TAM | Thử 70% và 95%: β lệch bản chỉ dùng GB nhiều nhất 0,15 |
| Tiêu chí và trọng số | **Uplift** 0,330, chi phí 0,295, độ phù hợp 0,135 | PAPER | Rajković và cộng sự (2020) |
| Hàm ưu tiên, q, p | Type V, q = chênh nhỏ nhất, p = chênh lớn nhất | PAPER | Podvezko & Podviezko (2010). Có ý kiến chuyên gia thì thay |
| Giữ nguyên q, p khi thử độ nhạy | Tính một lần trên bảng chính | PAPER, cách áp dụng là suy luận của nhóm | q, p là mức chênh lệch theo ý *người ra quyết định* (Brans & Mareschal 2005, tr. 171), không phải của dữ liệu. Dùng β riêng từng phân khúc: giữ nguyên q, p thì tương quan hạng với bản chính là 0,86, tính lại q, p thì 0,48 |

### 2.4 Bộ ưu đãi còn lại: 14

7 nhóm hàng × 2 mức, đều có sẵn trong `offers.csv` của Thịnh.

| Nhóm hàng | 10% | 20% |
|---|---|---|
| Rau quả | C01 | C02 |
| Thịt, hải sản | C03 | C04 |
| Deli, bánh | C05 | C06 |
| Chăm sóc cá nhân | C07 | C08 |
| Sữa trứng | C11 | C12 |
| Đông lạnh | C13 | C14 |
| Bánh kẹo, ăn vặt | C15 | C16 |

Bị loại theo cùng một quy tắc "không đo được uplift đáng tin":
- C09, C10 (đồ uống): trượt giả dược (t = 2,30).
- D1–D6 (cả đơn): chứa cả đồ uống và hàng khô khác, là các nhóm trượt giả dược.
- P1–P3, F1–F3: không có dữ liệu.

## 3. Công thức

### 3.1 Uplift
Phần mua thêm do ưu đãi gây ra: E[Y(có ưu đãi) − Y(không có)] (Gutierrez & Gérardy 2017).

### 3.2 Mô hình
```
ln(S_it) = β_c · ln(P_it) + g(W_it) + α_i + u_it          uplift_c(x) = (1 − x)^β_c − 1
```
- i = nhóm hàng nhỏ (`SUB_COMMODITY_DESC`), t = tuần, c = nhóm hàng lớn.
- S = lượng mua tính bằng tiền theo giá gốc. P = giá thực trả / giá gốc = 1 − mức giảm. Mức giảm của nhóm hàng nhỏ là trung bình các sản phẩm, trọng số cố định theo doanh số cả kỳ.
- W = tỷ lệ cửa hàng có trưng bày, tỷ lệ có tờ rơi (`causal_data.csv`), tuần, nhóm hàng. α_i = đặc điểm cố định của nhóm hàng nhỏ.
- Dùng nhóm hàng nhỏ thay vì từng sản phẩm, vì khách đổi từ sản phẩm này sang sản phẩm kia không phải là mua thêm. Khoảng 1/3 mức tăng của một nhãn hàng là lấy của nhãn khác (van Heerde, Gupta & Wittink 2003).

### 3.3 Double ML
1. Sai phân: Δy_it = y_it − y_i,t−1, tương tự với ln(P). α_i tự triệt tiêu.
2. Chia 5 phần theo i. Học trên 4 phần, dự đoán Δy và Δln(P) của phần còn lại từ (W_it, W_i,t−1). Lấy trung bình 3 mô hình học.
3. Phần dư của Δy hồi quy theo phần dư của Δln(P), riêng từng nhóm hàng c, trọng số = số hộ mua trung bình của i. Hệ số là β_c. Sai số chuẩn SE gom cụm theo i.
4. Lặp bước 2 và 3 với 11 cách chia khác nhau, rồi gộp:
```
β_c  = trung vị của β_c,s                     s = 1..11
SE_c² = trung vị của ( SE_c,s² + (β_c,s − β_c)² )
```

### 3.4 Giả dược
Thêm Δln(P) của **tuần sau** vào mô hình. Giảm giá tuần sau chưa xảy ra nên không thể gây ra lượng mua tuần này, và hệ số của nó phải gần 0. Khác 0 nghĩa là còn yếu tố gây nhiễu, hoặc khách biết trước mà chờ đợt giảm (van Heerde, Leeflang & Wittink 2000 gọi là prepromotion dip). Cả hai trường hợp đều làm uplift đo theo tuần không đáng tin.

### 3.5 Giữ hay loại
Giữ nhóm hàng khi |t| > 1,96, giả dược có |t| < 1,96 và β < 0.

### 3.6 Uplift có khác nhau giữa các phân khúc không
Nếu phân khúc s nhạy hơn mức chung thì khi giảm giá, tỷ lệ của s trong lượng mua phải tăng. Hồi quy phần dư của tỷ lệ đó theo phần dư của Δln(P), chia cho tỷ lệ trung bình của s, ra độ lệch β_s − β. Kiểm định Wald chung cho 6 phân khúc.

### 3.7 Bảng phân khúc × ưu đãi
Với phân khúc s, nhóm hàng c, mức giảm x, đặt k = (1 − x)^β_c, là lượng mua khi có ưu đãi chia cho lượng mua khi không có:
```
uplift      = tỷ_trọng_sc · (k − 1)      mua thêm, tính theo % giỏ                              (max)
chi_phi     = tỷ_trọng_sc · x · k        tiền giảm theo % giỏ, gồm cả phần giảm trên lượng mua thêm   (min)
phu_hop     = % hộ của s mua nhóm hàng c trong 112 ngày cuối                                    (max)
chi_phi_dot = chi tiêu của s cho c trong 112 ngày cuối · 39/112 · x · k                         (USD)
```
`tỷ_trọng_sc` = tỷ trọng nhóm c trong các giỏ của s có mua c.

**Ví dụ tính tay, C04 (thịt, hải sản 20%) cho Champions:** β = −1,514 nên k = 0,8^(−1,514) = 1,402, tức là mua nhiều hơn 40,2%. Nhóm thịt, hải sản chiếm 20,7% giỏ. Uplift = 20,7% × 0,402 = 8,34% giỏ. Chi phí = 20,7% × 0,2 × 1,402 = 5,81% giỏ. Độ phù hợp = 806/824 hộ = 97,8%. Chi phí một đợt = 41.382 USD × 0,2 × 1,402 = 11.604 USD, trong đó 41.382 USD là chi tiêu của Champions cho nhóm này, quy về 39 ngày.

### 3.8 PROMETHEE I, II, III
Chạy **một lần** trên cả 6 × 14 = 84 cặp để φ cùng một thang. Hạng của ưu đãi trong phân khúc lấy theo φ. PROMETHEE III báo các ưu đãi ngang hạng 1.

### 3.9 PROMETHEE V và danh sách hộ
```
max Σ φ·z     với  Σ chi_phi_dot · z ≤ B,   mỗi phân khúc đúng 1 ưu đãi,   z ∈ {0, 1}
```
Brans & Mareschal (2005), công thức 5.25–5.27. Đây là quy hoạch tuyến tính 0–1. B do người dùng nhập.
Hộ được gửi = hộ của phân khúc đã mua nhóm hàng đó trong 112 ngày cuối, vì chi phí cũng tính trên đúng các hộ này. Mỗi hộ nhận tối đa 1 ưu đãi.

## 4. Số để đối chiếu

Từ `tham_khao_uplift.py`, bản đủ: 976 nhóm hàng nhỏ, 88.918 dòng, tuần 9–101. Máy khác có thể lệch ở chữ số thứ ba.

### 4.1 Uplift theo nhóm hàng

| Nhóm hàng | β | Sai số | t | Giả dược t | Uplift 10% | Uplift 20% (khoảng tin cậy 95%) | Giữ | Số lần giữ / 11 |
|---|---|---|---|---|---|---|---|---|
| Rau quả | −1,452 | 0,189 | −7,68 | 1,02 | 16,5% | 38,3% (27,3% đến 50,2%) | Có | 11 |
| Thịt, hải sản | −1,514 | 0,125 | −12,07 | 0,79 | 17,3% | 40,2% (32,7% đến 48,1%) | Có | 11 |
| Deli, bánh | −1,242 | 0,185 | −6,73 | −0,85 | 14,0% | 31,9% (21,7% đến 43,1%) | Có | 11 |
| Chăm sóc cá nhân | −0,829 | 0,099 | −8,40 | −1,82 | 9,1% | 20,3% (15,2% đến 25,6%) | Có | 11 |
| Đồ uống | −2,374 | 0,576 | −4,12 | **2,30** | 28,4% | 69,9% (32,0% đến 118,6%) | Không | 1 |
| Sữa trứng | −1,622 | 0,195 | −8,32 | 1,70 | 18,6% | 43,6% (31,9% đến 56,4%) | Có | 10 |
| Đông lạnh | −1,544 | 0,213 | −7,25 | −1,79 | 17,7% | 41,1% (28,6% đến 54,9%) | Có | 11 |
| Bánh kẹo, ăn vặt | −1,491 | 0,144 | −10,32 | 0,05 | 17,0% | 39,5% (30,9% đến 48,6%) | Có | 11 |
| Hàng khô khác | −0,743 | 0,077 | −9,61 | **−4,37** | 8,1% | 18,0% (14,1% đến 22,1%) | Không | 0 |

Các nhóm được giữ có |t| từ 6,7 trở lên, nên vẫn đạt nếu hiệu chỉnh Bonferroni cho 9 phép thử (ngưỡng 2,77). Sát ngưỡng giả dược (1,96): chăm sóc cá nhân (t = −1,82, giữ), đồ uống (t = 2,30, loại), sữa trứng (t = 1,70, giữ), đông lạnh (t = −1,79, giữ).

### 4.2 β khi đổi cách làm

| Cách làm | Rau quả | Thịt, hải sản | Deli, bánh | Chăm sóc cá nhân | Đồ uống | Sữa trứng | Đông lạnh | Bánh kẹo, ăn vặt | Hàng khô khác |
|---|---|---|---|---|---|---|---|---|---|
| **Bản chính** | −1,45 | −1,51 | −1,24 | −0,83 | −2,37 | −1,62 | −1,54 | −1,49 | −0,74 |
| Chỉ GB | −1,41 | −1,57 | −1,22 | −0,81 | −2,40 | −1,65 | −1,48 | −1,51 | −0,74 |
| Chỉ ET | −1,44 | −1,58 | −1,22 | −0,82 | −2,54 | −1,58 | −1,63 | −1,57 | −0,73 |
| Chỉ Lasso | −1,44 | −1,39 | −1,36 | −0,89 | −2,36 | −1,64 | −1,46 | −1,50 | −0,83 |
| Trừ trung bình nội nhóm (WG) | −1,54 | −1,79 | −1,43 | −1,17 | −1,86 | −1,33 | −1,51 | −1,31 | −0,90 |
| EconML `LinearDML` | −1,45 | −1,52 | −1,18 | −0,81 | −2,33 | −1,66 | −1,50 | −1,51 | −0,73 |
| **Không** kiểm soát trưng bày, tờ rơi | −1,62 | −2,63 | −1,58 | −0,97 | −3,02 | −2,12 | −2,28 | −2,11 | −1,07 |
| Hồi quy thẳng, có kiểm soát | −1,56 | −1,63 | −1,19 | −0,87 | −1,93 | −1,73 | −1,44 | −1,48 | −0,74 |
| Cộng 3 tuần | −1,39 | −1,50 | −1,46 | −1,05 | −1,97 | −1,78 | −1,30 | −1,45 | −0,85 |
| Cộng 5 tuần | −1,06 | −1,64 | −1,34 | −0,90 | −1,41 | −0,90 | −0,99 | −1,67 | −0,80 |
| Đo bằng số lượng | −1,26 | −1,36 | −1,28 | −0,83 | −2,13 | −1,83 | −1,46 | −1,31 | −0,64 |
| Đo bằng số hộ mua | −1,12 | −0,86 | −1,01 | −0,32 | −1,03 | −0,58 | −0,90 | −0,89 | −0,23 |
| Cắt 1% lần chi tiêu lớn nhất | −1,38 | −1,52 | −1,19 | −0,77 | −2,29 | −1,59 | −1,43 | −1,47 | −0,69 |
| Không trọng số | −1,23 | −1,37 | −0,88 | −0,58 | −0,87 | −1,54 | −1,24 | −1,34 | −0,55 |
| Trọng số 1/(a + b/n) | −1,41 | −1,43 | −1,09 | −0,68 | −1,44 | −1,65 | −1,44 | −1,47 | −0,66 |
| Trung bình β theo doanh số | −1,42 | −1,52 | −1,35 | −1,06 | −2,30 | −1,31 | −1,59 | −1,44 | −0,95 |
| Đo ở mức cả nhóm hàng | −1,62 | −1,85 | −0,54 | −0,38 | −3,06 | −1,59 | −1,58 | −0,91 | −1,77 |
| Bán ≥ 70% số tuần | −1,47 | −1,53 | −1,19 | −0,66 | −2,34 | −1,72 | −1,50 | −1,50 | −0,71 |
| Bán ≥ 95% số tuần | −1,46 | −1,47 | −1,23 | −0,86 | −2,30 | −1,56 | −1,53 | −1,52 | −0,74 |
| Nửa đầu | −1,44 | −1,61 | −1,22 | −0,81 | −2,29 | −1,80 | −1,64 | −1,57 | −0,80 |
| Nửa sau | −1,36 | −1,47 | −1,17 | −0,84 | −2,44 | −1,26 | −1,29 | −1,37 | −0,67 |
| Bỏ nhóm hàng nhỏ ảnh hưởng nhất | −1,29 | −1,47 | −1,13 | −0,78 | −1,46 | −1,42 | −1,31 | −1,45 | −0,70 |

- Không kiểm soát trưng bày và tờ rơi thì β phồng lên ở mọi nhóm. Đây là lý do phải dùng `causal_data.csv`.
- Phương sai phần dư theo từng nhóm hàng có dạng a + b/n với b từ 2,1 đến 3,2, tức là nhóm ít người mua dao động mạnh hơn hẳn. Đây là căn cứ để dùng trọng số.
- Ở các nhóm được giữ, β đổi như sau khi đổi cách làm (vẫn kiểm soát trưng bày, tờ rơi, vẫn đo bằng tiền hoặc số lượng): rau quả −1,23 đến −1,56; thịt, hải sản −1,36 đến −1,79; deli, bánh −0,88 đến −1,46; chăm sóc cá nhân −0,58 đến −1,17; sữa trứng −1,26 đến −1,83; đông lạnh −1,24 đến −1,64; bánh kẹo, ăn vặt −1,31 đến −1,57.
- **Đếm số hộ mua thay cho tiền** thì β nhỏ hơn hẳn, vì bỏ sót phần mỗi hộ mua nhiều hơn.
- **Mua trữ:** cộng tác động của 3 tuần thì không nhóm nào giảm quá 12%. Cộng 5 tuần thì giảm rõ ở rau quả (còn −1,06), sữa trứng (còn −0,90) và đông lạnh (còn −0,99), các nhóm khác không giảm.
- **Đổi qua lại giữa các món trong cùng nhóm** (gà sang bò): ưu đãi giảm giá cả nhóm hàng, còn bản chính đo ở nhóm hàng nhỏ. Đo thẳng ở mức cả nhóm hàng thì thịt, hải sản là −1,85 (sai số 0,47), sữa trứng là −1,59 (sai số 0,24), gần với bản chính. Mỗi nhóm chỉ còn 92 tuần nên sai số lớn, và các nhóm còn lại chưa kết luận được.
- Nhóm hàng nhỏ ảnh hưởng nhất của từng nhóm: rau quả: `STRAWBERRIES` (13% lượng thông tin, bỏ ra thì β −1,29); thịt, hải sản: `CHICKEN BREAST BONELESS` (13% lượng thông tin, bỏ ra thì β −1,47); deli, bánh: `COOKIES: REGULAR` (23% lượng thông tin, bỏ ra thì β −1,13); chăm sóc cá nhân: `CANDY BARS (SINGLES)(INCLUDING` (8% lượng thông tin, bỏ ra thì β −0,78); sữa trứng: `CHOCOLATE MILK` (8% lượng thông tin, bỏ ra thì β −1,42); đông lạnh: `PREMIUM PINTS` (14% lượng thông tin, bỏ ra thì β −1,31); bánh kẹo, ăn vặt: `TORTILLA/NACHO CHIPS` (9% lượng thông tin, bỏ ra thì β −1,45).
- Hai nửa thời gian: tương quan hạng của β là 0,73. EconML `LinearDML` lệch bản tự viết (chỉ GB) nhiều nhất 0,07.

### 4.3 β của từng phân khúc

| Nhóm hàng | p | Champions | Loyal | Recent | Needs Attention | At Risk | Inactive |
|---|---|---|---|---|---|---|---|
| Rau quả | 0,906 | −1,46 | −1,43 | −1,49 | −1,63 | −1,24 | −1,60 |
| Thịt, hải sản | 0,062 | −1,48 | −1,57 | −1,56 | −1,30 | **−2,02** | −0,91 |
| Deli, bánh | 0,519 | −1,34 | −1,15 | −1,18 | −0,79 | −0,98 | −0,39 |
| Chăm sóc cá nhân | 0,453 | −0,79 | −1,10 | −0,82 | −0,67 | −0,88 | −0,15 |
| Đồ uống | 0,411 | −2,41 | −2,43 | −2,18 | −2,20 | −2,03 | −2,89 |
| Sữa trứng | **< 0,001** | −1,57 | −1,62 | −1,55 | **−2,33** | −1,90 | **−2,17** |
| Đông lạnh | **0,019** | −1,45 | −1,70 | −1,41 | −2,19 | −1,77 | −2,10 |
| Bánh kẹo, ăn vặt | 0,088 | −1,50 | −1,39 | −1,68 | **−0,37** | −1,69 | −1,75 |
| Hàng khô khác | 0,523 | −0,71 | −0,73 | −0,75 | −0,90 | −0,84 | −1,17 |

Mỗi ô là β của phân khúc. In đậm là lệch khỏi mức chung ở mức 5%. Trong 7 nhóm được giữ, 5 nhóm không thấy khác biệt chung (p từ 0,06 đến 0,91). **Có khác biệt** ở sữa trứng (p < 0,001, Needs Attention và Inactive nhạy hơn mức chung); đông lạnh (p = 0,019). Bản chính vẫn dùng một β chung, vì số của từng phân khúc dao động mạnh, nhất là Needs Attention (92 hộ) và Inactive (263 hộ). Bản dùng β riêng nằm ở mục 4.6.

### 4.4 Hạng trong từng phân khúc

| Ưu đãi | Champions | Loyal | Recent | Needs Attention | At Risk | Inactive |
|---|---|---|---|---|---|---|
| C01 | 10 (+0,059) | 10 (+0,045) | 10 (+0,030) | 10 (−0,011) | 9 (−0,006) | 9 (−0,099) |
| C02 | 8 (+0,067) | 8 (+0,054) | 8 (+0,038) | 8 (−0,003) | 6 (+0,002) | 6 (−0,090) |
| C03 | 4 (+0,075) | 4 (+0,069) | 5 (+0,055) | 5 (+0,011) | 4 (+0,025) | 5 (−0,081) |
| C04 | **1 (+0,098)** | **1 (+0,095)** | **1 (+0,080)** | 2 (+0,036) | **1 (+0,052)** | 2 (−0,054) |
| C05 | 11 (+0,041) | 11 (+0,011) | 11 (−0,002) | 12 (−0,057) | 11 (−0,040) | 11 (−0,130) |
| C06 | 12 (+0,033) | 12 (+0,001) | 12 (−0,010) | 13 (−0,067) | 13 (−0,050) | 12 (−0,140) |
| C07 | 13 (−0,004) | 13 (−0,016) | 13 (−0,016) | 11 (−0,051) | 12 (−0,043) | 13 (−0,156) |
| C08 | 14 (−0,073) | 14 (−0,091) | 14 (−0,079) | 14 (−0,115) | 14 (−0,111) | 14 (−0,230) |
| C11 | 5 (+0,075) | 5 (+0,068) | 4 (+0,057) | 3 (+0,028) | 3 (+0,028) | 3 (−0,071) |
| C12 | 2 (+0,095) | 2 (+0,091) | 2 (+0,076) | **1 (+0,050)** | 2 (+0,048) | **1 (−0,051)** |
| C13 | 7 (+0,071) | 6 (+0,058) | 7 (+0,040) | 7 (−0,002) | 8 (−0,003) | 8 (−0,098) |
| C14 | 3 (+0,088) | 3 (+0,079) | 3 (+0,058) | 4 (+0,019) | 5 (+0,018) | 4 (−0,078) |
| C15 | 9 (+0,062) | 9 (+0,048) | 9 (+0,035) | 9 (−0,007) | 10 (−0,008) | 10 (−0,104) |
| C16 | 6 (+0,071) | 7 (+0,057) | 6 (+0,044) | 6 (+0,003) | 7 (+0,001) | 7 (−0,094) |

Mỗi ô là hạng (φ).

q, p: uplift p = 0,0839; chi phí p = 0,0586; độ phù hợp p = 0,7594; q xấp xỉ 0 ở cả ba tiêu chí.
Ngang hạng 1 theo PROMETHEE III: C04, C12 và C14 (Champions, Loyal); C04 và C12 (Recent, Needs Attention, At Risk, Inactive).

### 4.5 Phân bổ theo ngân sách, một đợt 39 ngày

| Ngân sách (USD) | Champions | Loyal | Recent | Needs Attention | At Risk | Inactive | Số hộ | Chi phí (USD) | Mua thêm (USD, theo giá trước ưu đãi) |
|---|---|---|---|---|---|---|---|---|---|
| 2.964 | C05 | C15 | C05 | C15 | C05 | C05 | 1.942 | 2.963 | 3.739 |
| 6.705 | C13 | C12 | C12 | C12 | C12 | C12 | 2.168 | 6.687 | 10.105 |
| 10.447 | C11 | C04 | C04 | C12 | C04 | C12 | 2.128 | 9.392 | 13.907 |
| 14.188 | C12 | C04 | C04 | C12 | C04 | C12 | 2.128 | 13.750 | 20.362 |
| 17.930 | C04 | C04 | C04 | C12 | C04 | C12 | 2.114 | 17.929 | 25.727 |

Dưới 2.964 USD thì không đủ cho mỗi phân khúc một ưu đãi. Từ 17.930 USD thì mọi phân khúc nhận được ưu đãi hạng 1.

### 4.6 Hạng 1 vững tới đâu

- **Lấy mẫu lại β 200 lần theo sai số** (Krinsky & Robb 1986): số lần đứng hạng 1, tùy phân khúc, của C12 từ 51 đến 95, C04 từ 55 đến 82, C14 từ 39 đến 57, C02 từ 4 đến 14, C16 từ 0 đến 6. Không ưu đãi nào đứng đầu quá nửa số lần ở cả 6 phân khúc. Không lần nào ưu đãi 10% đứng đầu.
- **66 bộ trọng số** (lưới bước 0,1): 6 ưu đãi khác nhau từng đứng hạng 1. Nhiều nhất là C04 từ 25 đến 30, C11 từ 10 đến 25, C15 từ 6 đến 20 bộ. Hạng 1 phụ thuộc vào trọng số người dùng chọn.
- **Các cấu hình khác**, tương quan hạng tính trong từng phân khúc rồi lấy trung bình:

| Cấu hình | Hạng 1 (số phân khúc) | Tương quan với bản chính |
|---|---|---|
| bản chính | C04 ở 4, C12 ở 2 | 1,00 |
| cửa sổ 39 ngày | C12 ở 5, C04 ở 1 | 0,96 |
| cửa sổ 56 ngày | C04 ở 3, C12 ở 3 | 0,98 |
| p nhân 0.5 | C12 ở cả 6 | 0,98 |
| p nhân 2 | C04 ở 4, C12 ở 2 | 1,00 |
| chạy riêng từng phân khúc, ngưỡng chung | C04 ở 4, C12 ở 2 | 1,00 |
| chạy riêng từng phân khúc, ngưỡng riêng | C12 ở cả 6 | 0,84 |
| beta: chi_GB | C04 ở 5, C12 ở 1 | 0,98 |
| beta: chi_ET | C04 ở cả 6 | 0,98 |
| beta: chi_LA | C12 ở cả 6 | 0,93 |
| beta: tru_trung_binh_WG | C04 ở cả 6 | 0,75 |
| beta: tong_3_tuan | C12 ở cả 6 | 0,75 |
| beta: tong_5_tuan | C04 ở cả 6 | 0,31 |
| beta: do_bang_so_ho_mua | C01 ở cả 6 | 0,03 |
| beta: do_bang_so_luong | C12 ở cả 6 | 0,92 |
| beta: trong_so_deu | C12 ở cả 6 | 0,83 |
| beta: trong_so_phuong_sai | C12 ở cả 6 | 0,96 |
| beta: trung_binh_theo_doanh_so | C04 ở cả 6 | 0,88 |
| beta: ca_nhom_hang | C04 ở cả 6 | 0,91 |
| beta: beta_khi_bo_nhom_do | C04 ở cả 6 | 0,87 |
| beta: riêng từng phân khúc | C04 ở 3, C14 ở 2, C12 ở 1 | 0,86 |
| beta: riêng từng phân khúc, tính lại q và p | C11 ở 4, C12 ở 2 | 0,48 |

Tên cấu hình `beta: ...` trùng tên cột của `uplift_do_nhay_beta.csv`.

**Đọc bảng này:** C04 hoặc C12 đứng đầu ở hầu hết cấu hình. C04 vững hơn, vì khi tính cả mua trữ (`tong_5_tuan`) thì C04 vẫn đứng đầu ở cả 6 phân khúc, còn uplift của sữa trứng giảm gần một nửa. Dòng `do_bang_so_ho_mua` là cách đo cũ, để lại chỉ để thấy đo thiếu thì hạng đổi hẳn.

## 5. Giới hạn phải ghi trong báo cáo

1. **Uplift đo từ giảm giá thẻ công khai tại cửa hàng**, còn hệ thống gửi ưu đãi riêng cho phân khúc. Coi hai loại có cùng tác động là `TAM`.
2. Double ML chỉ loại được yếu tố gây nhiễu **có trong dữ liệu** và yếu tố không đổi theo thời gian. Quảng cáo ngoài cửa hàng, giá của đối thủ thì không thấy.
3. Qua giả dược là dấu hiệu tốt, không phải bằng chứng chắc chắn (Roth 2022 nói điều này cho phép thử xu hướng trước can thiệp). Các nhóm qua sát nút: chăm sóc cá nhân (t = −1,82), sữa trứng (t = 1,70), đông lạnh (t = −1,79).
4. **Mua thêm gồm cả mua trữ.** Trung bình khoảng 1/3 mức tăng khi khuyến mãi là lấy từ các tuần khác (van Heerde, Leeflang & Wittink 2004). Uplift ở đây đo theo tuần, còn một đợt ưu đãi kéo dài 39 ngày, nên con số thật có thể thấp hơn. Dòng "Cộng 5 tuần" ở mục 4.2 là bản thận trọng.
5. **Mua thêm chưa trừ giá vốn**, nên không viết là ưu đãi làm tăng lợi nhuận. Chi tiêu gần đây đã gồm các đợt giảm giá thẻ sẵn có, và ưu đãi mới được tính cộng thêm vào đó (`TAM`).
6. Uplift theo nhóm hàng dùng chung cho 6 phân khúc. Phân khúc khác nhau ở giỏ hàng, tỷ lệ hộ mua và chi phí, nên thứ hạng gần giống nhau. Kiểm định cho thấy sữa trứng và đông lạnh có khác nhau giữa các phân khúc (mục 4.3). Đây là gợi ý để thử nghiệm, chưa đưa vào xếp hạng.
7. Chọn 10% hay 20% phụ thuộc cách cân uplift với chi phí. Người dùng đổi trọng số thì mức giảm đứng đầu có thể đổi.
8. Giá và mức giảm lấy từ các lần mua có trong dữ liệu. Tuần nào sản phẩm giảm giá mà không ai trong 2.500 hộ mua thì không thấy.
9. β đo ở nhóm hàng nhỏ, còn ưu đãi giảm giá cả nhóm hàng lớn. Phép kiểm ở mục 4.2 không thấy lệch ở thịt, hải sản và sữa trứng, nhưng sai số còn lớn.

## 6. Tài liệu

Cột cuối ghi Claude đã đọc tới đâu khi viết. **Phải mở bản gốc trước khi trích vào khóa luận.**

| Tài liệu | Dùng cho | Đã đọc |
|---|---|---|
| Chernozhukov và cộng sự (2018). Double/debiased machine learning for treatment and structural parameters. *Econometrics Journal* 21(1), C1–C68. doi:10.1111/ectj.12097 | Double ML, số phần chia, gộp bằng trung vị | Bản arXiv 1608.00060v6 đến tr. 31, qua tóm tắt tự động |
| Clarke & Polselli (2026). Double machine learning for static panel models with fixed effects. *Econometrics Journal* 29(1), 69–86. doi:10.1093/ectj/utaf011 | Dữ liệu bảng, sai phân, chia mẫu theo đơn vị | Bản arXiv 2312.08174, qua tóm tắt tự động |
| van Heerde, Leeflang & Wittink (2002). How promotions work: SCAN*PRO-based evolutionary model building. *Schmalenbach Business Review* 54, 198–220. doi:10.1007/bf03396653 | Dạng hàm, ngưỡng 10% và 25% | Qua tóm tắt tự động của toàn văn |
| van Heerde, Gupta & Wittink (2003). Is 75% of the sales promotion bump due to brand switching? No, only 33% is. *Journal of Marketing Research* 40(4), 481–491. doi:10.1509/jmkr.40.4.481.19386 | Vì sao gộp theo nhóm hàng nhỏ | Bản thảo, qua tóm tắt tự động |
| van Heerde, Leeflang & Wittink (2000). The estimation of pre- and postpromotion dips with store-level scanner data. *Journal of Marketing Research* 37(3), 383–395. doi:10.1509/jmkr.37.3.383.18782 | Mua trữ, chờ giảm giá, giá tuần trước và tuần sau | Bản thảo 1999, qua tóm tắt tự động |
| van Heerde, Leeflang & Wittink (2004). Decomposing the sales promotion bump with store data. *Marketing Science* 23(3), 317–334. doi:10.1287/mksc.1040.0061 | Khoảng 1/3 mức tăng là lấy từ tuần khác | Tóm tắt |
| Solon, Haider & Wooldridge (2015). What are we weighting for? *Journal of Human Resources* 50(2), 301–316. doi:10.3368/jhr.50.2.301 | Trọng số khi ước lượng | Bản NBER 18859, qua tóm tắt tự động |
| Athey & Imbens (2017). The state of applied econometrics: causality and policy evaluation. *Journal of Economic Perspectives* 31(2), 3–32. doi:10.1257/jep.31.2.3 | Phép thử giả dược | Mục 3.1 bản arXiv 1607.00699, qua tóm tắt tự động |
| Roth (2022). Pretest with caution. *AER: Insights* 4(3), 305–322. doi:10.1257/aeri.20210236 | Giới hạn của phép thử | Tóm tắt |
| Gutierrez & Gérardy (2017). Causal inference and uplift modelling: a review of the literature. *PMLR* 67, 1–13 | Định nghĩa uplift | Tóm tắt |
| Künzel và cộng sự (2019). Metalearners for estimating heterogeneous treatment effects using machine learning. *PNAS* 116(10), 4156–4165. doi:10.1073/pnas.1804597116 | X-learner | Tóm tắt |
| Kennedy (2023). Towards optimal doubly robust estimation of heterogeneous causal effects. *Electronic Journal of Statistics* 17(2), 3008–3049. doi:10.1214/23-EJS2157 | DR-learner | Tóm tắt |
| Langen & Huber (2023). *PLOS ONE*. doi:10.1371/journal.pone.0278937 | Tiền lệ gộp nhóm hàng và dùng Double ML | Các đoạn liên quan (có trong `references/`) |
| Baek, Ma & Mitrofanov (2025). Personalized promotions in practice. arXiv 2512.23781 | Dải 10–20%, ngân sách chung | Qua tóm tắt tự động. Bản thảo, chưa rõ đã bình duyệt; ngành trang trí nhà, bán trực tuyến |
| Krinsky & Robb (1986) | Lấy mẫu lại β theo sai số | Xem mục 11 của `ke-hoach-tuan-4.md` |
| Zhang & Breugelmans (2012). *Journal of Marketing Research*. doi:10.1509/jmr.09.0211 | Hướng mở rộng: điểm thưởng | Tóm tắt |
| Brans & Mareschal (2005); Rajković và cộng sự (2020); Podvezko & Podviezko (2010); Albert & Goldenberg (2021) | PROMETHEE, tiêu chí, ngưỡng, ngân sách | Xem mục 11 của `ke-hoach-tuan-4.md` |

Còn thiếu bài gốc cho **Qini** (thường dẫn Radcliffe 2007, Claude chưa mở được bản gốc).

## 7. Cô hỏi thì trả lời thế nào

| Cô hỏi | Trả lời ngắn |
|---|---|
| Uplift là gì? | Phần mua thêm do ưu đãi gây ra, không phải tổng lượng mua khi có ưu đãi |
| Sao đo bằng tiền, không đếm số người mua? | Khi giảm giá, không chỉ thêm người mua mà mỗi người còn mua nhiều hơn. Chi phí tính bằng tiền nên uplift cũng phải tính bằng tiền |
| Sao không so tuần giảm giá với tuần thường? | Tuần giảm giá thường kèm trưng bày và tờ rơi. So thẳng thì tính nhầm công của hai thứ đó cho giảm giá: β của thịt phồng từ −1,57 lên −2,63 |
| Double ML làm gì? | Dùng học máy đoán phần lượng mua và phần giảm giá giải thích được bằng trưng bày, tờ rơi, tuần. Phần còn lại mới dùng để tính tác động |
| Sao phải chia mẫu? | Để mô hình không dự đoán trên chính dữ liệu đã học, tránh khớp quá mức làm lệch kết quả |
| Sao phải lặp 11 lần? | Chia mẫu là ngẫu nhiên. Lấy trung vị nhiều lần chia thì kết quả không phụ thuộc một lần may rủi |
| Làm sao biết kết quả đáng tin? | Thử mức giảm của tuần sau: nó không thể làm tăng lượng mua tuần này. Nhóm hàng nào vẫn ra "tác động" thì loại |
| Sao không dùng X-learner? | X-learner tuần 3 đo việc gửi cả chiến dịch, không tách được từng ưu đãi, và xếp hộ kém hơn chọn ngẫu nhiên |
| Ưu đãi nào đứng đầu? | Với trọng số Rajković, thịt, hải sản giảm 20% (C04) đứng hạng 1 ở 4 phân khúc, sữa trứng giảm 20% (C12) ở 2 phân khúc. Ngang hạng 1 theo PROMETHEE III: C04, C12 và C14 (Champions, Loyal); C04 và C12 (Recent, Needs Attention, At Risk, Inactive) |
| Sao loại đồ uống? | Mức giảm của tuần sau vẫn "tác động" tới tuần này. Có thể khách chờ đợt giảm rồi mới mua nhiều, nên số đo theo tuần của nhóm này bị phồng |
| Giảm giá cả nhóm thịt thì khách có chỉ đổi từ gà sang bò không? | Đã đo thẳng ở mức cả nhóm hàng: thịt, hải sản là −1,85 (sai số 0,47), sữa trứng là −1,59 (sai số 0,24), gần với bản chính |
| Đây là nhân quả chưa? | Là ước lượng nhân quả với các giả định ở mục 5, vì dữ liệu không phải thí nghiệm ngẫu nhiên |
| Ngân sách bao nhiêu là đủ? | Người dùng nhập. Hệ thống chỉ báo mức thấp nhất để phân khúc nào cũng có ưu đãi và mức đủ để mọi phân khúc nhận hạng 1 |
