# Kết quả tuần 4: xếp hạng ưu đãi cho từng phân khúc khách hàng

> **Bản cũ.** Hiệu quả trong file này chưa tách tác động của trưng bày và tờ rơi. Bản đang dùng: [tuan-4-uplift-ket-qua.md](tuan-4-uplift-ket-qua.md).

Nhóm: Sinh (model-driven), Thịnh (data-driven) · Ngày 23/12/2026

Mọi con số trong file này lấy từ các bảng trong `data/processed/tuan-4/`, do lệnh `python -m src.run_tuan4` sinh ra. Mỗi số có một nhãn căn cứ:

- `PAPER`: có bài báo, sách hoặc tài liệu cô giao đỡ trực tiếp.
- `DATA`: tính ra từ dữ liệu Dunnhumby.
- `TAM`: chưa có căn cứ đủ mạnh, sẽ thay khi có nguồn hoặc ý kiến chuyên gia.

## 1. Tóm tắt

- **Câu hỏi:** khách nào nên nhận ưu đãi nào.
- **Cách làm:** chia 2.500 hộ thành 6 phân khúc RFM, dùng PROMETHEE II xếp hạng 28 ưu đãi trong từng phân khúc, rồi dùng quy hoạch tuyến tính chia ngân sách.
- **Kết quả:** với trọng số mặc định, ưu đãi C04 (giảm 20% thịt và hải sản) đứng đầu ở 5 phân khúc. Riêng Inactive là P1 (nhân đôi điểm thưởng), kết quả này còn `TAM`.
- **Mức tin cậy:** hạng 1 khá vững trước sai số của ước lượng, nhưng **phụ thuộc nhiều vào trọng số**. Thứ tự phân khúc nào được cấp tiền trước thì chưa đáng tin.

## 2. Dữ liệu

| Nguồn | Dùng để | Ghi chú |
|---|---|---|
| Dunnhumby "The Complete Journey" | Phân khúc, hiệu quả, độ phù hợp | 2.500 hộ, 711 ngày |
| Bộ 28 ưu đãi của Thịnh | Phương án, chi phí, trần chi phí | Dùng tạm, `TAM`. Thay hai file CSV là chạy được, không sửa code |

28 ưu đãi gồm 4 loại:

| Loại | Mã | Nội dung | Trạng thái |
|---|---|---|---|
| Giảm cả đơn | D1–D6 | 3, 5, 8, 10, 12, 15%, đơn từ 20 USD | Bật |
| Giảm theo nhóm hàng | C01–C16 | 10% và 20% cho 8 nhóm hàng, đơn từ 20 USD | Bật |
| Nhân điểm | P1–P3 | 2, 3, 5 lần điểm | Bật, `TAM` |
| Miễn phí giao hàng | F1–F3 | Đơn từ 20, 35, 70 USD | Tắt, vì dữ liệu không có thông tin giao hàng |

Mỗi phân khúc có một trần chi phí (15, 12, 10, 8, 5, 3% giỏ hàng, `TAM`). File gốc không áp trần cho F và P nên có 7 ô vượt trần vẫn ghi là hợp lệ. Nhóm áp trần cho mọi loại, vì vậy số ưu đãi được xét khác nhau giữa các phân khúc.

## 3. Phương pháp

### 3.1 Bảng căn cứ

| Hạng mục | Quyết định | Nhãn | Căn cứ |
|---|---|---|---|
| Chấm điểm RFM | Điểm 1–3 cho mỗi biến, tra bảng 27 tổ hợp ra 6 nhóm | PAPER | Hartmann (2023), tài liệu cô giao. Dẫn kèm Miglautsch (2000) |
| Số phân khúc | 6 | PAPER | Áp dụng khung 6 nhóm của Hartmann (2023). Akbarpour và cộng sự (2025) cũng chia 6 nhóm |
| Phương án | Ưu đãi, xếp hạng riêng trong từng phân khúc | PAPER | Ajripour (2020) dùng PROMETHEE II xếp hạng 11 hình thức khuyến mãi |
| Bộ ưu đãi | 28 ưu đãi của Thịnh, dùng tạm | TAM | `offers.csv` |
| Tiêu chí | Hiệu quả, chi phí, độ phù hợp với khách | PAPER | Rajković và cộng sự (2020), f1, f2, f3 |
| Cách tính từng tiêu chí | Mục 3.3 | DATA + TAM | Rajković không cho công thức, nhóm tự cụ thể hóa |
| Hàm ưu tiên | Type V (linear, có q và p) cho cả 3 tiêu chí | PAPER | Podvezko & Podviezko (2010) |
| Ngưỡng q, p | Chênh lệch nhỏ nhất và lớn nhất giữa các ưu đãi | PAPER | Podvezko & Podviezko (2010). Thay bằng ý kiến chuyên gia khi có |
| Trọng số mặc định | 0,434 / 0,388 / 0,178 | PAPER | Trọng số 0,330 / 0,295 / 0,135 của Rajković và cộng sự (2020), chuẩn hóa lại cho 3 tiêu chí |
| Trọng số khi dùng | Người dùng chỉnh trên giao diện | PAPER | Brans & Mareschal (2005) |
| Ước lượng β | Poisson có hiệu ứng cố định, dạng có điều kiện | PAPER | Hausman, Hall & Griliches (1984) |
| Chia ngân sách | Quy hoạch tuyến tính, mỗi hộ tối đa 1 ưu đãi | PAPER | Albert & Goldenberg (2021) |
| Mức ngân sách | 25%, 50%, 75% tổng chi phí | TAM | Chỉ là kịch bản |
| Mốc kỹ thuật | Cửa sổ 112 ngày, sản phẩm bán ở ≥ 85% số tuần, mức giảm ≤ 45%, mỗi hộ dùng ưu đãi 1 lần | TAM | 112 ngày lấy theo điều kiện trong file của Thịnh, còn lại nhóm tự chọn |

Bỏ hai tiêu chí f4 (tương quan với đối thủ) và f5 (nhân lực) của Rajković vì Dunnhumby không có dữ liệu. Tiêu chí thứ tư, uplift theo nhóm hàng (Langen & Huber, 2023), đã để sẵn chỗ nhưng đang tắt.

### 3.2 Phân khúc

R là số ngày từ lần mua cuối, F là số lần mua, M là tổng chi tiêu.

| Biến | 1 điểm | 2 điểm | 3 điểm | Cách lấy mốc |
|---|---|---|---|---|
| R (ngày) | trên 50,89 | 8,15 đến 50,89 | đến 8,15 | Phân vị 50 và 95 của khoảng cách trung bình giữa hai lần mua |
| F (lần) | đến 49 | 50 đến 115 | trên 115 | Phân vị 33 và 66 |
| M (USD) | đến 1.274,55 | đến 3.270,24 | trên 3.270,24 | Phân vị 33 và 66 |

Cách lấy mốc theo `The Research Behind Our New RFM Feature.pdf`, trang PDF 10 (F), 11 (M) và 20 (R). Chính tác giả nói các mốc phân vị của R là chọn theo trực giác và khá tùy ý (trang PDF 20). Vì vậy nhóm viết là "áp dụng khung của Hartmann", không nói đây là cách chia tốt nhất.

### 3.3 Ba tiêu chí

| Tiêu chí | Hướng | Cách tính |
|---|---|---|
| g1, hiệu quả | càng lớn càng tốt | Mức tăng mua ước tính, % giỏ hàng |
| g2, chi phí | càng nhỏ càng tốt | `cost_pct_of_basket` trong file ưu đãi, % giỏ hàng |
| g3, độ phù hợp | càng lớn càng tốt | % hộ của phân khúc dùng được ưu đãi trong 112 ngày cuối |

g1 tính qua hai bước. Bước một ước lượng độ dốc β cho từng phân khúc s và nhóm hàng c:

```
E[n_it] = exp(α_i + β_sc · x_it)
n_it = số hộ thuộc s mua sản phẩm i trong tuần t,   x_it = mức giảm giá của sản phẩm i trong tuần t
```

Bước hai đổi β ra g1:

| Loại | g1 | Nhãn |
|---|---|---|
| C, giảm x cho nhóm c | `sh_c · (exp(β_sc · x) − 1)`, `sh_c` là tỷ trọng nhóm c trong giỏ | DATA |
| D, giảm x cả đơn | `Σ_c w_sc · (exp(β_sc · x) − 1)`, `w_sc` là tỷ trọng chi tiêu của s cho nhóm c | DATA + TAM |
| P, nhân m lần điểm | Như D, với `x = (m − 1) · 1%` | TAM |

### 3.4 PROMETHEE và chia ngân sách

- **PROMETHEE II** cho thứ hạng đầy đủ theo φ. **PROMETHEE I** chỉ ra các cặp không so sánh được. **PROMETHEE III** chỉ ra các ưu đãi ngang nhau. Công thức φ+, φ−, φ theo `promethee.pdf`, tr. 170–175.
- PROMETHEE III dùng α = 0,15 và σ tính trên n − 1 phương án còn lại. Phần này là `TAM`, vì nhóm chưa có bài gốc để đối chiếu.
- **Không so φ giữa hai phân khúc**, vì mỗi phân khúc là một lần chạy với tập ưu đãi và ngưỡng riêng.

Chia ngân sách: mỗi phân khúc chỉ gửi ưu đãi hạng 1. Gọi y_s là số hộ của phân khúc s được gửi:

```
max   Σ_s e_s · y_s          e_s = g1_s · giỏ_s
s.t.  Σ_s c_s · y_s ≤ B      c_s = g2_s · giỏ_s
      0 ≤ y_s ≤ số hộ dùng được ưu đãi
```

Hàm mục tiêu không dùng tổng φ như PROMETHEE V, vì φ khác thang giữa các phân khúc nên cộng lại không có nghĩa.

## 4. Kết quả

### 4.1 Sáu phân khúc

Nhãn: cách chia `PAPER`, số liệu `DATA`.

| Phân khúc | Số hộ | % hộ | % doanh thu | R trung vị (ngày) | F trung vị (lần) | M trung vị (USD) |
|---|---|---|---|---|---|---|
| Champions | 824 | 33,0 | 64,3 | 2,0 | 168 | 5.257,93 |
| Loyal | 480 | 19,2 | 15,2 | 5,0 | 89 | 2.166,70 |
| Recent | 456 | 18,2 | 11,2 | 9,0 | 51 | 1.571,38 |
| Needs Attention | 92 | 3,7 | 2,6 | 20,5 | 68 | 1.177,89 |
| At Risk | 385 | 15,4 | 4,7 | 22,0 | 31 | 786,99 |
| Inactive | 263 | 10,5 | 2,0 | 104,0 | 20 | 434,77 |

### 4.2 Xếp hạng ưu đãi

Số trong ngoặc là φ. C03 và C04 giảm 10% và 20% thịt, hải sản. C06 giảm 20% deli và bánh. C08 giảm 20% Drug GM & Beauty. C09 và C10 giảm 10% và 20% đồ uống. D4 và D6 giảm 10% và 15% cả đơn. P1, P2, P3 nhân 2, 3, 5 lần điểm (`TAM`).

| Phân khúc | Số ưu đãi | Hạng 1 | Hạng 2 | Hạng 3 | Hạng 4 | Hạng 5 | Ngang hạng 1 (PROMETHEE III) |
|---|---|---|---|---|---|---|---|
| Champions | 25 | **C04** (+0,136) | C08 (+0,065) | D6 (+0,055) | P1 (+0,039) | P2 (+0,037) | không có |
| Loyal | 24 | **C04** (+0,180) | C08 (+0,067) | P1 (+0,057) | P3 (+0,056) | P2 (+0,056) | không có |
| Recent | 23 | **C04** (+0,208) | P3 (+0,062) | P1 (+0,059) | P2 (+0,059) | D4 (+0,049) | không có |
| Needs Attention | 22 | **C04** (+0,232) | P1 (+0,076) | C03 (+0,066) | P2 (+0,064) | P3 (+0,043) | không có |
| At Risk | 21 | **C04** (+0,146) | P1 (+0,130) | P2 (+0,086) | C03 (+0,054) | C06 (+0,029) | P1 |
| Inactive | 17 | **P1** (+0,161) | C10 (+0,085) | P2 (+0,072) | C03 (+0,066) | C09 (+0,060) | không có |

Ba hạng đầu và điểm từng tiêu chí (g3 đều là `DATA`):

| Phân khúc | Ưu đãi | g1 (%) | Nhãn g1 | g2 (%) | Nhãn g2 | g3 (%) | φ+ | φ− | φ |
|---|---|---|---|---|---|---|---|---|---|
| Champions | 1. C04 | 20,8 | DATA | 4,14 | DATA | 97,3 | 0,234 | 0,098 | +0,136 |
| Champions | 2. C08 | 12,5 | DATA | 4,10 | DATA | 98,8 | 0,148 | 0,083 | +0,065 |
| Champions | 3. D6 | 31,7 | DATA+TAM | 15,00 | DATA | 99,3 | 0,380 | 0,325 | +0,055 |
| Loyal | 1. C04 | 20,1 | DATA | 4,14 | DATA | 90,4 | 0,273 | 0,093 | +0,180 |
| Loyal | 2. C08 | 12,4 | DATA | 4,10 | DATA | 93,1 | 0,165 | 0,098 | +0,067 |
| Loyal | 3. P1 | 1,9 | TAM | 1,00 | TAM | 100,0 | 0,164 | 0,107 | +0,057 |
| Recent | 1. C04 | 20,6 | DATA | 4,14 | DATA | 84,6 | 0,320 | 0,112 | +0,208 |
| Recent | 2. P3 | 8,3 | TAM | 4,00 | TAM | 100,0 | 0,175 | 0,112 | +0,062 |
| Recent | 3. P1 | 2,0 | TAM | 1,00 | TAM | 100,0 | 0,175 | 0,116 | +0,059 |
| Needs Attention | 1. C04 | 19,5 | DATA | 4,14 | DATA | 66,3 | 0,363 | 0,131 | +0,232 |
| Needs Attention | 2. P1 | 1,8 | TAM | 1,00 | TAM | 88,0 | 0,180 | 0,104 | +0,076 |
| Needs Attention | 3. C03 | 8,2 | DATA | 2,07 | DATA | 66,3 | 0,137 | 0,071 | +0,066 |
| At Risk | 1. C04 | 20,8 | DATA | 4,14 | DATA | 68,8 | 0,359 | 0,213 | +0,146 |
| At Risk | 2. P1 | 2,2 | TAM | 1,00 | TAM | 98,2 | 0,239 | 0,109 | +0,130 |
| At Risk | 3. P2 | 4,4 | TAM | 2,00 | TAM | 98,2 | 0,183 | 0,097 | +0,086 |
| Inactive | 1. P1 | 2,3 | TAM | 1,00 | TAM | 56,3 | 0,296 | 0,134 | +0,161 |
| Inactive | 2. C10 | 12,1 | DATA | 2,99 | DATA | 29,3 | 0,329 | 0,244 | +0,085 |
| Inactive | 3. P2 | 4,6 | TAM | 2,00 | TAM | 56,3 | 0,206 | 0,134 | +0,072 |

PROMETHEE I, các cặp không so sánh được trong 5 hạng đầu:

| Phân khúc | Cặp không so sánh được |
|---|---|
| Champions | C04–C08, C04–D6, C04–P2, C08–D6, D6–P1, D6–P2, P1–P2 |
| Loyal | C04–P2, C08–P2, P1–P3, P1–P2, P3–P2 |
| Recent | C04–P2, C04–D4, P3–P1, P3–P2, P3–D4, P1–P2, P1–D4, P2–D4 |
| Needs Attention | C04–P1, C04–C03, C04–P2, C04–P3, P1–C03, P1–P2, C03–P2, C03–P3, P2–P3 |
| At Risk | C04–P1, C04–P2, C04–C03, C04–C06, P1–P2, P1–C03, P2–C03, C03–C06 |
| Inactive | P1–C10, P1–P2, P1–C03, P1–C09, C10–P2, C10–C03, C10–C09, P2–C03, P2–C09, C03–C09 |

Hai ưu đãi không so sánh được khi một bên hơn ở φ+ còn bên kia hơn ở φ−. Ví dụ ở Champions, D6 thắng nhiều ưu đãi khác nhờ hiệu quả cao, nhưng cũng thua nhiều vì chi phí cao. PROMETHEE II vẫn xếp được thứ tự cho các cặp này, nhưng người dùng nên biết đó là lựa chọn đánh đổi.

### 4.3 Vì sao 5 phân khúc cùng ra một ưu đãi

- β của thịt và hải sản cao nhất ở cả 6 phân khúc, từ 3,32 đến 3,48 (`DATA`). Các nhóm hàng còn lại từ 0,83 đến 3,34.
- Thịt và hải sản chiếm 20,7% giá trị giỏ hàng có nhóm này, cao nhất trong 8 nhóm (suy từ file của Thịnh).
- Chi phí của mỗi ưu đãi giống nhau ở cả 6 phân khúc. Khác biệt giữa các phân khúc chỉ đến từ g1, g3 và trần chi phí.

Ở Inactive, chỉ 25,5% hộ dùng được C04 và chi phí 4,14% vượt trần 3%, nên C04 không được xét.

### 4.4 Chia ngân sách

Cả bảng là `TAM`: mức ngân sách là kịch bản, và giả định mỗi hộ dùng ưu đãi 1 lần. Ba cột cuối là số hộ được gửi.

| Phân khúc | Ưu đãi | g1/g2 | Hộ dùng được | B = 25% | B = 50% | B = 75% |
|---|---|---|---|---|---|---|
| Champions | C04 | 5,03 | 802 | 470 | 802 | 802 |
| Loyal | C04 | 4,87 | 434 | 0 | 0 | 0 |
| Recent | C04 | 4,99 | 386 | 0 | 0 | 340 |
| Needs Attention | C04 | 4,72 | 61 | 0 | 0 | 0 |
| At Risk | C04 | 5,02 | 265 | 0 | 141 | 265 |
| Inactive | P1 | 2,25 | 148 | 0 | 0 | 0 |
| **Tổng số hộ** | | | 2.096 | 470 | 943 | 1.407 |
| Ngân sách B (USD) | | | | 1.419,20 | 2.838,41 | 4.257,61 |
| Đã dùng (USD) | | | | 1.418,66 | 2.837,68 | 4.255,86 |

Với một ràng buộc ngân sách và mỗi phân khúc một ưu đãi, bài toán này cấp tiền lần lượt theo tỷ số g1/g2 từ cao xuống. Năm phân khúc đầu có tỷ số gần bằng nhau (4,72 đến 5,03). **Không nên đọc bảng này là "Loyal không cần ưu đãi"**, xem mục 5.

Trong mỗi phân khúc, hệ thống chọn các hộ có uplift tuần 3 cao nhất. Cách chọn này là `TAM` vì chỉ số Qini của tuần 3 đang âm.

## 5. Độ nhạy

**Trọng số ảnh hưởng nhiều nhất.** Thử 66 bộ trọng số (bước 0,1), số bộ mà mỗi ưu đãi đứng hạng 1:

| Phân khúc | Số bộ đứng hạng 1 |
|---|---|
| Champions | P1 27, D6 26, C04 8, C15 3, P3 3, P2 1 |
| Loyal | P1 27, D5 19, C04 12, P3 6, C15 3, P2 1 |
| Recent | P1 28, D4 16, C04 14, P3 6, C15 3, P2 1 |
| Needs Attention | P1 28, C04 25, P3 8, C15 3, D3 2, C11 1, P2 1 |
| At Risk | P1 34, C04 20, P3 8, C15 4, C05 1, P2 1 |
| Inactive | P1 34, C10 20, P2 7, C15 5, C03 1 |

Tổng một dòng có thể lớn hơn 66 vì có bộ trọng số cho hai ưu đãi cùng hạng 1. C04 không phải ưu đãi đứng đầu nhiều nhất ở phân khúc nào. Nó đứng đầu khi hiệu quả và chi phí cùng có trọng số đáng kể, như bộ mặc định.

**Đổi cấu hình** (bật F, tắt P, dùng trần gốc, đổi mốc 85% số tuần thành 70% hoặc 50%): năm phân khúc đầu vẫn là C04 ở mọi cấu hình. Chỉ Inactive đổi:

| Cấu hình | Hạng 1 của Inactive |
|---|---|
| Mặc định, bật F, mốc 70%, mốc 50% | P1 (`TAM`) |
| Tắt P | C10 |
| Dùng trần theo cột gốc | C10 |
| Dùng trần theo cột gốc và bật F | P3 (`TAM`) |

Ở dòng thứ ba, tập ưu đãi chỉ thêm P3 nhưng hạng 1 đổi từ P1 sang C10. Giải thích của nhóm (suy luận, chưa có tài liệu): φ của mỗi ưu đãi tính bằng cách so với tất cả ưu đãi còn lại, và ngưỡng q, p cũng lấy theo tập ưu đãi. Vì vậy thêm hay bớt một ưu đãi có thể làm đổi thứ tự của các ưu đãi khác.

**Sai số của β.** Lấy mẫu β 200 lần quanh giá trị ước lượng (cách của Krinsky & Robb, 1986):

| Phân khúc | Số lần đứng hạng 1 (trên 200) | Sai số tương đối của g1 (%) | Số lần được cấp tiền đầu tiên (trên 200) |
|---|---|---|---|
| Champions | C04 198, C08 2 | 10,1 | 41 |
| Loyal | C04 200 | 10,9 | 30 |
| Recent | C04 200 | 9,2 | 40 |
| Needs Attention | C04 200 | 12,3 | 25 |
| At Risk | C04 179, C06 16, P1 5 | 12,3 | 63 |
| Inactive | P1 182, C03 8, C07 5, C06 4, C02 1 | 4,5 | 1 |

- Hạng 1 khá vững trước sai số thống kê của β.
- Thứ tự cấp tiền thì không: tỷ số g1/g2 của năm phân khúc đầu chênh nhau ít hơn sai số của g1, nên phân khúc được cấp tiền đầu tiên đổi liên tục.
- Phép thử này chỉ tính sai số thống kê. Nó không tính việc β có thể bị lệch do trưng bày và tờ rơi.
- Sai số 4,5% của Inactive không có nghĩa là số này chắc hơn. Phần không chắc nhất của P1 là giả định 1 điểm = 0,01 USD (`TAM`), không nằm trong phép thử.

## 6. Giới hạn

1. **g1 là tương quan, chưa phải nhân quả.** Tuần giảm giá thường đi kèm trưng bày và tờ rơi, nên β có thể bị đẩy lên. Điều này đáng lo nhất với thịt và hải sản, tức là với C04. Thịnh có thể tách phần này bằng `causal_data.csv`.
2. **g1 chỉ dùng để xếp hạng, không đọc là "% doanh thu tăng thật".** g1 đo ở mức sản phẩm nên gồm cả khách đổi nhãn hàng.
3. **Dạng hàm mũ là đơn giản hóa.** van Heerde, Leeflang & Wittink (2001) cho thấy đường cong linh hoạt tốt hơn, có thể có ngưỡng và bão hòa. Các bài về ngưỡng cũng trái chiều: Gupta & Cooper (1992) thấy có, bản lặp lại của Kukar-Kinney & Carlson (2015) thấy không.
4. **Quy đổi điểm thưởng ngang giá trị tiền là `TAM`.** Zhang & Breugelmans (2012) thấy khách thích điểm hơn, còn số liệu của Wei & Xiao (2013) nghiêng về giảm giá. Vì vậy kết quả của Inactive là yếu nhất.
5. **Hạng 1 phụ thuộc trọng số.** Bộ mặc định lấy từ một nghiên cứu khác, cần chuyên gia xác nhận cho bài toán này.
6. **Thứ tự phân khúc khi chia ngân sách chưa đáng tin**, như mục 5 đã nêu.
7. **Ngưỡng q gần bằng 0.** Với 17 đến 25 ưu đãi, chênh lệch nhỏ nhất giữa hai ưu đãi rất nhỏ: q không quá 0,5% của p, và bằng 0 ở g3. Hàm linear vì vậy gần như không có vùng "coi như ngang nhau". Ngưỡng của chuyên gia có thể làm thứ hạng đổi.
8. **Tập ưu đãi, trần chi phí, đơn tối thiểu và giá trị điểm** đều chưa có nguồn (`TAM`).

## 7. Câu hỏi còn mở

**Hỏi cô**
1. Ưu đãi không có trong dữ liệu (điểm, giao hàng) có được giữ nếu ghi rõ là giả định không?
2. Dùng ngưỡng theo Podvezko trước, hỏi chuyên gia sau, có ổn không?
3. Nếu nhiều phân khúc cùng ra một ưu đãi thì có chấp nhận được không?

**Hỏi Thịnh**
1. Trần chi phí có định áp cho F và P không?
2. Trần 15/12/10/8/5/3%, đơn tối thiểu 20 USD, phí giao 5 USD và giá trị điểm lấy từ đâu?
3. Có file hộ → phân khúc chưa?
4. Khi nào có hiệu quả theo từng ưu đãi, đã tách trưng bày và tờ rơi?
5. Cách ghép sản phẩm vào 8 nhóm hàng (hàm `nhom_hang` trong `src/model_driven/evaluation.py`) có đúng với cách Thịnh chia không?

## 8. Tài liệu tham khảo

Cột cuối ghi mức đã đọc. Tài liệu chưa đọc toàn văn thì **phải đọc bản đầy đủ trước khi trích vào khóa luận**.

| Tài liệu | Dùng cho | Đã đọc |
|---|---|---|
| Brans & Mareschal (2005). PROMETHEE Methods. *Multiple Criteria Decision Analysis: State of the Art Surveys*, ch. 5 | PROMETHEE I, II, hàm ưu tiên, trọng số | Các đoạn liên quan |
| Podvezko & Podviezko (2010). *Technological and Economic Development of Economy* 16(1), 143–158 | Type V, ngưỡng q và p | Tóm tắt nội dung |
| Rajković và cộng sự (2020). *Annals of the Faculty of Economics in Subotica* 56(43), 153–169 | Tiêu chí và trọng số | Tóm tắt nội dung |
| Ajripour (2020). Kỷ yếu, University of Szeged | PROMETHEE II xếp hạng khuyến mãi | Trích đoạn |
| Hartmann (2023). The Research Behind Our New RFM Feature. Klaviyo Engineering | 6 phân khúc | Toàn văn |
| Miglautsch (2000). *Journal of Database Marketing* 8(1), 67–72 | Chấm điểm RFM | Toàn văn |
| Akbarpour và cộng sự (2025). *Advances in Industrial Engineering* 59(2), 343–358 | Tiền lệ 6 nhóm từ RFM | Tóm tắt nội dung |
| Langen & Huber (2023). *PLOS ONE* | Uplift theo nhóm hàng | Các đoạn liên quan |
| Albert & Goldenberg (2021). E-Commerce Promotions Personalization via Online Multiple-Choice Knapsack with Uplift Modeling | Chia ngân sách | Các đoạn liên quan |
| Hausman, Hall & Griliches (1984). *Econometrica* 52(4), 909–938 | Poisson có hiệu ứng cố định cho β | Tóm tắt |
| Krinsky & Robb (1986). *Review of Economics and Statistics* 68(4), 715–719 | Lấy mẫu theo sai số của tham số | Tóm tắt |
| van Heerde, Leeflang & Wittink (2001). *Journal of Marketing Research* 38, 197–215 | Quan hệ mức giảm và doanh số | Tóm tắt |
| Gupta & Cooper (1992). *Journal of Consumer Research* 19(3), 401–411 | Ngưỡng khuyến mãi | Tóm tắt |
| Kukar-Kinney & Carlson (2015). *IJRM* 32(4), 442–444 | Kết quả trái chiều về ngưỡng | Tóm tắt |
| Zhang & Breugelmans (2012). *Journal of Marketing Research* 49(1), 50–65 | Điểm thưởng so với giảm giá | Bài giới thiệu của trường |
| Wei & Xiao (2013). Are points like money? *Marketing Letters* | Quy đổi điểm và giảm giá | Tóm tắt nội dung |
