# Task tự động tuần 4 (đêm 22/12/2026)

## 0. Cách chạy

Mình giao task này rồi đi ngủ, **không có ai trả lời câu hỏi** cho đến sáng.

- Làm liền một mạch từ bước 0 đến bước 9 ở mục 3. Không dừng chờ duyệt, không dùng AskUserQuestion, không kết thúc lượt chỉ để hỏi.
- Đọc trước: `CLAUDE.MD`, `notes/tuan-4/ke-hoach-tuan-4.md` (công thức, căn cứ, số đối chiếu), `notes/tuan-4/tham_khao_tuan_4.py` (code đã chạy đúng trên dữ liệu gốc). Prompt S1–S3 đưa trước đó không còn dùng.
- File `notes/tuan-4/bao-cao-tu-dong.md` vừa là nhật ký vừa là báo cáo. Tạo ngay ở bước 0, cập nhật bảng trạng thái sau **mỗi** bước. Nhờ vậy dù bị ngắt giữa chừng, buổi sáng mình vẫn đọc được.

**Khi bị ngắt rồi chạy tiếp** (hết hạn mức, mở lại phiên): đọc bảng trạng thái trong `bao-cao-tu-dong.md`, xem `git log --oneline -15` và `git status --short`, rồi làm tiếp từ bước đầu tiên chưa xong. Không làm lại bước đã commit. File đang sửa dở thì kiểm tra và làm nốt.

**Bước bị kẹt:** sửa 3 lần vẫn lỗi thì commit phần chạy được, ghi lỗi vào báo cáo, làm các bước không phụ thuộc vào nó.

**Tiết kiệm token:**
- Không dùng subagent hay workflow. Không tự đặt lịch, không mở phiên thứ hai.
- Không đọc `archive/`, không mở CSV trong `data/raw/`, không in bảng dài hơn 30 dòng.
- Không đọc lại file vừa ghi. Khi đang làm chỉ chạy test liên quan, chạy toàn bộ test ở bước 0, 5 và 9.

## 1. An toàn (bắt buộc)

- Làm trên nhánh `tuan-4`, được phép commit trên nhánh này. **Không push, không merge vào `main`.**
- **Repo public.** Không commit dữ liệu gốc, file của Thịnh, PDF, hay file có `household_key`. Không dùng `git add -A` hay `git add .`, chỉ add đúng đường dẫn.
- Không dùng `git reset --hard`, `git clean`, `git checkout -- .`. Không xóa file có sẵn.
- Không sửa `src/data_driven/` (phần của Thịnh) và không sửa file gốc của Thịnh trong `data/interim/dunnhumby_thinh/`.
- Giữ nguyên code, hằng số và test của tuần 3. Các test cũ phải vẫn đạt.
- Không cài thêm thư viện.

## 2. Tự quyết định thế nào

- Phương pháp trong kế hoạch là cố định. Kết quả ra không đẹp cũng giữ nguyên, chỉ ghi lại.
- Không tự nghĩ thêm công thức, ngưỡng hay trọng số. Thiếu thì chọn cách đơn giản nhất, gắn nhãn `TAM`, ghi lý do vào mục "Agent tự quyết định" của báo cáo.
- Không ghi "tối ưu", "chứng minh" hay "nhân quả" cho kết quả còn nhãn `TAM`.
- Không bịa nguồn. Chỉ trích tài liệu có trong mục 11 của kế hoạch, đúng mức "Đã đọc" ghi ở đó.

## 3. Các bước

Làm đúng thứ tự. Mỗi bước xong thì chạy test của bước, commit bằng message tiếng Việt ngắn, cập nhật bảng trạng thái.

Quy ước chung:
- Chép logic từ `tham_khao_tuan_4.py`, giữ tên hàm. Không import file đó từ `src/`, `app/` hay `tests/`.
- Các hằng số ở đầu file tham khảo đưa vào `src/config.py`, tên bắt đầu bằng `T4_`, giữ chú thích căn cứ. Đường dẫn mới đưa vào `src/paths.py`: `DATA_T4 = DATA_PROCESSED / "tuan-4"`.
- Mỗi module có hàm thuần để test và `main()` để chạy riêng.
- Test dùng dữ liệu giả nhỏ, không đọc dữ liệu thật.

### Bước 0. Chuẩn bị

1. Kiểm tra đang ở thư mục Thesis gốc (có `.venv` và `data/raw/dunnhumby/`), không phải một worktree riêng, và đang ở nhánh `tuan-4`. Tạo `bao-cao-tu-dong.md` với bảng trạng thái 10 bước.
2. Chạy toàn bộ test lấy mốc (tuần 3 là 93 test đạt).
3. Chạy `.venv\Scripts\python notes/tuan-4/tham_khao_tuan_4.py` (khoảng 1 phút) và so với mục 9 của kế hoạch. Nếu lệch: ghi vào báo cáo, vẫn làm tiếp và lấy số trên máy này làm chuẩn.
4. Hai chỗ sửa nhỏ: trong `.gitignore` đổi chú thích "Dữ liệu X5 gốc" thành "Dữ liệu gốc" (giữ nguyên các dòng ignore); trong `references/INDEX.md`, dòng Hartmann ghi đủ tên "Nick Hartmann" và ngày 06/11/2023.
5. Commit các file trên cùng 3 file trong `notes/tuan-4/`: `task-tu-dong.md`, `tham_khao_tuan_4.py`, `ke-hoach-tuan-4.md`.

### Bước 1. Phân khúc (S2): `src/model_driven/segments_rfm6.py`

- Ra: `data/processed/ho/household_segment.csv` (không commit); `data/processed/tuan-4/segment_summary.csv` và `segment_cuts.csv` (commit).
- Xong khi: đúng 2.500 hộ, mỗi hộ 1 phân khúc, số hộ khớp mục 9.
- Test: bảng tra phủ đủ 27 tổ hợp và không trùng; giá trị bằng nhau thì cùng điểm; hộ chỉ mua 1 lần không gây lỗi.

### Bước 2. Ưu đãi (S3): `src/model_driven/eligibility.py`

- Đọc 2 file CSV của Thịnh, kiểm tra cột bắt buộc, khóa trùng, `offer_type` lạ. Sai thì báo lỗi nói rõ cột nào, dòng nào.
- Ra: `data/interim/tuan-4/eligibility_v2.csv` (nằm trong vùng đã ignore vì gần như là file của Thịnh).
- Xong khi: đủ 28 ưu đãi, báo đúng 7 ô vượt trần, `eligible_v2` khi tắt F cho 25, 24, 23, 22, 21, 17 ưu đãi.
- Test: thay bằng bộ 5 ưu đãi giả vẫn chạy mà không sửa code.

### Bước 3. Ba tiêu chí (S4): `src/model_driven/evaluation.py`

- Gồm `nhom_hang`, `do_doc_beta`, `bang_co_so`, `them_g1`.
- Ra (commit): `beta.csv` (54 dòng), `evaluation_table.csv` (168 dòng) trong `data/processed/tuan-4/`.
- Cột của `evaluation_table.csv`: `segment, offer_id, offer_name, loai, x, g1_effect, g2_cost, g3_fit, uplift_category, so_ho, so_ho_dung_duoc, gio_tb, eligible, eligible_v2, nhan_g1, nhan_g2, nhan_g3, source`. Cột `uplift_category` để trống (tiêu chí thứ 4 đang tắt).
- Nhãn: `nhan_g1` là `DATA` với C, `DATA+TAM` với D, `TAM` với P và F. `nhan_g2` là `DATA` với C và D (chi phí của D bằng đúng mức giảm), `TAM` với P và F. `nhan_g3` là `DATA`.
- Chỗ thay số của Thịnh: nếu có `data/interim/dunnhumby_thinh/offer/danh_gia_thay_the.csv` (cột `segment, offer_id, g1_effect, uplift_category, cost_pct_of_basket, source`) thì ghi đè các ô tương ứng và ghi `source`. Chưa có file thì bỏ qua.
- Xong khi: 168 dòng, `g1_effect, g2_cost, g3_fit, gio_tb` không ô trống, lệch file tham khảo không quá 1e-9.
- Test: β bằng 0 thì g1 bằng 0; tạo dữ liệu giả từ một β biết trước thì ước lượng ra gần đúng β đó; ưu đãi không hộ nào dùng được không làm chương trình lỗi.

### Bước 4. Xếp hạng (S5): `src/model_driven/rank_by_segment.py`

- Gọi `promethee.chay_promethee`, không viết lại công thức. Bỏ ưu đãi không hộ nào dùng được trước khi xếp.
- Ra (commit): `ranking_by_segment.csv` (có φ+, φ−, φ, hạng, khoảng PROMETHEE III, ngang hạng 1, không so sánh được với hạng 1), `thresholds.csv` (q, p của từng phân khúc và tiêu chí).
- Test: mục 8 của kế hoạch, điểm 1 đến 5 và 7.
- **Xong bước này thì viết ngay bản nháp phần kết quả trong báo cáo.**

### Bước 5. Chia ngân sách (S7): `src/model_driven/allocate_lp.py` và `src/run_tuan4.py`

- K = 1, ba mức ngân sách. Nếu hai ưu đãi cùng hạng 1 thì lấy mã nhỏ hơn và ghi lại.
- Ra: `allocation_by_segment.csv` (commit); `data/processed/ho/allocation_tuan_4.csv` có `household_key` (không commit).
- `python -m src.run_tuan4` chạy lại bước 1 đến 6 bằng một lệnh. Bước 6 chưa có thì chạy phần đã có.
- Test: chi phí không vượt B; tăng B thì giá trị hàm mục tiêu trước khi làm tròn không giảm; không hộ nào xuất hiện 2 lần trong cùng một mức ngân sách.

### Bước 6. Độ nhạy (S6): `src/model_driven/sensitivity_segment.py`

- Bốn phần như file tham khảo: 66 bộ trọng số; đổi cấu hình (F, P, trần); đổi mốc 85% số tuần thành 70% và 50%; lấy mẫu β 200 lần, seed 42.
- Ra (commit): `sensitivity_weights.csv`, `sensitivity_config.csv`, `sensitivity_beta.csv`.

### Bước 7. Báo cáo kết quả (S9): `docs/tuan-4-ket-qua.md`

- Người đọc là cô và Thịnh. Gồm: bài toán, dữ liệu, phương pháp kèm bảng căn cứ (mục 2 của kế hoạch), kết quả 6 phân khúc, chia ngân sách, độ nhạy, giới hạn (mục 5.2 và bốn điều ở mục 9), câu hỏi còn mở, tài liệu tham khảo.
- Mọi con số lấy từ CSV do code sinh ra. Số nào có nhãn `TAM` thì ghi nhãn ngay cạnh.

### Bước 8. Trang giao diện (S8): `app/trang/8_xep_hang_uu_dai.py`

- Theo mục 7 của kế hoạch. Thêm vào `st.navigation` trong `app/streamlit_app.py`.
- Chỉ đọc bảng tổng hợp trong `data/processed/tuan-4/`, cho đổi thư mục bằng biến môi trường `DSS_TUAN4_DATA` để test. Thiếu file thì gọi `cm.chua_co(...)` với lệnh `python -m src.run_tuan4`.
- Xếp hạng và chia ngân sách gọi hàm trong `src/`, không viết lại trong trang.
- Khóa của mọi widget bắt đầu bằng `t4_`. Tham số của trang nằm trong thân trang. Thanh bên hiện là tham số của tuần 3: giữ nguyên và ghi một dòng trên trang rằng thanh bên không ảnh hưởng trang này.
- Test bằng AppTest trong file mới `tests/test_tuan4_app.py`: trang chạy không lỗi, đổi trọng số thì hạng đổi, thiếu dữ liệu thì báo rõ.

### Bước 9. Kết thúc

1. Chạy toàn bộ test, chạy `python -m src.run_tuan4` một lần từ đầu.
2. Cập nhật `CLAUDE.MD`: thêm lệnh tuần 4 và các module mới, sửa câu nói code hiện vẫn là luồng tuần 3. Không viết lại cả file.
3. Kiểm tra `git status` và danh sách file đã commit: không có file dữ liệu gốc, file của Thịnh hay file có `household_key`.
4. Hoàn thiện `bao-cao-tu-dong.md`, commit lần cuối.

## 4. `bao-cao-tu-dong.md`

Mình đọc file này đầu tiên buổi sáng. Viết tiếng Việt dễ hiểu, khoảng 1 đến 2 trang, **luôn có** kể cả khi chưa xong hết:

1. **Tóm tắt:** 3 đến 5 câu, xong tới đâu, kết quả chính là gì.
2. **Bảng trạng thái:** bước, xong / một phần / kẹt / chưa làm, commit, ghi chú.
3. **Kết quả:** bảng 6 phân khúc (số hộ, hạng 1, 2, 3 kèm φ), bảng chia ngân sách 3 mức.
4. **Chỗ cần cẩn thận:** bốn điều ở mục 9 của kế hoạch, thay bằng số do code trong `src/` ra. Kết quả nào khác file tham khảo thì nói rõ.
5. **Agent tự quyết định:** từng quyết định và lý do.
6. **Cần Sinh quyết định, hỏi Thịnh, hỏi cô:** ba danh sách ngắn.
7. **Test và cách chạy lại:** số test đạt và lỗi, lệnh chạy.
8. **Việc còn lại**, theo thứ tự ưu tiên.

## 5. Hoàn thành khi

- Test cũ và mới đều đạt.
- `python -m src.run_tuan4` chạy từ dữ liệu gốc đến bảng chia ngân sách.
- Số khớp mục 9 của kế hoạch.
- Không có file cấm nào bị commit, chưa push gì.
- Có `docs/tuan-4-ket-qua.md` và `notes/tuan-4/bao-cao-tu-dong.md`.

Nếu hết thời gian hoặc hạn mức: bỏ bước 8 trước, rồi rút gọn bước 6. Không bỏ báo cáo.
