# Prompt: dọn repo Thesis trước tuần 4

Bạn là agent làm việc trong repo Thesis trên Windows. Nhiệm vụ: dọn tài liệu cũ để AI đọc ít hơn và không làm theo phương pháp cô đã bác. **Chỉ dọn, chưa viết code tuần 4.**

Sinh đã duyệt toàn bộ các việc dưới đây, gồm cả việc xóa 8 file ở Bước 2. Việc nào ngoài danh sách thì hỏi trước.

## Quy tắc

- Không push. Không merge. Không dùng `git add -A` hay `git add .`.
- Không sửa logic trong `src/`, `app/`, `tests/`. Chỉ được sửa đường dẫn nằm trong chú thích và chuỗi chữ, theo Bước 4.
- Không đụng tới `data/raw/dunnhumby/`, các file có sẵn trong `data/interim/`, `data/processed/ho/`, `data/processed/app/`, `.venv/`.
- Khi rút gọn ghi chú, chỉ bỏ hoặc sửa theo hướng dẫn. Không thêm kiến thức mới, không đổi công thức, không đổi số trang trích dẫn.
- Gặp điều khác mô tả (thiếu file, sai dung lượng, test hỏng) thì dừng ở bước đó và báo Sinh.

## Bước 1. Kiểm tra trước khi làm

1. `git status`: chỉ được có file chưa theo dõi trong `notes/tuan-4/`. Có thay đổi khác thì dừng.
2. Kiểm tra đã có đủ các file mới:
   - `notes/tuan-4/ke-hoach-tuan-4.md`, `notes/tuan-4/CLAUDE-moi.md`, `notes/tuan-4/prompt-don-dep.md`
   - `references/pdf/The Research Behind Our New RFM Feature.pdf`
   - `data/interim/dunnhumby_thinh/offer/` có 3 file CSV
3. Tạo nhánh: `git switch -c tuan-4 tuan-3-dunnhumby`
4. Chạy `.venv\Scripts\python -m pytest tests -v` và ghi lại số test đạt làm mốc. Theo ghi chú tuần 3 là 93.

## Bước 2. Xóa 8 file X5

Git không theo dõi các file này nên xóa là mất hẳn. Trước khi xóa, đối chiếu đúng tên **và** đúng dung lượng. File nào lệch thì không xóa và báo lại.

| File | Dung lượng (byte) |
|---|---|
| `data/raw/clients.csv` | 21736219 |
| `data/raw/products.csv` | 3890339 |
| `data/raw/uplift_train.csv` | 3000616 |
| `data/raw/uplift_test.csv` | 2201363 |
| `data/raw/uplift_sample_submission.csv` | 6057851 |
| `data/processed/features.parquet` | 9742154 |
| `data/processed/predictions.csv` | 10620893 |
| `data/processed/client_segments.csv` | 2820858 |

Trước khi xóa, tìm trong `src/`, `app/`, `tests/` xem có chỗ nào còn đọc các file này không. Có thì dừng. Lưu ý `ho/predictions_pairs.csv` và `ho/features_*.parquet` là file khác, không được xóa.

Xóa từng file theo đường dẫn đầy đủ, không dùng ký tự đại diện.

## Bước 3. Chuyển tài liệu cũ vào `archive/`

Dùng `git mv`:

- `notes/tuan-3/` → `archive/tuan-3/`
- `notes/raw/` → `archive/tuan-1/`

Giữ nguyên tại chỗ: `notes/scripts/`, `notes/thay-doi-phan-A-tuan-3.md`, `docs/luong_he_thong.md`, `docs/rfm_ket_qua.md`.

Tạo hai file:

1. `.ignore` ở gốc repo, chỉ có một dòng `archive/`. File này làm công cụ tìm kiếm dùng ripgrep bỏ qua `archive/`.
2. `archive/README.md`, tối đa 15 dòng: mỗi thư mục con là gì, vì sao cất, và câu "Không dùng làm căn cứ cho tuần 4". Lý do:
   - `x5_tuan2`: cô không chấp nhận X5, KMeans 10 nhóm và gói 5k/10k/20k.
   - `tuan-3`: cô không hài lòng với 5 hạng RFM vì không có paper.
   - `tuan-1`: báo cáo tuần 1, nội dung đã tổng hợp vào `notes/`.

Sửa `archive/x5_tuan2/README.md`: hai dòng cuối nói dữ liệu X5 còn trên máy. Ghi lại là đã xóa ngày dọn, bản gốc còn trên Drive của nhóm (`dataset/X5`).

## Bước 4. Sửa đường dẫn trỏ tới file đã chuyển

Tìm `notes/tuan-3` và `notes/raw` trong toàn repo, trừ `archive/` và `.git/`. Đổi thành `archive/tuan-3` và `archive/tuan-1`.

Các chỗ đã biết: `src/config.py`, `src/dunnhumby.py`, `src/model_driven/rfm.py`, `src/model_driven/bao_cao_rfm.py`, `tests/test_app.py`, `docs/luong_he_thong.md`, `docs/rfm_ket_qua.md`, `README.md`, `notes/promethee.md`, `notes/causal-ml-uplift.md`, `notes/dss-hybrid.md`.

`docs/rfm_ket_qua.md` do `bao_cao_rfm.py` sinh ra. Sửa đường dẫn ở cả hai nơi cho khớp, không cần chạy lại luồng.

Không đổi mã câu hỏi Q4 và Q10, vì code đang nhắc tới.

## Bước 5. Thay `CLAUDE.MD`

Chép toàn bộ nội dung `notes/tuan-4/CLAUDE-moi.md` đè lên `CLAUDE.MD`, rồi xóa `CLAUDE-moi.md`. Giữ nguyên tên `CLAUDE.MD`. Không tự thêm nội dung.

## Bước 6. Rút gọn ghi chú

**`notes/cau-hoi-mo.md`**
- Bỏ câu đã có lời đáp hoặc không còn liên quan: Q1, Q2, Q5, Q6, Q7, Q8, Q9, Q13. Thêm một dòng đầu file: đã bỏ các câu này ngày nào, xem bản cũ trong Git.
- Giữ Q3, Q4, Q10, Q11, Q12, Q14–Q20, **không đánh số lại**.
- Thay mục D bằng một dòng trỏ tới mục 10 của `notes/tuan-4/ke-hoach-tuan-4.md`.

**`notes/promethee.md`**
- Giữ nguyên mục 1–7.
- Mục 8: bỏ bảng so sánh Starbucks/X5 và đoạn "Mâu thuẫn chính". Thay bằng 2–3 dòng: phương án là ưu đãi, chạy riêng từng phân khúc, chi tiết ở kế hoạch tuần 4. Giữ lưu ý về lệch đơn vị, đếm trùng và rank reversal. Bỏ lưu ý Sleeping Dogs vì tuần 4 không dùng tiêu chí đó.
- Mục 9: giữ.

**`notes/causal-ml-uplift.md`**
- Giữ lý thuyết ở mục 1–7.
- Mục 2 và 3: bỏ các câu chỉ nói về Starbucks hoặc X5.
- Mục 8: bỏ ý dùng scikit-uplift để tải X5.
- Mục 9: thay cả mục bằng 2–4 dòng: dữ liệu là Dunnhumby, là dữ liệu quan sát, Qini đang âm, chi tiết ở `notes/thay-doi-phan-A-tuan-3.md`. Giữ câu nhắc bộ dữ liệu coupon của Langen & Huber trên Kaggle.

**`notes/dss-hybrid.md`**
- Mục 4.3: bỏ so sánh X5/Starbucks, ghi phương án là ưu đãi trong từng phân khúc.
- Mục 5: bỏ ý về bảng CSDL dành riêng cho X5 hoặc Starbucks. Giữ phần kiến trúc chung.

Sau khi sửa, kiểm tra không còn liên kết tới mục hoặc câu hỏi đã bỏ.

**`data/raw/README.md`**: viết lại cho Dunnhumby. Liệt kê 8 file trong `data/raw/dunnhumby/` và nói rõ không commit.

**`README.md`**: giữ phần cài đặt và chạy. Thêm một dòng đầu: code hiện là luồng tuần 3, tuần 4 xem `notes/tuan-4/ke-hoach-tuan-4.md`.

**`docs/luong_he_thong.md`**: thêm một dòng đầu: "Mô tả luồng tuần 3, sẽ thay khi tuần 4 xong". Không sửa phần còn lại.

**`requirements.txt`**: bỏ dòng `polars` nếu `src/`, `app/`, `tests/` không import. Không gỡ khỏi `.venv`.

## Bước 7. Thêm bài Hartmann vào mục lục

1. Nếu `.venv` hoặc Python trên máy đã có `pymupdf4llm`, chạy `python references/pdf_to_md.py "The Research Behind"`. Chưa có thì bỏ qua, không cài thêm, và ghi vào báo cáo.
2. Thêm vào `references/INDEX.md`, theo đúng định dạng có sẵn:
   - Hartmann (2023), *The Research Behind Our New RFM Feature*, Klaviyo Engineering. Bài viết kỹ thuật, không phải paper. Nguồn cho 6 phân khúc. Bảng 27 tổ hợp là ảnh ở trang PDF 7, bản chữ nằm ở mục 5.1 của kế hoạch tuần 4.
   - Miglautsch (2000), *Thoughts on RFM scoring*, *Journal of Database Marketing* 8(1), 67–72, nếu mục lục chưa có.

## Bước 8. Kiểm tra và commit

1. Chạy lại pytest. Số test đạt phải bằng mốc ở Bước 1.
2. Tìm `x5|starbucks|kmeans|5k/10k` (không phân biệt hoa thường) trong `CLAUDE.MD`, `README.md`, `notes/`, `docs/`, trừ `notes/tuan-4/prompt-don-dep.md`. Mỗi chỗ còn lại phải có lý do.
3. Kiểm tra mọi đường dẫn trong `CLAUDE.MD` đều tồn tại.
4. `git add` từng đường dẫn cụ thể. Xem `git diff --cached --stat` trước khi commit. Không được có PDF, file trong `data/raw/` ngoài `README.md`, file trong `data/interim/`, hay file có `household_key`.
5. Commit thành hai phần:
   - `Dọn repo: cất tuần 1 và 3 vào archive, cập nhật CLAUDE.MD và ghi chú`
   - `Thêm kế hoạch tuần 4`
6. Không push.

## Báo cáo lại cho Sinh, tối đa 20 dòng

- Số test đạt trước và sau.
- 8 file đã xóa, tổng dung lượng.
- File đã chuyển, file đã sửa.
- `CLAUDE.MD` và `notes/` giảm từ bao nhiêu xuống bao nhiêu KB.
- Việc bỏ qua hoặc chưa chắc.

Sau đó dừng lại, chờ Sinh xem rồi mới bắt đầu tuần 4.
