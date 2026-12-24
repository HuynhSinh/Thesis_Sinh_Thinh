# Kết quả tuần 4: uplift bằng Double Machine Learning, đưa vào PROMETHEE

Nhóm: Thịnh (data-driven: uplift), Sinh (model-driven: PROMETHEE, phân bổ, giao diện) · Ngày 25/12/2026

Mọi con số lấy từ các bảng `uplift_*.csv` trong `data/processed/tuan-4/`, do lệnh `python -m src.run_uplift` sinh ra. Nhãn căn cứ: `PAPER` là có bài báo hoặc sách, `DATA` là tính từ Dunnhumby, `TAM` là chưa có căn cứ.

## 1. Tóm tắt

- **Câu hỏi:** phân khúc khách nào nên nhận ưu đãi giảm giá nào, khi ngân sách có hạn.
- **Cách làm:** đo uplift của giảm giá theo nhóm hàng bằng Double Machine Learning, đưa vào PROMETHEE cùng chi phí và độ phù hợp để xếp hạng 14 ưu đãi cho 6 phân khúc, rồi dùng PROMETHEE V chia ngân sách.
- **Kết quả:** với bộ trọng số của Rajković, giảm 20% thịt, hải sản (C04) đứng hạng 1 theo PROMETHEE II ở 4 phân khúc, giảm 20% sữa trứng (C12) ở 2 phân khúc.
- **Mức tin cậy:** 7 trong 9 nhóm hàng có uplift khác 0 và qua phép thử giả dược. C04 và C12 sát nhau: PROMETHEE III coi hai ưu đãi này là ngang hạng ở cả 6 phân khúc.
- **Chỗ yếu nhất:** uplift đo từ giảm giá thẻ công khai tại cửa hàng, còn hệ thống gửi ưu đãi riêng. Coi hai loại có cùng tác động là `TAM`.

## 2. Luồng DSS lai

```
transaction_data + causal_data ─► bảng nhóm hàng nhỏ x tuần ─► Double ML ─► uplift theo nhóm hàng   [Thịnh, data-driven]
                                                                                   │
6 phân khúc RFM + giỏ hàng ─► bảng phân khúc x ưu đãi (uplift, chi phí, độ phù hợp)◄┘               [Sinh, model-driven]
                                          │
                       PROMETHEE I, II, III (xếp hạng) ─► PROMETHEE V (chia ngân sách) ─► danh sách hộ
```

- **Phần data-driven** trả lời "giảm giá nhóm hàng này thì khách mua thêm bao nhiêu". Con số học từ dữ liệu.
- **Phần model-driven** trả lời "vậy nên chọn ưu đãi nào". Người dùng chỉnh trọng số, ngưỡng và ngân sách, mô hình tính lại ngay.
- Hai phần nối với nhau ở bảng phân khúc × ưu đãi: 6 phân khúc × 14 ưu đãi = 84 phương án.

## 3. Vì sao Double ML

| | X-learner, DR-learner (tuần 3) | Double ML (tuần 4) |
|---|---|---|
| Trả lời câu hỏi | Gửi *một chiến dịch* thì hộ này mua thêm bao nhiêu | Giảm giá *nhóm hàng này* x% thì lượng mua tăng bao nhiêu |
| Tác động | Có gửi hoặc không gửi | Mức giảm giá, là số liên tục |
| Lấp được bảng phân khúc × ưu đãi | Không, vì không tách theo từng ưu đãi | Có |
| Kết quả kiểm tra | Qini thấp hơn chọn ngẫu nhiên (bảng dưới) | Giả dược đạt ở 7 trong 9 nhóm hàng |
| Vai trò trong khóa luận | Để so sánh | Tính tiêu chí uplift cho PROMETHEE |

Qini tuần 3, `DATA`, từ `data/processed/results.csv`:

| Mô hình | Qini | Khoảng tin cậy 95% |
|---|---|---|
| X-learner | −1,39 | −1,90 đến −0,84 |
| DR-learner | −1,40 | −1,96 đến −0,82 |
| Chọn ngẫu nhiên | 0,34 | −0,07 đến 0,76 |

Nguồn: X-learner của Künzel và cộng sự (2019), DR-learner của Kennedy (2023), Double ML của Chernozhukov và cộng sự (2018). Hai cách làm trả lời hai câu hỏi khác nhau, nên bảng này không nói Double ML "chính xác hơn", chỉ nói nó đo đúng thứ PROMETHEE cần.

## 4. Con số này từ đâu ra

Lệnh viết tắt, đều chạy từ gốc repo: **L1** `python -m src.data_driven.bang_tuan` · **L2** `python -m src.data_driven.uplift_giam_gia` · **L3** `python -m src.model_driven.evaluation_uplift` rồi `python -m src.model_driven.promethee_chung` · **L4** `python -m src.model_driven.do_nhay_uplift`. Lệnh `python -m src.run_uplift` chạy lần lượt cả bốn.

| Hạng mục | Quyết định | Nhãn | Căn cứ | Tính bằng lệnh nào |
|---|---|---|---|---|
| Mức giảm | 10% và 20% | PAPER + DATA | Dưới khoảng 10% thường gần như không tăng, trên khoảng 25% tăng thêm rất ít (van Heerde và cộng sự 2002, tr. 212–213). Một nhà bán lẻ lớn ở Mỹ dùng dải 10–20% (Baek và cộng sự 2025). Ở các nhóm được giữ, 8% đến 29% số dòng có mức giảm từ 20% trở lên | L2, cột `ty_le_dong_giam_tu_20` |
| Đo cái gì | Lượng mua tính bằng tiền theo giá gốc | PAPER + DATA | Mô hình SCAN\*PRO đo lượng bán. Chỉ đếm số hộ mua thì uplift 20% của thịt, hải sản còn 21% thay vì 40% | L1, L2 |
| Nhóm hàng | 9 nhóm, theo cây ngành hàng của Dunnhumby | DATA | Gộp sản phẩm thành vài nhóm lớn có tiền lệ ở Langen & Huber (2023) | L1, hàm `evaluation.nhom_hang` |
| Mô hình | Double ML, phần dư hồi quy theo phần dư | PAPER | Chernozhukov và cộng sự (2018) | L2 |
| Dữ liệu bảng | Khử đặc điểm cố định bằng sai phân, chia mẫu theo nhóm hàng nhỏ, kết hợp nhiều mô hình học | PAPER | Clarke & Polselli (2026) | L2 |
| Số phần chia mẫu | 5 | PAPER | Chernozhukov và cộng sự (2018), Remark 3.1 | L2 |
| Lặp lại cách chia | 11 lần, lấy trung vị | PAPER, số lần `TAM` | Cùng bài, Definition 3.3 | L2, cột `so_lan_giu` |
| Ba mô hình học | HistGradientBoosting, ExtraTrees, Lasso | PAPER, siêu tham số `TAM` | Clarke & Polselli (2026). Dùng riêng từng mô hình thì β của các nhóm được giữ lệch nhiều nhất 0,12 | L2 |
| Dạng hàm | Lũy thừa theo chỉ số giá | PAPER | SCAN\*PRO, van Heerde và cộng sự (2002), tr. 203–204. Số hạng bậc hai chỉ có ý nghĩa ở chăm sóc cá nhân (t = −4,34) trong 9 nhóm | L2, cột `bac_hai_t` |
| Yếu tố gây nhiễu | Trưng bày, tờ rơi, tuần, nhóm hàng | PAPER | Có đủ trong SCAN\*PRO | L1 |
| Mua trữ | Cộng tác động của 3 tuần và 5 tuần | PAPER | van Heerde, Leeflang & Wittink (2000) | L2, cột `tong_3_tuan`, `tong_5_tuan` |
| Trọng số khi ước lượng | Số hộ mua trung bình của nhóm hàng nhỏ | PAPER | Solon, Haider & Wooldridge (2015) | L2, cột `phuong_sai_a`, `phuong_sai_b` |
| Giữ hay loại nhóm hàng | Uplift khác 0 ở mức 5% **và** qua giả dược | PAPER | Athey & Imbens (2017), mục 3.1 | L2, cột `giu` |
| Một β cho cả 6 phân khúc | Dùng chung | DATA | 5 trong 7 nhóm được giữ không thấy khác biệt giữa các phân khúc (mục 10) | L2, `uplift_khac_phan_khuc.csv` |
| Một đợt ưu đãi | 39 ngày | DATA | Trung vị độ dài của 30 chiến dịch là 38,5 ngày, làm tròn lên | L3, `uplift_thong_so.csv` |
| Cửa sổ "gần đây" | 112 ngày | TAM | Lấy theo file ưu đãi. Thử 39 và 56 ngày: tương quan hạng 0,96 và 0,98 | L3, L4 |
| Nhóm hàng nhỏ phải bán ở ≥ 85% số tuần | 85% | TAM | Thử 70% và 95%: β lệch bản chỉ dùng GB nhiều nhất 0,15 | L2, cột `tuan_70`, `tuan_95` |
| Tiêu chí và trọng số | Uplift 0,330, chi phí 0,295, độ phù hợp 0,135 | PAPER | Rajković và cộng sự (2020). Người dùng đổi được | L3 |
| Hàm ưu tiên, q, p | Type V, q = chênh nhỏ nhất, p = chênh lớn nhất | PAPER | Podvezko & Podviezko (2010). Có ý kiến chuyên gia thì thay | L3, `uplift_nguong.csv` |
| Giữ nguyên q, p khi thử độ nhạy | Tính một lần trên bảng chính | PAPER, cách áp dụng là suy luận của nhóm | q, p là mức chênh lệch theo ý người ra quyết định (Brans & Mareschal 2005, tr. 171) | L4 |
| PROMETHEE III | α = 0,15, σ tính trên n − 1 phương án | TAM | Chưa có bài gốc để đối chiếu (`notes/cau-hoi-mo.md`, Q10) | L3 |
| Chia ngân sách | PROMETHEE V, mỗi phân khúc đúng 1 ưu đãi | PAPER | Brans & Mareschal (2005), công thức 5.25–5.27 | L3 |
| Ngân sách | Người dùng nhập | PAPER | Albert & Goldenberg (2021). 5 mức trong báo cáo chỉ để minh họa | L3 |

**14 ưu đãi được xếp hạng**, là các ưu đãi giảm giá theo nhóm hàng thuộc 7 nhóm đo được uplift:

| Nhóm hàng | 10% | 20% |
|---|---|---|
| Rau quả | C01 | C02 |
| Thịt, hải sản | C03 | C04 |
| Deli, bánh | C05 | C06 |
| Chăm sóc cá nhân | C07 | C08 |
| Sữa trứng | C11 | C12 |
| Đông lạnh | C13 | C14 |
| Bánh kẹo, ăn vặt | C15 | C16 |

Không xếp hạng: C09, C10 (đồ uống, trượt giả dược); D1–D6 (giảm cả đơn, chứa cả các nhóm trượt giả dược); P1–P3 (điểm) và F1–F3 (giao hàng), vì dữ liệu không có thông tin để đo.

## 5. Công thức và ví dụ tính tay

**Mô hình.** i là nhóm hàng nhỏ, t là tuần, c là nhóm hàng lớn:

```
ln(S_it) = β_c · ln(P_it) + g(W_it) + α_i + u_it          uplift_c(x) = (1 − x)^β_c − 1
```

S là lượng mua tính bằng tiền theo giá gốc, P = 1 − mức giảm, W gồm trưng bày, tờ rơi, tuần, nhóm hàng, α_i là đặc điểm cố định của nhóm hàng nhỏ.

**Double ML:** (1) lấy sai phân theo tuần để α_i triệt tiêu; (2) dùng học máy dự đoán phần lượng mua và phần giảm giá giải thích được bằng W, luôn dự đoán trên nhóm hàng nhỏ chưa được học; (3) phần còn lại của lượng mua hồi quy theo phần còn lại của giảm giá, ra β; (4) lặp với 11 cách chia mẫu, lấy trung vị.

**Ba tiêu chí** cho phân khúc s, nhóm hàng c, mức giảm x, với k = (1 − x)^β_c:

```
uplift      = tỷ_trọng_sc · (k − 1)      mua thêm, tính theo % giỏ                                     (max)
chi_phi     = tỷ_trọng_sc · x · k        tiền giảm theo % giỏ, gồm cả phần giảm trên lượng mua thêm   (min)
phu_hop     = % hộ của s mua nhóm hàng c trong 112 ngày cuối                                          (max)
chi_phi_dot = chi tiêu của s cho c trong 112 ngày cuối · 39/112 · x · k                               (USD)
```

**PROMETHEE V:** `max Σ φ·z` với `Σ chi_phi_dot · z ≤ B`, mỗi phân khúc đúng 1 ưu đãi, z bằng 0 hoặc 1.

**Ví dụ: C04 (giảm 20% thịt, hải sản) cho Champions**

| Bước | Phép tính | Kết quả | Lấy từ |
|---|---|---|---|
| 1 | β của thịt, hải sản | −1,514 | `uplift_nhom_hang.csv` |
| 2 | k = (1 − 0,2)^(−1,514) | 1,402: mua nhiều hơn 40,2% | tính từ bước 1 |
| 3 | Tỷ trọng thịt, hải sản trong các giỏ có mua nhóm này | 20,73% | `uplift_xep_hang.csv`, cột `ty_trong` |
| 4 | Uplift = 20,73% × (1,402 − 1) | **8,34% giỏ** | bước 2 và 3 |
| 5 | Chi phí = 20,73% × 0,2 × 1,402 | **5,81% giỏ** | bước 2 và 3 |
| 6 | Độ phù hợp = 806 / 824 hộ | **97,8%** | cột `so_ho_nhan`, `so_ho` |
| 7 | Chi tiêu cho nhóm này trong 112 ngày cuối, quy về 39 ngày: 118.839 × 39 / 112 | 41.382 USD | cột `chi_tieu_dot` |
| 8 | Chi phí một đợt = 41.382 × 0,2 × 1,402 | **11.604 USD** | cột `chi_phi_dot` |
| 9 | Mua thêm một đợt = 41.382 × (1,402 − 1) | **16.638 USD** theo giá trước ưu đãi | cột `mua_them_dot` |

Bước 9 chưa trừ giá vốn nên không phải lợi nhuận. Kết quả ghi theo số đủ chữ số trong CSV, tính bằng các số đã làm tròn ở trên thì có thể lệch vài đơn vị ở chữ số cuối.

## 6. Uplift theo nhóm hàng

`DATA`. 976 nhóm hàng nhỏ, 88.918 dòng, tuần 9 đến 101.

| Nhóm hàng | β | Sai số | t | Giả dược t | Uplift 10% | Uplift 20% (khoảng tin cậy 95%) | Giữ | Số lần giữ / 11 |
|---|---|---|---|---|---|---|---|---|
| Rau quả | −1,452 | 0,189 | −7,68 | 1,02 | 16,5% | 38,3% (27,3% đến 50,2%) | Có | 11 |
| Thịt, hải sản | −1,514 | 0,125 | −12,07 | 0,79 | 17,3% | 40,2% (32,7% đến 48,1%) | Có | 11 |
| Deli, bánh | −1,242 | 0,185 | −6,73 | −0,85 | 14,0% | 31,9% (21,7% đến 43,1%) | Có | 11 |
| Chăm sóc cá nhân | −0,829 | 0,099 | −8,40 | −1,82 | 9,1% | 20,3% (15,2% đến 25,6%) | Có | 11 |
| Đồ uống | −2,374 | 0,576 | −4,12 | **2,30** | 28,4% | 69,9% (32,0% đến 118,6%) | **Không** | 1 |
| Sữa trứng | −1,622 | 0,195 | −8,32 | 1,70 | 18,6% | 43,6% (31,9% đến 56,4%) | Có | 10 |
| Đông lạnh | −1,544 | 0,213 | −7,25 | −1,79 | 17,7% | 41,1% (28,6% đến 54,9%) | Có | 11 |
| Bánh kẹo, ăn vặt | −1,491 | 0,144 | −10,32 | 0,05 | 17,0% | 39,5% (30,9% đến 48,6%) | Có | 11 |
| Hàng khô khác | −0,743 | 0,077 | −9,61 | **−4,37** | 8,1% | 18,0% (14,1% đến 22,1%) | **Không** | 0 |

**Giả dược** là đưa mức giảm giá của *tuần sau* vào mô hình. Giảm giá chưa xảy ra thì không thể làm tăng lượng mua tuần này, nên hệ số phải gần 0 (|t| < 1,96).

**Vì sao loại hai nhóm**
- *Đồ uống:* t = 2,30, vượt ngưỡng. Có thể khách chờ đợt giảm rồi mới mua nhiều, nên số đo theo tuần bị phồng. Khoảng tin cậy cũng rất rộng, và riêng nước ngọt đóng thùng 12 đến 18 lon chiếm 40% lượng thông tin của cả nhóm.
- *Hàng khô khác:* t = −4,37, vượt xa ngưỡng. Vẫn còn yếu tố gây nhiễu mà mô hình chưa tách được.

**Qua sát ngưỡng:** chăm sóc cá nhân (t = −1,82), đông lạnh (t = −1,79), sữa trứng (t = 1,70). Sữa trứng cũng là nhóm duy nhất trong 7 nhóm được giữ mà không đạt ở cả 11 lần chia mẫu.

## 7. Xếp hạng ưu đãi

PROMETHEE chạy **một lần** trên cả 84 cặp nên φ của mọi phân khúc cùng một thang. Hạng của ưu đãi trong phân khúc lấy theo φ. Số trong ngoặc là φ.

| Phân khúc | Số hộ | Hạng 1 | Hạng 2 | Hạng 3 | Ngang hạng 1 (PROMETHEE III) |
|---|---|---|---|---|---|
| Champions | 824 | **C04** (+0,098) | C12 (+0,095) | C14 (+0,088) | C12, C14 |
| Loyal | 480 | **C04** (+0,095) | C12 (+0,091) | C14 (+0,079) | C12, C14 |
| Recent | 456 | **C04** (+0,080) | C12 (+0,076) | C14 (+0,058) | C12 |
| Needs Attention | 92 | **C12** (+0,050) | C04 (+0,036) | C11 (+0,028) | C04 |
| At Risk | 385 | **C04** (+0,052) | C12 (+0,048) | C11 (+0,028) | C12 |
| Inactive | 263 | **C12** (−0,051) | C04 (−0,054) | C11 (−0,071) | C04 |

C04 giảm 20% thịt, hải sản. C11 và C12 giảm 10% và 20% sữa trứng. C14 giảm 20% đông lạnh. Hạng đủ của 14 ưu đãi nằm trong `uplift_xep_hang.csv` và trên trang "Uplift và xếp hạng ưu đãi".

q, p đang dùng: uplift p = 0,0839; chi phí p = 0,0586; độ phù hợp p = 0,7594; q xấp xỉ 0 ở cả ba tiêu chí.

**Đọc bảng này**
- **C04 và C12 gần như ngang nhau.** Ở 5 phân khúc φ chỉ chênh 0,003 đến 0,004, riêng Needs Attention chênh 0,014.
- **PROMETHEE I:** ở Champions, Loyal, Recent và At Risk, hạng 1 không so sánh được với 12 hoặc 13 trong 13 ưu đãi còn lại. Lý do: C04 có uplift cao nhưng chi phí cũng cao. Đứng hạng 1 theo PROMETHEE II ở đây là kết quả của việc cân đánh đổi theo trọng số, không phải hơn ở mọi mặt.
- **φ của Inactive âm** ở mọi ưu đãi, vì ít hộ trong phân khúc này còn mua hàng gần đây. PROMETHEE V vẫn chọn một ưu đãi cho Inactive vì mỗi phân khúc phải có đúng 1.
- **Sáu phân khúc ra thứ hạng gần giống nhau,** vì uplift dùng chung, chỉ khác giỏ hàng, tỷ lệ hộ mua và chi phí.
- **q gần 0 và p bằng chênh lệch lớn nhất** thì không cặp nào vượt p, hàm linear thành đường thẳng gần như trên cả khoảng. Khi đó φ gần như trùng với tổng có trọng số của ba tiêu chí sau khi đưa về cùng thang: lệch nhiều nhất 0,00013 và thứ hạng giống hệt. PROMETHEE chỉ cho kết quả khác cách cộng điểm thông thường khi có ngưỡng q, p của chuyên gia. PROMETHEE I và III vẫn cho thêm thông tin về cặp không so sánh được và cặp ngang nhau.

## 8. Phân bổ theo ngân sách

Một đợt 39 ngày. **Năm mức dưới đây chỉ để minh họa**, chia đều từ mức thấp nhất đến mức mọi phân khúc nhận ưu đãi hạng 1. Khi dùng thật, người dùng nhập ngân sách trên giao diện.

| Ngân sách (USD) | Champions | Loyal | Recent | Needs Attention | At Risk | Inactive | Số hộ | Chi phí (USD) | Mua thêm (USD) |
|---|---|---|---|---|---|---|---|---|---|
| 2.964 | C05 | C15 | C05 | C15 | C05 | C05 | 1.942 | 2.963 | 3.739 |
| 6.705 | C13 | C12 | C12 | C12 | C12 | C12 | 2.168 | 6.687 | 10.105 |
| 10.447 | C11 | C04 | C04 | C12 | C04 | C12 | 2.128 | 9.392 | 13.907 |
| 14.188 | C12 | C04 | C04 | C12 | C04 | C12 | 2.128 | 13.750 | 20.362 |
| 17.930 | C04 | C04 | C04 | C12 | C04 | C12 | 2.114 | 17.929 | 25.727 |

- Dưới 2.964 USD thì không đủ cho mỗi phân khúc một ưu đãi. Từ 17.930 USD thì mọi phân khúc nhận ưu đãi hạng 1.
- "Mua thêm" tính theo giá trước ưu đãi, **chưa trừ giá vốn**, không đọc là lợi nhuận.
- Hộ được gửi là hộ đã mua nhóm hàng đó trong 112 ngày cuối, vì chi phí cũng tính trên đúng các hộ này. Mỗi hộ nhận tối đa 1 ưu đãi.
- Mức hai (6.705 USD) đã đạt tổng φ 0,285, mức cao nhất (17.930 USD) đạt 0,324. Phần ngân sách thêm chủ yếu để đổi ưu đãi của Champions và ba phân khúc khác sang C04.

## 9. Hạng 1 vững tới đâu

### 9.1 β theo cách làm khác

| Cách làm | Rau quả | Thịt, hải sản | Deli, bánh | Chăm sóc cá nhân | Đồ uống | Sữa trứng | Đông lạnh | Bánh kẹo, ăn vặt | Hàng khô khác |
|---|---|---|---|---|---|---|---|---|---|
| **Bản chính** | −1,45 | −1,51 | −1,24 | −0,83 | −2,37 | −1,62 | −1,54 | −1,49 | −0,74 |
| Chỉ HistGradientBoosting (GB) | −1,41 | −1,57 | −1,22 | −0,81 | −2,40 | −1,65 | −1,48 | −1,51 | −0,74 |
| Chỉ ExtraTrees | −1,44 | −1,58 | −1,22 | −0,82 | −2,54 | −1,58 | −1,63 | −1,57 | −0,73 |
| Chỉ Lasso | −1,44 | −1,39 | −1,36 | −0,89 | −2,36 | −1,64 | −1,46 | −1,50 | −0,83 |
| EconML `LinearDML` | −1,45 | −1,52 | −1,18 | −0,81 | −2,33 | −1,66 | −1,50 | −1,51 | −0,73 |
| Trừ trung bình thay cho sai phân | −1,54 | −1,79 | −1,43 | −1,17 | −1,86 | −1,33 | −1,51 | −1,31 | −0,90 |
| **Không** kiểm soát trưng bày, tờ rơi | −1,62 | −2,63 | −1,58 | −0,97 | −3,02 | −2,12 | −2,28 | −2,11 | −1,07 |
| Cộng 3 tuần (mua trữ) | −1,39 | −1,50 | −1,46 | −1,05 | −1,97 | −1,78 | −1,30 | −1,45 | −0,85 |
| Cộng 5 tuần (mua trữ) | −1,06 | −1,64 | −1,34 | −0,90 | −1,41 | −0,90 | −0,99 | −1,67 | −0,80 |
| Đo bằng số lượng | −1,26 | −1,36 | −1,28 | −0,83 | −2,13 | −1,83 | −1,46 | −1,31 | −0,64 |
| Đo bằng số hộ mua | −1,12 | −0,86 | −1,01 | −0,32 | −1,03 | −0,58 | −0,90 | −0,89 | −0,23 |
| Không trọng số | −1,23 | −1,37 | −0,88 | −0,58 | −0,87 | −1,54 | −1,24 | −1,34 | −0,55 |
| Đo ở mức cả nhóm hàng | −1,62 | −1,85 | −0,54 | −0,38 | −3,06 | −1,59 | −1,58 | −0,91 | −1,77 |
| Nửa đầu thời gian | −1,44 | −1,61 | −1,22 | −0,81 | −2,29 | −1,80 | −1,64 | −1,57 | −0,80 |
| Nửa sau thời gian | −1,36 | −1,47 | −1,17 | −0,84 | −2,44 | −1,26 | −1,29 | −1,37 | −0,67 |

Bảng đủ nằm trong `uplift_do_nhay_beta.csv`.

- **Không kiểm soát trưng bày và tờ rơi thì β phồng lên ở mọi nhóm**, nhiều nhất là thịt, hải sản (từ −1,57 lên −2,63, cùng dùng GB). Đây là lý do phải dùng `causal_data.csv`. Bản cũ của tuần 4 (`docs/tuan-4-ket-qua.md`) chưa kiểm soát hai yếu tố này.
- **Mua trữ:** cộng 3 tuần thì đông lạnh giảm 16%, rau quả 4%, các nhóm được giữ khác không giảm quá 3%. Cộng 5 tuần thì giảm rõ ở sữa trứng (còn 56% bản chính), đông lạnh (64%) và rau quả (73%). Thịt, hải sản không giảm.
- **EconML** cho β lệch code tự viết nhiều nhất 0,07, tức là phần tự cài đặt khớp với thư viện.
- **Hai nửa thời gian** cho tương quan hạng của β là 0,73.

### 9.2 Lấy mẫu lại β 200 lần theo sai số

Số lần đứng hạng 1. `PAPER` cho cách làm (Krinsky & Robb 1986), số lần là `TAM`.

| Ưu đãi | Champions | Loyal | Recent | Needs Attention | At Risk | Inactive |
|---|---|---|---|---|---|---|
| C04, thịt, hải sản 20% | 71 | 70 | 81 | 55 | 82 | 61 |
| C12, sữa trứng 20% | 51 | 60 | 64 | 95 | 73 | 83 |
| C14, đông lạnh 20% | 57 | 56 | 46 | 43 | 39 | 41 |
| C02, rau quả 20% | 14 | 9 | 5 | 4 | 5 | 12 |
| C16, bánh kẹo, ăn vặt 20% | 6 | 4 | 3 | 2 | 0 | 2 |
| C06, deli, bánh 20% | 1 | 1 | 1 | 1 | 1 | 1 |

Không ưu đãi nào đứng đầu quá nửa số lần ở phân khúc nào. Không lần nào ưu đãi 10% đứng đầu.

### 9.3 Đổi trọng số, 66 bộ

| Ưu đãi | Champions | Loyal | Recent | Needs Attention | At Risk | Inactive |
|---|---|---|---|---|---|---|
| C04, thịt, hải sản 20% | 30 | 30 | 30 | 25 | 29 | 27 |
| C11, sữa trứng 10% | 10 | 15 | 20 | 25 | 23 | 24 |
| C15, bánh kẹo, ăn vặt 10% | 20 | 15 | 10 | 6 | 6 | 6 |
| C12, sữa trứng 20% | 5 | 5 | 5 | 10 | 4 | 7 |
| C07, chăm sóc cá nhân 10% | 1 | 1 | 1 | 0 | 3 | 1 |
| C08, chăm sóc cá nhân 20% | 0 | 0 | 0 | 0 | 1 | 1 |

Trong 66 bộ này, cứ trọng số chi phí lớn hơn trọng số uplift thì ưu đãi 10% đứng đầu, nhỏ hơn thì ưu đãi 20% đứng đầu, ở cả 6 phân khúc. Hai trọng số bằng nhau thì có cả hai. Bộ Rajković (uplift 0,330, chi phí 0,295) nằm sát ranh giới này, nên **chọn 10% hay 20% là do trọng số quyết định, không phải do dữ liệu**.

### 9.4 Đổi cấu hình

Tương quan hạng Spearman với bản chính, tính trong từng phân khúc rồi lấy trung bình.

| Cấu hình | Hạng 1 (số phân khúc) | Tương quan |
|---|---|---|
| Bản chính | C04 ở 4, C12 ở 2 | 1,00 |
| Cửa sổ 39 ngày | C12 ở 5, C04 ở 1 | 0,96 |
| Cửa sổ 56 ngày | C04 ở 3, C12 ở 3 | 0,98 |
| p nhân 0,5 | C12 ở cả 6 | 0,98 |
| p nhân 2 | C04 ở 4, C12 ở 2 | 1,00 |
| Chạy riêng từng phân khúc, ngưỡng chung | C04 ở 4, C12 ở 2 | 1,00 |
| Chạy riêng từng phân khúc, ngưỡng riêng | C12 ở cả 6 | 0,84 |
| β chỉ GB | C04 ở 5, C12 ở 1 | 0,98 |
| β chỉ ExtraTrees | C04 ở cả 6 | 0,98 |
| β chỉ Lasso | C12 ở cả 6 | 0,93 |
| β trừ trung bình thay cho sai phân | C04 ở cả 6 | 0,75 |
| β cộng 3 tuần | C12 ở cả 6 | 0,75 |
| β cộng 5 tuần | C04 ở cả 6 | 0,31 |
| β đo bằng số lượng | C12 ở cả 6 | 0,92 |
| β đo bằng số hộ mua | C01 ở cả 6 | 0,03 |
| β không trọng số | C12 ở cả 6 | 0,83 |
| β trọng số theo phương sai | C12 ở cả 6 | 0,96 |
| β trung bình theo doanh số | C04 ở cả 6 | 0,88 |
| β đo ở mức cả nhóm hàng | C04 ở cả 6 | 0,91 |
| β bỏ nhóm hàng nhỏ ảnh hưởng nhất | C04 ở cả 6 | 0,87 |
| β riêng từng phân khúc | C04 ở 3, C14 ở 2, C12 ở 1 | 0,86 |
| β riêng từng phân khúc, tính lại q và p | C11 ở 4, C12 ở 2 | 0,48 |

### 9.5 Kết luận về độ vững

- **Vững:** với trọng số Rajković, hạng 1 thuộc về C04 hoặc C12 ở hầu hết cấu hình, và là ưu đãi 20% ở mọi cấu hình trừ hai dòng: đo bằng số hộ mua (C01), và β riêng từng phân khúc có tính lại q, p (C11).
- **Không vững:** chọn C04 hay C12. Đổi mô hình học, đổi cửa sổ hoặc đổi p là hai ưu đãi đổi chỗ. Nên trình bày là "hai ưu đãi ngang nhau", không trình bày C04 như kết luận chắc chắn.
- **C04 có thêm một điểm tựa:** khi tính cả mua trữ 5 tuần, uplift của thịt, hải sản không giảm và C04 vẫn đứng đầu ở cả 6 phân khúc, còn uplift của sữa trứng giảm gần một nửa.
- **Phụ thuộc trọng số:** 6 ưu đãi khác nhau từng đứng hạng 1 khi đổi trọng số. Đây là lý do trọng số phải để người dùng nhập và cần ý kiến chuyên gia.

## 10. Uplift có khác nhau giữa các phân khúc không

`DATA`, từ `uplift_khac_phan_khuc.csv`. Mỗi ô là β của phân khúc. In đậm là lệch khỏi mức chung ở mức 5%. Cột p là kiểm định chung cho cả 6 phân khúc.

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

- 5 trong 7 nhóm được giữ **không thấy** khác biệt giữa các phân khúc (p từ 0,06 đến 0,91). Không thấy khác biệt chưa có nghĩa là bằng nhau: thịt, hải sản (p = 0,062) ở sát ngưỡng.
- **Có khác biệt** ở sữa trứng (Needs Attention và Inactive nhạy hơn mức chung) và đông lạnh.
- Bản chính vẫn dùng một β chung, vì số của từng phân khúc dao động mạnh, nhất là Needs Attention (92 hộ) và Inactive (263 hộ). Dùng β riêng thì hạng 1 là C04 ở 3 phân khúc, C14 ở 2, C12 ở 1.

## 11. Giới hạn

1. **Uplift đo từ giảm giá thẻ công khai tại cửa hàng**, còn hệ thống gửi ưu đãi riêng cho phân khúc. Coi hai loại có cùng tác động là `TAM`.
2. Double ML chỉ loại được yếu tố gây nhiễu **có trong dữ liệu** và yếu tố không đổi theo thời gian. Quảng cáo ngoài cửa hàng, giá của đối thủ thì không thấy.
3. Qua giả dược là dấu hiệu tốt, không phải bằng chứng chắc chắn (Roth 2022 nói điều này cho phép thử xu hướng trước can thiệp). Các nhóm qua sát ngưỡng: chăm sóc cá nhân (t = −1,82), đông lạnh (t = −1,79), sữa trứng (t = 1,70).
4. **Mua thêm gồm cả mua trữ.** Trung bình khoảng 1/3 mức tăng khi khuyến mãi là lấy từ các tuần khác (van Heerde, Leeflang & Wittink 2004). Uplift ở đây đo theo tuần, còn một đợt ưu đãi kéo dài 39 ngày, nên con số thật có thể thấp hơn. Dòng "Cộng 5 tuần" ở mục 9.1 là bản thận trọng.
5. **Mua thêm chưa trừ giá vốn**, nên không nói được gì về lợi nhuận. Chi tiêu gần đây đã gồm các đợt giảm giá thẻ sẵn có, và ưu đãi mới được tính cộng thêm vào đó (`TAM`).
6. Uplift theo nhóm hàng dùng chung cho 6 phân khúc, nên thứ hạng gần giống nhau. Sữa trứng và đông lạnh có khác nhau giữa các phân khúc (mục 10). Đây là gợi ý để thử nghiệm, chưa đưa vào xếp hạng.
7. Chọn 10% hay 20% phụ thuộc cách cân uplift với chi phí. Trọng số chi phí vượt trọng số uplift thì mức giảm đứng đầu đổi từ 20% sang 10% (mục 9.3).
8. Giá và mức giảm lấy từ các lần mua có trong dữ liệu. Tuần nào sản phẩm giảm giá mà không ai trong 2.500 hộ mua thì không thấy.
9. β đo ở nhóm hàng nhỏ, còn ưu đãi giảm giá cả nhóm hàng lớn, nên có thể gồm cả phần khách chỉ đổi từ món này sang món kia. Đo thẳng ở mức cả nhóm hàng thì thịt, hải sản là −1,85 (sai số 0,47) và sữa trứng là −1,59 (sai số 0,24), không thấy lệch, nhưng sai số còn lớn.

## 12. Tài liệu tham khảo

Cột cuối ghi Claude đã đọc tới đâu khi viết kế hoạch. **Phải mở bản gốc trước khi trích vào khóa luận.**

| Tài liệu | Dùng cho | Đã đọc |
|---|---|---|
| Albert & Goldenberg (2021) | Ngân sách do người dùng nhập | Xem mục 11 của `notes/tuan-4/ke-hoach-tuan-4.md` |
| Athey & Imbens (2017). The state of applied econometrics: causality and policy evaluation. *Journal of Economic Perspectives* 31(2), 3–32. doi:10.1257/jep.31.2.3 | Phép thử giả dược | Mục 3.1 bản arXiv 1607.00699, qua tóm tắt tự động |
| Baek, Ma & Mitrofanov (2025). Personalized promotions in practice. arXiv 2512.23781 | Dải 10–20% | Qua tóm tắt tự động. Bản thảo, chưa rõ đã bình duyệt; ngành trang trí nhà, bán trực tuyến |
| Brans & Mareschal (2005), `promethee.pdf` | PROMETHEE I, II, V | Xem mục 11 của `notes/tuan-4/ke-hoach-tuan-4.md` |
| Chernozhukov và cộng sự (2018). Double/debiased machine learning for treatment and structural parameters. *Econometrics Journal* 21(1), C1–C68. doi:10.1111/ectj.12097 | Double ML, số phần chia, gộp bằng trung vị | Bản arXiv 1608.00060v6 đến tr. 31, qua tóm tắt tự động |
| Clarke & Polselli (2026). Double machine learning for static panel models with fixed effects. *Econometrics Journal* 29(1), 69–86. doi:10.1093/ectj/utaf011 | Dữ liệu bảng, sai phân, chia mẫu theo đơn vị | Bản arXiv 2312.08174, qua tóm tắt tự động |
| Gutierrez & Gérardy (2017). Causal inference and uplift modelling: a review of the literature. *PMLR* 67, 1–13 | Định nghĩa uplift | Tóm tắt |
| Kennedy (2023). Towards optimal doubly robust estimation of heterogeneous causal effects. *Electronic Journal of Statistics* 17(2), 3008–3049. doi:10.1214/23-EJS2157 | DR-learner | Tóm tắt |
| Krinsky & Robb (1986) | Lấy mẫu lại β theo sai số | Xem mục 11 của `notes/tuan-4/ke-hoach-tuan-4.md` |
| Künzel và cộng sự (2019). Metalearners for estimating heterogeneous treatment effects using machine learning. *PNAS* 116(10), 4156–4165. doi:10.1073/pnas.1804597116 | X-learner | Tóm tắt |
| Langen & Huber (2023). *PLOS ONE*. doi:10.1371/journal.pone.0278937 | Tiền lệ gộp nhóm hàng và dùng Double ML | Các đoạn liên quan (có trong `references/`) |
| Podvezko & Podviezko (2010) | Hàm ưu tiên, ngưỡng q, p | Xem mục 11 của `notes/tuan-4/ke-hoach-tuan-4.md` |
| Rajković và cộng sự (2020) | Tiêu chí, trọng số | Xem mục 11 của `notes/tuan-4/ke-hoach-tuan-4.md` |
| Roth (2022). Pretest with caution. *AER: Insights* 4(3), 305–322. doi:10.1257/aeri.20210236 | Giới hạn của phép thử | Tóm tắt |
| Solon, Haider & Wooldridge (2015). What are we weighting for? *Journal of Human Resources* 50(2), 301–316. doi:10.3368/jhr.50.2.301 | Trọng số khi ước lượng | Bản NBER 18859, qua tóm tắt tự động |
| van Heerde, Leeflang & Wittink (2000). The estimation of pre- and postpromotion dips with store-level scanner data. *Journal of Marketing Research* 37(3), 383–395. doi:10.1509/jmkr.37.3.383.18782 | Mua trữ, giá tuần trước và tuần sau | Bản thảo 1999, qua tóm tắt tự động |
| van Heerde, Leeflang & Wittink (2002). How promotions work: SCAN\*PRO-based evolutionary model building. *Schmalenbach Business Review* 54, 198–220. doi:10.1007/bf03396653 | Dạng hàm, ngưỡng 10% và 25% | Qua tóm tắt tự động của toàn văn |
| van Heerde, Gupta & Wittink (2003). Is 75% of the sales promotion bump due to brand switching? No, only 33% is. *Journal of Marketing Research* 40(4), 481–491. doi:10.1509/jmkr.40.4.481.19386 | Vì sao gộp theo nhóm hàng nhỏ | Bản thảo, qua tóm tắt tự động |
| van Heerde, Leeflang & Wittink (2004). Decomposing the sales promotion bump with store data. *Marketing Science* 23(3), 317–334. doi:10.1287/mksc.1040.0061 | Khoảng 1/3 mức tăng là lấy từ tuần khác | Tóm tắt |

Còn thiếu bài gốc cho **Qini** (thường dẫn Radcliffe 2007, chưa mở được bản gốc).
