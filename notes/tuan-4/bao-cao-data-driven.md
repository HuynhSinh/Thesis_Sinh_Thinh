# Báo cáo chạy tự động: uplift bằng Double ML, đưa vào PROMETHEE

Bắt đầu 24/12/2026, nhánh `tuan-4-uplift` (tạo từ `tuan-4`, commit `cd4a39d`). Chưa push gì.

## 1. Tóm tắt

- **Xong đủ bước 0 đến 7**, chưa push, chưa merge. Phương pháp giữ đúng như kế hoạch.
- **Kết quả:** đo được uplift cho 7 trong 9 nhóm hàng (loại đồ uống và hàng khô khác vì trượt giả dược). Với trọng số Rajković, giảm 20% thịt, hải sản (C04) đứng hạng 1 theo PROMETHEE II ở 4 phân khúc, giảm 20% sữa trứng (C12) ở 2 phân khúc.
- **Điều cần nhớ nhất:** C04 và C12 gần như ngang nhau. PROMETHEE III coi hai ưu đãi này là ngang hạng ở cả 6 phân khúc.
- **So với kế hoạch:** 7 bảng CSV của code mới trùng với script tham khảo chạy trên máy này, và khớp mục 4 của kế hoạch. Chỉ có một câu trong kế hoạch ghi sai số (mục 4, ý 8).
- **Cần làm trước khi push:** hỏi Thịnh, vì CSV đã commit có mã và mức giảm trong bộ ưu đãi của Thịnh.

## 2. Bảng trạng thái

| Bước | Nội dung | Trạng thái | Commit | Ghi chú |
|---|---|---|---|---|
| 0 | Chuẩn bị, mốc test, bản chuẩn | xong | `9917eff` | 222 test cũ đạt. Script tham khảo ra 976 nhóm hàng nhỏ, 88.918 dòng, mọi số khớp mục 4 của kế hoạch. Chạy mất 1.361 giây |
| 1 | Bảng tuần | xong | `481861f` | 976 nhóm hàng nhỏ, 88.918 dòng sau khi lọc 85%, đúng như kế hoạch. Chạy 30 giây |
| 2 | Double ML | xong | `57c7831` | Ba CSV khớp bản chuẩn từng chữ số. Giữ 7 trong 9 nhóm hàng, đúng như kế hoạch. Chạy 1.128 giây |
| 3 | Đánh giá và PROMETHEE | xong | `eb1a508` | Ba CSV trùng bản chuẩn, tổng φ = −1e-10. Phải lưu thêm β đủ chữ số, vì đọc β từ CSV đã làm tròn thì q lệch 6e-6 |
| 4 | Độ nhạy, lệnh `run_uplift` | xong | `448f298` | CSV độ nhạy trùng bản chuẩn. Bản đủ chạy 1.201 giây, `--nhanh` 105 giây |
| 5 | Báo cáo kết quả | xong | `a6f48f8` | Đủ 12 mục. Mọi bảng số đã dò lại với CSV bằng code |
| 6 | Trang giao diện | xong | `9bb22a5` | Đã mở trên trình duyệt với số thật: đổi trọng số, phân khúc, ngân sách đều chạy, cả nền sáng và nền tối |
| 7 | Chạy lại từ đầu, hoàn thiện | xong | commit cuối của nhánh | Chạy lại bản đủ từ đầu hết 1.176 giây, không CSV nào đổi. 269 test đạt. Đã cập nhật CLAUDE.MD, cau-hoi-mo.md, tuan-4-ket-qua.md |

## 3. Kết quả

Bản đầy đủ, có nguồn và cách tính từng con số: `docs/tuan-4-uplift-ket-qua.md`.

**Uplift theo nhóm hàng** (giữ khi β âm, |t| > 1,96 và |giả dược t| < 1,96)

| Nhóm hàng | β (sai số) | Giả dược t | Mua thêm khi giảm 10% | Mua thêm khi giảm 20% | Giữ |
|---|---|---|---|---|---|
| Rau quả | −1,45 (0,19) | 1,02 | 16,5% | 38,3% | Có |
| Thịt, hải sản | −1,51 (0,13) | 0,79 | 17,3% | 40,2% | Có |
| Deli, bánh | −1,24 (0,18) | −0,85 | 14,0% | 31,9% | Có |
| Chăm sóc cá nhân | −0,83 (0,10) | −1,82 | 9,1% | 20,3% | Có |
| Đồ uống | −2,37 (0,58) | **2,30** | 28,4% | 69,9% | **Không** |
| Sữa trứng | −1,62 (0,20) | 1,70 | 18,6% | 43,6% | Có |
| Đông lạnh | −1,54 (0,21) | −1,79 | 17,7% | 41,1% | Có |
| Bánh kẹo, ăn vặt | −1,49 (0,14) | 0,05 | 17,0% | 39,5% | Có |
| Hàng khô khác | −0,74 (0,08) | **−4,37** | 8,1% | 18,0% | **Không** |

**Hạng theo PROMETHEE II**, trọng số Rajković. Trong ngoặc là φ. C04 giảm 20% thịt, hải sản; C11, C12 giảm 10%, 20% sữa trứng; C14 giảm 20% đông lạnh.

| Phân khúc | Hạng 1 | Hạng 2 | Hạng 3 | Ngang hạng 1 (PROMETHEE III) |
|---|---|---|---|---|
| Champions | C04 (+0,098) | C12 (+0,095) | C14 (+0,088) | C12, C14 |
| Loyal | C04 (+0,095) | C12 (+0,091) | C14 (+0,079) | C12, C14 |
| Recent | C04 (+0,080) | C12 (+0,076) | C14 (+0,058) | C12 |
| Needs Attention | C12 (+0,050) | C04 (+0,036) | C11 (+0,028) | C04 |
| At Risk | C04 (+0,052) | C12 (+0,048) | C11 (+0,028) | C12 |
| Inactive | C12 (−0,051) | C04 (−0,054) | C11 (−0,071) | C04 |

**Phân bổ theo ngân sách** cho một đợt 39 ngày. Năm mức chỉ để minh họa. "Mua thêm" chưa trừ giá vốn, không phải lợi nhuận.

| Ngân sách (USD) | Champions | Loyal | Recent | Needs Attention | At Risk | Inactive | Số hộ | Chi phí (USD) | Mua thêm (USD) |
|---|---|---|---|---|---|---|---|---|---|
| 2.964 | C05 | C15 | C05 | C15 | C05 | C05 | 1.942 | 2.963 | 3.739 |
| 6.705 | C13 | C12 | C12 | C12 | C12 | C12 | 2.168 | 6.687 | 10.105 |
| 10.447 | C11 | C04 | C04 | C12 | C04 | C12 | 2.128 | 9.392 | 13.907 |
| 14.188 | C12 | C04 | C04 | C12 | C04 | C12 | 2.128 | 13.750 | 20.362 |
| 17.930 | C04 | C04 | C04 | C12 | C04 | C12 | 2.114 | 17.929 | 25.727 |

## 4. Chỗ cần cẩn thận

1. **Đừng trình bày C04 như kết luận chắc chắn.** C04 và C12 chỉ chênh φ 0,003 đến 0,004 ở 5 phân khúc. Đổi mô hình học, đổi cửa sổ hoặc đổi ngưỡng p là hai ưu đãi đổi chỗ. Nên nói "hai ưu đãi ngang nhau, đều là mức giảm 20%".
2. **Hạng 1 không hơn ở mọi mặt.** Theo PROMETHEE I, ở Champions, Loyal, Recent và At Risk, hạng 1 không so sánh được với 12 hoặc 13 trong 13 ưu đãi còn lại: uplift cao hơn nhưng chi phí cũng cao hơn.
3. **10% hay 20% là do trọng số.** Trọng số chi phí lớn hơn trọng số uplift thì các ưu đãi 10% lên đầu. Rajković cho uplift 0,330 và chi phí 0,295, nằm gần ranh giới này.
4. **Với ngưỡng tạm, PROMETHEE II gần như là cộng điểm có trọng số.** q gần 0 và p bằng chênh lệch lớn nhất nên thứ hạng giống hệt cách cộng điểm. Muốn PROMETHEE cho kết quả khác thì cần ngưỡng của chuyên gia. Cô có thể hỏi chỗ này.
5. **Ba nhóm qua giả dược sát ngưỡng:** chăm sóc cá nhân (t = −1,82), đông lạnh (−1,79), sữa trứng (1,70, đạt ở 10 trong 11 lần chia mẫu). C12 thuộc nhóm sữa trứng.
6. **Mua trữ:** tính cả 5 tuần thì uplift của sữa trứng còn hơn một nửa bản chính, thịt và hải sản không giảm.
7. **Giả định lớn nhất, `TAM`:** uplift đo từ giảm giá thẻ công khai, còn hệ thống gửi ưu đãi riêng.
8. **Một chỗ khác kế hoạch.** Kế hoạch (mục 4.2) viết cộng 3 tuần thì "không nhóm nào giảm quá 12%". Bảng số của chính kế hoạch và bản chạy trên máy này đều cho đông lạnh giảm 16% (β từ −1,54 còn −1,30). Mọi con số khác khớp kế hoạch. Bản đủ chạy khoảng 20 phút trên máy này, kế hoạch ước 10 đến 12 phút.

## 5. Agent tự quyết định

Không đổi phương pháp, ngưỡng, trọng số hay cách chia mẫu.

| Quyết định | Lý do |
|---|---|
| Chạy các lần chia mẫu song song trên nhân thật của máy | Cho nhanh. Đã so: CSV trùng bản chuẩn |
| Lưu thêm bản β đủ chữ số ở `data/interim/tuan-4/` cho bước 3 | CSV làm tròn 10 chữ số. q là hiệu của hai số gần bằng nhau nên bị lệch quá mức cho phép 1e-6 |
| Thêm `src/luu_bang.py` | Đọc, ghi bảng ở một chỗ, để `--nhanh` không ghi đè bản đủ |
| Thêm `uplift_thong_so.csv` (39 ngày, 112 ngày, 30 chiến dịch) | Để trang 9 không phải viết cứng số |
| Tiêu chí có p = q thì bỏ qua | Giống cách bản cũ của tuần 4 đang làm |
| Ngân sách mặc định trên trang 9 là mức đủ cho mọi phân khúc nhận hạng 1 | Cần một số ban đầu, người dùng sửa được. `TAM` |
| Siêu tham số của ba mô hình học đưa vào `src/config.py` | Theo quy tắc tham số nằm ở `config.py`. Giá trị giữ nguyên |

## 6. Cần quyết định và cần hỏi

**Sinh quyết định**
1. Trình bày kết quả là "C04 và C12 ngang nhau", hay chỉ nêu hạng 1.
2. Khi nào push. Trước đó cần Thịnh đồng ý (xem dưới).

**Hỏi Thịnh**
1. CSV đã commit có mã ưu đãi (C01…C16), nhóm hàng và mức giảm lấy từ bộ của Thịnh, mà repo là public. Đồng ý đưa lên không? Chưa push nên vẫn sửa được.
2. Nhóm "Chăm sóc cá nhân" (Drug GM & Beauty) có cả kẹo thanh (CANDY BARS). Ghép nhóm hay đặt tên lại?
3. Cửa sổ 112 ngày lấy từ đâu? Hiện là `TAM`.

**Hỏi cô**
1. Dùng uplift của giảm giá thẻ công khai cho ưu đãi gửi riêng có chấp nhận được không, nếu ghi rõ là giả định?
2. Ai cho ý kiến chuyên gia về ngưỡng q, p và trọng số?

## 7. Test và cách chạy lại

Toàn bộ **269 test đạt**: 222 test cũ và 47 test mới của luồng uplift (chia 4 phần chạy song song thì hết khoảng 1 phút, chạy một lệnh như dưới đây thì lâu hơn).

```
.venv\Scripts\python -m pytest tests -v
.venv\Scripts\python -m src.run_uplift              # bản đủ
.venv\Scripts\python -m src.run_uplift --tu 3       # dùng lại uplift đã đo, chạy từ PROMETHEE
.venv\Scripts\python -m src.run_uplift --nhanh      # chỉ thử luồng, khoảng 2 phút
.venv\Scripts\streamlit run app/streamlit_app.py    # trang "Uplift và xếp hạng ưu đãi"
```

Đổi bộ ưu đãi: thay hai file CSV của Thịnh rồi chạy `--tu 3`. Chỉ nhận ưu đãi thuộc 9 nhóm hàng hiện có. Ưu đãi thuộc nhóm bị loại hoặc nhóm lạ thì bị bỏ qua, nên nhớ xem dòng "Giữ … nhóm hàng, … ưu đãi" ở bước 3 có đủ số ưu đãi không.

## 8. Việc còn lại

1. Hỏi Thịnh về việc đưa mã ưu đãi lên repo public, rồi mới push.
2. Mở bản gốc các bài báo trước khi trích. Phần lớn mới đọc qua tóm tắt, mức đã đọc ghi ở mục 12 của file kết quả.
3. Xin ngưỡng q, p của chuyên gia, điền vào `T4U_NGUONG_CHUYEN_GIA` trong `src/config.py`, chạy lại `--tu 3`.
4. Tìm bài gốc cho Qini (thường dẫn Radcliffe 2007).
5. Hỏi nguồn của cửa sổ 112 ngày.
