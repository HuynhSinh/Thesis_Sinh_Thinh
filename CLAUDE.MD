# Khóa luận: DSS phân bổ ưu đãi khách hàng

"Xây dựng hệ thống hỗ trợ ra quyết định phân bổ ưu đãi khách hàng dựa trên học máy nhân quả và phương pháp vượt trội đa tiêu chí"

- Nhóm: **Sinh** (model-driven, phân bổ, giao diện), **Thịnh** (data-driven: ưu đãi, uplift). Chia việc thì ghi rõ tên.
- Bài toán: có một tập khách hàng và một tập ưu đãi, **khách nào nên nhận ưu đãi nào**.
- Dữ liệu: Dunnhumby "The Complete Journey". Hệ thống là web app.

## Đang làm: tuần 4

Kế hoạch: `notes/tuan-4/ke-hoach-data-driven.md`. **Đọc file này trước khi viết code.** File này thay mục 2 (bộ ưu đãi, cách đo hiệu quả, ngân sách) và mục 5 của `ke-hoach-tuan-4.md`.

Luồng uplift (đang dùng): Double ML đo uplift của giảm giá theo nhóm hàng → bảng phân khúc × ưu đãi (uplift, chi phí, độ phù hợp) → PROMETHEE I, II, III chạy **một lần** trên mọi cặp phân khúc × ưu đãi → PROMETHEE V chia ngân sách, mỗi phân khúc đúng 1 ưu đãi.

| Đã chốt | Nội dung |
|---|---|
| Phân khúc | 6 nhóm theo Hartmann (Klaviyo, 2023), tài liệu cô giao |
| Phương án | Ưu đãi, không phải từng hộ |
| Ưu đãi | 14 ưu đãi giảm giá theo nhóm hàng (C01–C08, C11–C16) trong bộ của Thịnh: 7 nhóm đo được uplift × 10%, 20%. Thay hai file CSV là chạy, không sửa code |
| Tiêu chí | Uplift, chi phí, độ phù hợp (Rajković và cộng sự, 2020) |
| Uplift | Double ML (Chernozhukov và cộng sự, 2018), một β cho mỗi nhóm hàng. Loại nhóm trượt giả dược. **Phương pháp đã khóa** |
| Trọng số | Người dùng nhập. Mặc định theo Rajković |
| Hàm ưu tiên | Linear. Ngưỡng tạm theo Podvezko & Podviezko (2010), thay bằng ý kiến chuyên gia khi có (`T4U_NGUONG_CHUYEN_GIA`). Thử độ nhạy thì giữ nguyên q, p |
| Ngân sách | Người dùng nhập, cho một đợt 39 ngày |

**Cô không chấp nhận, không dùng lại:** dữ liệu X5, KMeans 10 nhóm, gói 5k/10k/20k, 5 hạng RFM.

**Trong repo có ba luồng.** Luồng uplift tuần 4 là luồng đang dùng: chạy bằng `src/run_uplift.py`, tham số `T4U_*` trong `src/config.py`, trang số 9 của app, test `tests/test_uplift_*.py`. Bản cũ của tuần 4 (hiệu quả là tương quan, 28 ưu đãi, PROMETHEE chạy riêng từng phân khúc) vẫn giữ và chạy được: `src/run_tuan4.py`, tham số `T4_*`, trang số 8, test `tests/test_tuan4_*.py`. Luồng uplift dùng lại 6 phân khúc và các tham số `T4_*` của bản này. Luồng tuần 3 (5 hạng, S = R + F + 3M, gói 0,5/1/2 USD, PROMETHEE trên từng hộ) vẫn giữ nguyên và chạy được, gồm `src/run_all.py`, trang 1 đến 7 và thanh bên. Không lấy phương pháp tuần 3 làm căn cứ. Chỉ xóa khi Sinh yêu cầu. Bản cũ của tuần 4 còn dùng uplift từng hộ của tuần 3 (`data/processed/ho/hh_uplift.csv`) để chọn hộ trong mỗi phân khúc.

## Yêu cầu của cô

- Dùng PROMETHEE I, II, III. Quy hoạch tuyến tính là bắt buộc.
- Không giả định công thức hay kiến thức: mọi lựa chọn cần paper hoặc lý thuyết. Chưa có thì ghi rõ.
- Nêu cụ thể cách dùng PROMETHEE trên giao diện, kiểu dữ liệu, và lý do chọn kiến trúc web.

## Quy tắc làm việc

- Trả lời bằng tiếng Việt, giữ thuật ngữ tiếng Anh khi cần.
- Gắn nhãn căn cứ cho mọi con số: `PAPER`, `DATA`, `TAM` (nghĩa của từng nhãn ở mục 0 của kế hoạch).
- Trích nguồn dạng `(tên file, tr. X)`. Không bịa nguồn hay số trang. Tách rõ phần lấy từ tài liệu và phần suy luận.
- Phép tính PROMETHEE phải chạy bằng code, không tính nhẩm.
- Đường dẫn lấy từ `src/paths.py`, tham số lấy từ `src/config.py`.
- **Repo public.** Không commit dữ liệu gốc, file của Thịnh, PDF, hay file có `household_key`. Không dùng `git add -A`. Chỉ push khi được yêu cầu.
- Không sửa `features.py`, `run.py` trong `src/data_driven/` (phần của Thịnh).

## Đọc gì, ở đâu

| Cần | Đọc |
|---|---|
| Kế hoạch và công thức luồng uplift | `notes/tuan-4/ke-hoach-data-driven.md` |
| Kết quả luồng uplift | `docs/tuan-4-uplift-ket-qua.md` |
| Việc còn lại, câu hỏi của luồng uplift | `notes/tuan-4/bao-cao-data-driven.md` |
| Bản cũ của tuần 4: kế hoạch, kết quả, báo cáo chạy tự động | `notes/tuan-4/ke-hoach-tuan-4.md`, `docs/tuan-4-ket-qua.md`, `notes/tuan-4/bao-cao-tu-dong.md` |
| Lý thuyết PROMETHEE | `notes/promethee.md` |
| Causal ML, uplift | `notes/causal-ml-uplift.md` |
| DSS, kiến trúc web | `notes/dss-hybrid.md` |
| Câu hỏi chưa có lời đáp | `notes/cau-hoi-mo.md` |
| Thay đổi phần A chờ Thịnh xem | `notes/thay-doi-phan-A-tuan-3.md` |
| Tìm trang trong tài liệu gốc | `references/INDEX.md`, rồi mới mở `references/md/` |
| Cách chạy luồng tuần 3 | `README.md`, `docs/luong_he_thong.md` |

**Không đọc `archive/`** trừ khi được yêu cầu. Trong đó là bản cũ của tuần 1, 2, 3.
Không đọc nguyên file lớn: `references/md/2022_iDSS.md`, `references/md/Algorithms for Decision Making.md`, và mọi CSV trong `data/raw/`.

## Thư mục

```
src/dunnhumby.py       Đọc Dunnhumby, đã đổi các cột giảm giá sang số dương
src/config.py          Mọi tham số
src/paths.py           Mọi đường dẫn
src/luu_bang.py        Ghi, đọc bảng của luồng uplift
src/run_uplift.py      Chạy cả luồng uplift
src/run_tuan4.py       Chạy bản cũ của tuần 4
src/data_driven/       [Thịnh] features.py, run.py của tuần 3. Luồng uplift:
  bang_tuan.py           Bảng nhóm hàng nhỏ × tuần, có trưng bày và tờ rơi (causal_data.csv)
  uplift_giam_gia.py     Double ML, giả dược, độ nhạy của β
src/model_driven/      [Sinh] promethee.py dùng chung cho mọi luồng. Luồng uplift:
  evaluation_uplift.py   Ba tiêu chí và chi phí một đợt cho mỗi cặp phân khúc × ưu đãi
  promethee_chung.py     PROMETHEE I, II, III chạy chung, PROMETHEE V, danh sách hộ
  do_nhay_uplift.py      Độ nhạy của ưu đãi hạng 1
 Bản cũ của tuần 4, theo thứ tự chạy (luồng uplift dùng lại segments_rfm6, eligibility, evaluation.nhom_hang):
  segments_rfm6.py       6 phân khúc RFM
  eligibility.py         Đọc, kiểm tra bộ ưu đãi, áp trần
  evaluation.py          Ba tiêu chí. Có chỗ thay số của Thịnh (danh_gia_thay_the.csv)
  rank_by_segment.py     PROMETHEE I, II, III trong từng phân khúc
  allocate_lp.py         Quy hoạch tuyến tính chia ngân sách
  sensitivity_segment.py Độ nhạy của ưu đãi hạng 1
app/                   [Sinh] Streamlit. Không đặt tên thư mục con là "pages"
tests/                 pytest
data/raw/dunnhumby/                  8 CSV gốc, không commit
data/interim/dunnhumby_thinh/        File của Thịnh, không commit. offer/ là bộ ưu đãi tuần 4
data/processed/                      CSV tổng hợp, có commit. tuan-4/ là bảng của tuần 4
data/processed/ho/, .../app/         Có household_key, không commit
```

## Lệnh

```
.venv\Scripts\python -m pytest tests -v
.venv\Scripts\python -m src.run_uplift              # luồng uplift, bản đủ. Thêm --tu 3 để chạy từ bước 3
.venv\Scripts\python -m src.run_uplift --nhanh      # chỉ để thử luồng, ghi vào data/interim/tuan-4/nhanh/
.venv\Scripts\python -m src.run_tuan4               # bản cũ của tuần 4, khoảng 1 phút. Tạo 6 phân khúc cho luồng uplift
.venv\Scripts\python -m src.run_all                 # luồng tuần 3, khoảng 80 giây
.venv\Scripts\streamlit run app/streamlit_app.py    # http://localhost:8501
```
