# Báo cáo chạy tự động tuần 4

Agent chạy theo `task-tu-dong.md`, đêm 22 rạng sáng 23/12/2026.

## 1. Tóm tắt

Đã xong cả 10 bước, không bước nào kẹt. Mọi số khớp mục 9 của kế hoạch và khớp `tham_khao_tuan_4.py`. Với trọng số mặc định, ưu đãi C04 (giảm 20% thịt và hải sản) đứng hạng 1 ở 5 phân khúc, còn Inactive ra P1 (nhân đôi điểm, `TAM`). Hạng 1 đổi nhiều khi đổi trọng số, nên chưa nên trình bày C04 như một kết luận chắc chắn. Tất cả đã commit trên nhánh `tuan-4`, **chưa push**. Trước khi push cần quyết định một việc về dữ liệu của Thịnh (mục 6).

## 2. Bảng trạng thái

| Bước | Trạng thái | Commit | Ghi chú |
|---|---|---|---|
| 0. Chuẩn bị | xong | `e2a0e3e` | 93 test cũ đạt. Script tham khảo khớp mục 9 |
| 1. Phân khúc | xong | `05c06ad` | 2.500 hộ, số hộ 6 phân khúc khớp mục 9 |
| 2. Ưu đãi | xong | `53ab11a` | 28 ưu đãi, đúng 7 ô vượt trần, còn 25/24/23/22/21/17 ưu đãi |
| 3. Ba tiêu chí | xong | `9b72947` | 54 dòng β, 168 dòng đánh giá, không ô trống, lệch 0 so với file tham khảo |
| 4. Xếp hạng | xong | `834b58e` | Hạng, φ, khoảng PROMETHEE III lệch 0 so với file tham khảo |
| 5. Chia ngân sách | xong | `425fd67` | 3 mức ngân sách khớp file tham khảo |
| 6. Độ nhạy | xong | `dbe8574` | Đủ 4 phần, số đếm khớp mục 9 |
| 7. Báo cáo kết quả | xong | `6bd044c` | `docs/tuan-4-ket-qua.md` |
| 8. Trang giao diện | xong | `b199907` | Đã mở thử trên trình duyệt với dữ liệu thật |
| 9. Kết thúc | xong | commit cuối | Chạy lại cả luồng từ đầu, không bảng nào thay đổi |

## 3. Kết quả

Trọng số mặc định, áp trần cho mọi loại, tắt F. Số trong ngoặc là φ.

| Phân khúc | Số hộ | Hạng 1 | Hạng 2 | Hạng 3 | Ngang hạng 1 |
|---|---|---|---|---|---|
| Champions | 824 | C04 (+0,136) | C08 (+0,065) | D6 (+0,055) | không có |
| Loyal | 480 | C04 (+0,180) | C08 (+0,067) | P1 (+0,057) | không có |
| Recent | 456 | C04 (+0,208) | P3 (+0,062) | P1 (+0,059) | không có |
| Needs Attention | 92 | C04 (+0,232) | P1 (+0,076) | C03 (+0,066) | không có |
| At Risk | 385 | C04 (+0,146) | P1 (+0,130) | P2 (+0,086) | P1 |
| Inactive | 263 | P1 (+0,161) | C10 (+0,085) | P2 (+0,072) | không có |

C03, C04: giảm 10%, 20% thịt và hải sản. C08: giảm 20% Drug GM & Beauty. C10: giảm 20% đồ uống. D6: giảm 15% cả đơn. P1, P2, P3: nhân 2, 3, 5 lần điểm (`TAM`).

Chia ngân sách, số hộ được gửi (cả bảng là `TAM`):

| Phân khúc | Ưu đãi | Hộ dùng được | B = 25% | B = 50% | B = 75% |
|---|---|---|---|---|---|
| Champions | C04 | 802 | 470 | 802 | 802 |
| Loyal | C04 | 434 | 0 | 0 | 0 |
| Recent | C04 | 386 | 0 | 0 | 340 |
| Needs Attention | C04 | 61 | 0 | 0 | 0 |
| At Risk | C04 | 265 | 0 | 141 | 265 |
| Inactive | P1 | 148 | 0 | 0 | 0 |
| Tổng | | 2.096 | 470 | 943 | 1.407 |
| B / đã dùng (USD) | | | 1.419,20 / 1.418,66 | 2.838,41 / 2.837,68 | 4.257,61 / 4.255,86 |

## 4. Chỗ cần cẩn thận

1. **5 trong 6 phân khúc ra cùng C04.** β của thịt và hải sản cao nhất ở cả 6 phân khúc (3,32 đến 3,48), nhóm này chiếm 20,7% giỏ, và chi phí mỗi ưu đãi giống nhau ở mọi phân khúc. β có thể bị đẩy lên vì thịt hay được trưng bày và đăng tờ rơi.
2. **Hạng 1 phụ thuộc trọng số.** Trong 66 bộ trọng số, P1 đứng đầu 27 đến 34 bộ tùy phân khúc, C04 chỉ 8 đến 25 bộ ở năm phân khúc đầu. Với trọng số mặc định thì hạng 1 khá vững trước sai số của β: C04 giữ hạng 1 ở 198 đến 200 trong 200 lần lấy mẫu với bốn phân khúc đầu, 179 lần với At Risk. P1 giữ 182 lần với Inactive.
3. **Thứ tự phân khúc được cấp tiền chưa đáng tin.** Tỷ số g1/g2 là 5,03 (Champions), 5,02 (At Risk), 4,99 (Recent), 4,87 (Loyal), 4,72 (Needs Attention), 2,25 (Inactive). Năm nhóm đầu chênh nhau ít hơn sai số của g1 (9,2 đến 12,3%). Không viết "Loyal không cần ưu đãi".
4. **Kết quả của Inactive yếu nhất**, vì hiệu quả của P1 là số `TAM`.

Agent phát hiện thêm khi làm:

5. **Một phần hộ được chọn có uplift tuần 3 âm hoặc bằng 0:** 229 trong 943 hộ ở mức 50%, 483 trong 1.407 hộ ở mức 75%. Kế hoạch chỉ nói xếp hộ theo uplift từ cao xuống, không loại hộ uplift âm như tuần 3. Qini tuần 3 đang âm nên cũng chưa chắc loại ra là đúng.
6. **Ngưỡng q gần bằng 0** (không quá 0,5% của p, bằng 0 ở g3), vì có nhiều ưu đãi gần giống nhau. Hàm linear gần như không có vùng "coi như ngang nhau".
7. **Hạng 1 của Inactive đổi khi chỉ thêm một ưu đãi.** Dùng trần theo cột gốc thì tập ưu đãi có thêm P3, và hạng 1 đổi từ P1 sang C10.
8. **Hartmann nói các mốc phân vị của R là chọn theo trực giác và khá tùy ý** (`The Research Behind Our New RFM Feature.pdf`, trang PDF 20). Nên viết "áp dụng khung của Hartmann".

So với file tham khảo: không số nào khác. So với chữ trong kế hoạch: φ của Inactive ghi +0,162 và +0,073 do làm tròn hai lần, số đúng là +0,161 (0,16150) và +0,072 (0,07246). Sai số của g1 code đo được là 9,2 đến 12,3%, kế hoạch ghi khoảng 9 đến 13%.

## 5. Agent tự quyết định

| Quyết định | Lý do |
|---|---|
| Tiêu chí có p = q thì đặt P = 0, giữ nguyên trọng số | Đúng chữ trong kế hoạch. File tham khảo đặt trọng số bằng 0: thứ hạng như nhau, chỉ khác thang φ. Dữ liệu hiện tại không gặp |
| Phân khúc còn đúng 1 ưu đãi: hạng 1, φ = 0. Còn 0 ưu đãi: không có trong kết quả | Để giao diện không lỗi khi tắt nhiều loại ưu đãi |
| Phân khúc còn đúng 2 ưu đãi: cả hai cùng hạng 1 | Hệ quả của cách lấy ngưỡng: với 2 ưu đãi thì q luôn bằng p. Cần ít nhất 3 ưu đãi thì xếp hạng mới có nghĩa |
| File thay số của Thịnh: chi phí mới được thay từ đầu vào, nên trần và g1 tính lại theo. Ô trống thì giữ số cũ. Nhãn căn cứ giữ nguyên | g1 của C phụ thuộc chi phí, chỉ ghi đè ô chi phí thì hai số không khớp nhau. Giữ nhãn cũ là cách thận trọng |
| Bộ ưu đãi mới chỉ nhận 8 nhóm hàng hiện có, nhóm lạ thì báo lỗi | Chưa có cách ghép sản phẩm cho nhóm khác |
| Thêm file `data/processed/ho/ho_dung_duoc.csv` (chỉ local) | Bước chia ngân sách cần biết hộ nào dùng được ưu đãi nào |
| Thanh trọng số trên trang hiện số gốc của Rajković (0,330 / 0,295 / 0,135), dòng dưới ghi số đã quy về tổng bằng 1 | Để mặc định đúng từng chữ số |
| PROMETHEE III dùng α = 0,15 và σ kiểu n − 1 của tuần 3, gắn `TAM` | Chưa có bài gốc (`notes/cau-hoi-mo.md`, Q10) |
| Viết `them_g1` dạng vector thay cho vòng lặp | Nhanh hơn, kết quả lệch 0 |

## 6. Cần quyết định và cần hỏi

**Sinh quyết định**
1. **Trước khi push:** `evaluation_table.csv` và `ranking_by_segment.csv` đã commit theo đúng task, nhưng có chứa tên ưu đãi, chi phí và cột hợp lệ lấy từ file của Thịnh, mà repo là public. Hỏi Thịnh đồng ý chưa. Chưa push nên vẫn sửa được.
2. Có loại hộ uplift ≤ 0 khi chọn từng hộ không (mục 4, điểm 5)?
3. Chuyên gia cho trọng số và ngưỡng là ai? Đây là phần ảnh hưởng nhiều nhất tới hạng 1.
4. Khi nào bỏ luồng tuần 3 và 7 trang cũ?
5. Hạn nộp có phải thứ Bảy 26/12 không?

**Hỏi Thịnh**
1. Trần chi phí có định áp cho F và P không?
2. Trần 15/12/10/8/5/3%, đơn tối thiểu 20 USD, phí giao 5 USD, giá trị điểm lấy từ đâu?
3. Có file hộ → phân khúc chưa?
4. Khi nào có hiệu quả đã tách trưng bày và tờ rơi (`causal_data.csv`)? Việc này kiểm tra trực tiếp kết quả C04.
5. Cách ghép 8 nhóm hàng (hàm `nhom_hang` trong `src/model_driven/evaluation.py`) có đúng không?

**Hỏi cô**
1. Ưu đãi không có trong dữ liệu (điểm, giao hàng) có được giữ nếu ghi rõ là giả định không?
2. Dùng ngưỡng theo Podvezko trước, hỏi chuyên gia sau, có ổn không?
3. Nhiều phân khúc cùng ra một ưu đãi thì có chấp nhận được không?

## 7. Test và cách chạy lại

222 test đạt, 0 lỗi: 93 test cũ và 129 test mới.

```
.venv\Scripts\python -m pytest tests -v
.venv\Scripts\python -m src.run_tuan4               # khoảng 1 phút
.venv\Scripts\streamlit run app/streamlit_app.py    # trang "Xếp hạng ưu đãi (tuần 4)"
```

Đã kiểm tra các file commit đêm nay: không có dữ liệu gốc, PDF hay file có `household_key`. Không sửa `src/data_driven/` và file gốc của Thịnh. Riêng hai PDF báo cáo tuần 1 trong `archive/tuan-1/` đã nằm trong repo public từ trước.

## 8. Việc còn lại, theo thứ tự ưu tiên

1. Hỏi Thịnh về việc công khai số liệu ưu đãi, rồi mới push.
2. Thịnh tách trưng bày và tờ rơi khỏi β, gửi `danh_gia_thay_the.csv` vào thư mục `offer/`, chạy lại `run_tuan4`.
3. Lấy trọng số và ngưỡng từ chuyên gia.
4. Đọc bản đầy đủ các bài mới chỉ đọc tóm tắt, nhất là Podvezko & Podviezko (2010) và Rajković và cộng sự (2020), trước khi trích vào khóa luận.
5. Tìm bài gốc PROMETHEE III để chốt α và σ.
6. Bật tiêu chí thứ 4 (uplift theo nhóm hàng) khi Thịnh có số. Cột đã để sẵn, còn phải thêm tiêu chí và trọng số vào `src/config.py`.
