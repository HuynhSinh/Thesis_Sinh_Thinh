# Khóa luận: DSS phân bổ ưu đãi khách hàng

## Đề tài
"Xây dựng hệ thống hỗ trợ ra quyết định phân bổ ưu đãi khách hàng dựa trên học máy nhân quả và phương pháp vượt trội đa tiêu chí"

- Nhóm 2 người: **Sinh** và **Thịnh**. Khi chia việc, ghi rõ tên người làm.
- Thời hạn: khoảng 5 tháng, tính từ cuối 11/2026.
- Giai đoạn hiện tại (11/12/2026): đã chạy thông toàn luồng A → B → C trên X5 (Bước 2–9). Còn mở các vấn đề
  thiết kế ở mục "Vấn đề còn mở" bên dưới; chưa làm web app, GAIA, PROMETHEE V.

## Các quyết định đã chốt
- Hybrid DSS: **data-driven** (causal ML / uplift modeling) chạy trước, sau đó đến **model-driven** (PROMETHEE).
- Hệ thống làm dưới dạng **web app**.
- Mô hình uplift cho phần B, C: **X-learner** (`MODEL = "x"` trong `src/config.py`), chốt 11/12/2026.
  Quy tắc Bước 4: KTC 95% của Qini(DR) − Qini(X) = [−0,00111; +0,00028] chứa 0, nên không có bằng chứng DR tốt hơn.
  DR-learner vẫn được chạy lại trong phân tích độ nhạy (Bước 9).
- Gói ưu đãi (Bước 5) đều là **giả định**: X5 chỉ có 1 treatment (gửi SMS) và không có chi phí.
  Chuẩn = treatment thật (k = 1), 10.000đ là giả định (X5 gốc tính bằng rúp); Nhẹ 5.000đ, Mạnh 20.000đ;
  k = (chi phí / 10.000)^γ, γ = 0,5.
- PROMETHEE III mặc định: tâm khoảng = φ, σ tính trên n−1 phương án kia (`kieu_sigma="n-1"`);
  có tùy chọn `kieu_sigma="n"` theo `notes/promethee.md`. Chưa đối chiếu bài gốc (xem `notes/cau-hoi-mo.md` Q10).

## Yêu cầu của giảng viên hướng dẫn (cô)
- Phần model-driven phải dùng **PROMETHEE I / II / III**.
- Cần trình bày cụ thể:
  1. Cách áp dụng PROMETHEE trên giao diện (người dùng nhập gì, xem gì).
  2. Các kiểu dữ liệu cần dùng (đầu vào, đầu ra, trọng số, hàm ưu tiên).
  3. Kiến trúc phần mềm và nền tảng đã chọn (web), kèm lý do chọn.

## Cấu trúc thư mục
```
references/pdf/        PDF gốc (sách, bài báo cô gửi). KHÔNG commit.
references/md/         Bản markdown chuyển từ PDF. Ưu tiên đọc ở đây. Toàn văn *.md KHÔNG commit
                       (bản quyền), chỉ commit mục lục *.toc.md. Tạo lại: python references/pdf_to_md.py
references/INDEX.md    Mục lục tài liệu: tài liệu nào, chương/trang nào liên quan.
notes/                 Kiến thức nhóm đã tìm hiểu, mỗi chủ đề một file; câu hỏi mở ở notes/cau-hoi-mo.md.
docs/                  Bản thảo các chương báo cáo.
src/paths.py           Đường dẫn dùng chung, tính theo gốc repo (ROOT, DATA_RAW, DATA_PROCESSED, FIGURES).
src/data_driven/       [Thịnh] Causal ML / uplift trên X5 RetailHero (EconML, LightGBM).
  features.py            Bước 2: data/raw/{purchases,clients,uplift_train}.csv -> data/processed/features.parquet
  run.py                 Bước 3-4: X-learner, DR-learner, response model, ngẫu nhiên; 5 fold; Qini, uplift top 30%,
                         bootstrap 500 lần; xuất ma trận quyết định cho PROMETHEE (phương án = mô hình).
src/config.py          [Sinh] Cấu hình chung: SEED = 42, MODEL = "x", CHI_PHI_CHUAN, GAMMA.
src/model_driven/      [Sinh] Phần B (PROMETHEE) và C (phân bổ).
  promethee.py           Thư viện PROMETHEE I/II/III thuần (numpy), không biết gì về ưu đãi; web sẽ gọi
                         chay_promethee(X, huong, w, ham, alpha, kieu_sigma). 6 hàm ưu tiên theo Table 5.3.
  offers.py              Bước 5: 3 gói GIẢ ĐỊNH -> data/processed/offers.csv
  alternatives.py        Bước 6: KMeans 10 phân khúc (log1p + chuẩn hóa 8 đặc trưng mua hàng) -> 30 phương án
                         (phân khúc, gói), tiêu chí C1-C4 -> segments.csv, alternatives.csv, client_segments.csv
  select_offer.py        Bước 7: PROMETHEE trên 30 phương án, chọn gói cho mỗi phân khúc
                         -> ranking.csv, profile.csv, promethee1_relations.csv,
                            bang_danh_gia.csv (bảng đánh giá a_i x g_j + trọng số, hướng, hàm, ngưỡng)
  allocate.py            Bước 8: scipy milp chọn phân khúc được gửi trong ngân sách B -> allocation.csv
  sensitivity.py         Bước 9: đổi gamma, alpha, mô hình (DR), kieu_sigma -> sensitivity*.csv
tests/                 [Sinh] test_promethee.py: ví dụ tính tay 4 phương án (cả hai kiểu sigma) + 6 hàm ưu tiên.
data/raw/              [Thịnh] Dữ liệu X5 gốc. KHÔNG commit (xem data/raw/README.md để tải).
data/processed/        Dữ liệu do code sinh ra. KHÔNG commit (file lớn / dữ liệu khách): features.parquet,
                       predictions.csv, client_segments.csv. Các CSV nhỏ còn lại có commit.
outputs/figures/       Hình do code sinh ra (qini.png).
```
- Code phải dùng đường dẫn từ `src/paths.py`, không dùng đường dẫn tương đối theo thư mục hiện tại.
- Chỗ nối A → B: `data/processed/predictions.csv` (uplift_x, uplift_dr) và `features.parquet`.
  `promethee_matrix.csv` / `promethee_criteria.csv` của Thịnh là PROMETHEE để **chọn mô hình**
  (phương án = X, DR, response, ngẫu nhiên), không phải đầu vào của Bước 6–8.
- Không sửa code trong `src/data_driven/` khi làm phần B, C; cần gì từ phần A thì hỏi Thịnh.

## Phân công
- **Thịnh:** phần data-driven: `src/data_driven/`, `data/raw/`, các file trong `data/processed/` và `outputs/figures/` do `run.py` sinh ra.
- **Sinh:** phần model-driven và phân bổ: `src/model_driven/`, `src/config.py`, `tests/`, các file Bước 5–9
  trong `data/processed/`; thiết kế giao diện PROMETHEE.
- **Cả hai:** kiến trúc web, `notes/`, `docs/`.

## Cài đặt và chạy (từ gốc repo)
```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

# Phần A (Thịnh): học máy nhân quả
.venv\Scripts\python -m src.data_driven.features      # cần data/raw/purchases.csv (~4,5 GB)
.venv\Scripts\python -m src.data_driven.run           # ~2,5 phút -> predictions.csv, results.csv, qini.png

# Phần B, C (Sinh): PROMETHEE và phân bổ, chạy theo thứ tự
.venv\Scripts\python -m src.model_driven.offers       # [--gamma 0.5]
.venv\Scripts\python -m src.model_driven.alternatives # [--gamma 0.5] [--model x|dr]   ~15 giây
.venv\Scripts\python -m src.model_driven.select_offer # [--w 0.4 0.2 0.2 0.2] [--alpha 0.15] [--kieu-sigma n-1|n]
.venv\Scripts\python -m src.model_driven.allocate     # [--B 500000000]
.venv\Scripts\python -m src.model_driven.sensitivity  # [--B 500000000]   ~1 phút, không ghi đè kết quả mặc định

# Kiểm tra
.venv\Scripts\python -m pytest tests -v               # 20 test
.venv\Scripts\python -m src.model_driven.promethee    # in ví dụ tính tay
```
- `requirements.txt` ghi cho Python 3.14 (máy của Thịnh), nhưng đã cài và chạy được trên 3.13.2.
- Mọi bước dùng seed cố định (42): chạy lại cho kết quả giống hệt, trừ cột thời gian `fit_seconds_per_fold`.
- B = 500 triệu đồng là ngân sách **ví dụ** dùng cho Bước 8–9, chưa phải số chốt.

## Kết quả hiện tại (mặc định, B = 500 triệu) và vấn đề còn mở
- Bước 7 chọn gói **Nhẹ** cho cả 10 phân khúc; Bước 8 gửi S01–S05 (99.042 khách, dùng 495,21 triệu,
  ~2.985 lượt mua tăng dự kiến). Bước 9: đổi γ, α, DR-learner, kieu_sigma đều **không** đổi gói hay quyết định gửi.
- Vấn đề còn mở (đã giữ nguyên theo quyết định ngày 11/12/2026, cần bàn trước khi viết báo cáo):
  1. C2 = 2·1,96·k·SE tỷ lệ với k giống C1, nên gói lớn bị phạt hai lần (C2 và C4) → gói Nhẹ luôn thắng,
     kết quả không nhạy theo γ.
  2. Bước 8 tối đa ΣC1·n, bỏ qua C2, C3 và φ: ví dụ S07 hạng 5 không được gửi, S02 hạng 17 được gửi.
     Khác với PROMETHEE V (xem `notes/cau-hoi-mo.md` Q3–Q4).
  3. Gửi cả phân khúc hoặc không: ngân sách nhỏ bị dư nhiều (B = 100 triệu chỉ dùng 49,3%).
  4. Muốn phân tích độ nhạy có ý nghĩa hơn: thử đổi trọng số và cách tính C2.

## Quy tắc làm việc
- Trả lời bằng tiếng Việt. Giữ thuật ngữ chuyên môn bằng tiếng Anh khi cần, ví dụ: preference function, net flow, uplift, CATE.
- Trước khi trả lời về lý thuyết, xem `notes/` và `references/INDEX.md` trước.
- Khi nêu kiến thức từ tài liệu, ghi nguồn theo dạng `(tên file, tr. X)`. Không bịa nguồn hay số trang.
- Tách rõ nội dung **lấy từ tài liệu** và nội dung **đề xuất hoặc suy luận** của Claude.
- Công thức viết bằng LaTeX (`$...$`). Ví dụ số dùng dữ liệu nhỏ, tính tay được, để kiểm tra lại.
- Phép tính PROMETHEE (flow, ranking) phải chạy bằng code để kiểm tra. Không tính nhẩm.
- Kết quả đã chốt thì lưu vào `notes/` hoặc `docs/` để buổi sau dùng tiếp.