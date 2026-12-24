# Task tự động: uplift bằng Double ML, đưa vào PROMETHEE

Viết ngày 24/12/2026. Agent chạy trong thư mục Thesis trên máy của Sinh.

## 0. Cách chạy

Mình giao task này rồi không ngồi trông, **không có ai trả lời câu hỏi** cho đến khi xong.

- Làm liền một mạch từ bước 0 đến bước 7 ở mục 4. Không dừng chờ duyệt, không dùng AskUserQuestion, không kết thúc lượt chỉ để hỏi.
- Đọc trước, theo thứ tự: `CLAUDE.MD`; `notes/tuan-4/ke-hoach-data-driven.md` (quyết định, công thức, số đối chiếu); `notes/tuan-4/tham_khao_uplift.py` (code đã chạy đúng trên dữ liệu gốc).
- File `notes/tuan-4/bao-cao-data-driven.md` vừa là nhật ký vừa là báo cáo. Tạo ngay ở bước 0, cập nhật bảng trạng thái sau **mỗi** bước.

**Khi bị ngắt rồi chạy tiếp** (hết hạn mức, mở lại phiên): đọc bảng trạng thái trong `bao-cao-data-driven.md`, xem `git log --oneline -15` và `git status --short`, rồi làm tiếp từ bước đầu tiên chưa xong. Không làm lại bước đã commit. File đang sửa dở thì kiểm tra và làm nốt.

**Bước bị kẹt:** sửa 3 lần vẫn lỗi thì commit phần chạy được, ghi lỗi vào báo cáo, làm các bước không phụ thuộc vào nó.

**Lệnh chạy lâu:** bản đủ của script tham khảo và của `src.run_uplift` mất khoảng 10 đến 12 phút mỗi lần (đo trên máy 2 nhân, tốn 1,5 GB RAM).
- Chạy nền, ghi log vào `data/interim/tuan-4/`, trong lúc chờ thì viết code của bước sau. Chờ xong rồi mới dùng kết quả.
- **Không chạy hai lệnh nặng cùng lúc**, kể cả chạy test cùng lúc với bản đủ. Chúng tranh CPU và cả hai chậm đi nhiều lần.
- Khi đang viết code thì dùng `--nhanh` (dưới 1 phút). Số của `--nhanh` chỉ để thử luồng, nhóm hàng được giữ có thể khác bản đủ.

**Tiết kiệm token:** không dùng subagent hay workflow, không tự đặt lịch, không mở phiên thứ hai. Không đọc `archive/`, không mở CSV trong `data/raw/`, không in bảng dài hơn 30 dòng. Không đọc lại file vừa ghi.

## 1. An toàn (bắt buộc)

- Làm trên nhánh `tuan-4-uplift`, tạo từ `tuan-4`. Được phép commit trên nhánh này. **Không push, không merge vào nhánh nào.**
- **Repo public.** Không commit dữ liệu gốc, file của Thịnh, PDF, hay file có `household_key`. Không dùng `git add -A` hay `git add .`, chỉ add đúng đường dẫn.
- Không dùng `git reset --hard`, `git clean`, `git checkout -- .`. Không xóa file có sẵn.
- Trong `src/data_driven/` **chỉ thêm file mới**. Không sửa `features.py`, `run.py`. Không sửa file gốc của Thịnh trong `data/interim/dunnhumby_thinh/`.
- Giữ nguyên luồng tuần 3, luồng `run_tuan4`, các CSV đang có trong `data/processed/tuan-4/` và mọi test cũ.
- File cũ được phép sửa, chỉ thêm đúng phần ghi ở mục 4: `src/config.py`, `src/paths.py`, `app/streamlit_app.py`, `CLAUDE.MD`, `notes/cau-hoi-mo.md`, `docs/tuan-4-ket-qua.md`.
- Không cài thêm thư viện.

## 2. Tự quyết định thế nào

- Phương pháp ở mục 3 của kế hoạch **đã khóa**. Kết quả không đẹp cũng giữ nguyên, không đổi mô hình, ngưỡng, trọng số hay cách chia mẫu để ra kết quả khác.
- Không tự nghĩ thêm công thức, ngưỡng hay trọng số. Thiếu thì chọn cách đơn giản nhất, gắn nhãn `TAM`, ghi lý do vào mục "Agent tự quyết định" của báo cáo.
- Quy tắc giữ hay loại nhóm hàng chạy theo số trên máy này. Đồ uống, sữa trứng, đông lạnh và chăm sóc cá nhân nằm gần ngưỡng giả dược: nếu nhóm nào đổi trạng thái so với kế hoạch thì cứ theo quy tắc, ghi lên đầu báo cáo, rồi làm tiếp với bộ ưu đãi mới.
- Viết "đứng hạng 1 theo PROMETHEE II với bộ trọng số đã nêu". Không viết "tối ưu", "chứng minh", "tốt nhất", "tăng lợi nhuận".
- Không bịa nguồn. Chỉ trích tài liệu ở mục 6 của kế hoạch, đúng mức "Đã đọc" ghi ở đó.

## 3. Quy ước code

- Chép logic từ `tham_khao_uplift.py`, giữ tên hàm và thứ tự tính. Không import file đó từ `src/`, `app/` hay `tests/`.
- Script gọi vài hàm của `tham_khao_tuan_4.py` qua tiền tố `T.`. Trong `src/` đã có bản tương đương, dùng lại, không viết lại:

| Trong script | Dùng trong `src/` |
|---|---|
| `T.phan_khuc(tx)` | `segments_rfm6.doc_phan_khuc()`. Chưa có file thì chạy `python -m src.run_tuan4` trước |
| `T.nhom_hang` và hai dòng gán cột `nhom`, `segment` | `evaluation.ghep_nhom_phan_khuc(tx, sp, h)` |
| `T.doc_uu_dai()` | `eligibility.doc_uu_dai()` |
| `T.nguong` | `rank_by_segment.nguong` |
| `T.SEG`, `T.NHOM_9`, `T.W` | `C.T4_SEG`, `C.T4_NHOM_9`, `C.T4_W` |
| `TY_LE_TUAN`, `CUA_SO`, `SO_LAN_LAY_MAU`, `SEED` | `C.T4_TY_LE_TUAN`, `C.T4_CUA_SO`, `C.T4_SO_LAN_LAY_MAU`, `C.SEED` |

- Hằng số còn lại đưa vào `src/config.py`, tên bắt đầu bằng `T4U_`, giữ chú thích căn cứ. Thêm ba hằng số cho giao diện và báo cáo:
  - `T4U_TEN_NHOM`: tên tiếng Việt của 9 nhóm hàng, đúng như mục 4.1 của kế hoạch.
  - `T4U_TEN_TIEU_CHI`: Uplift, Chi phí, Độ phù hợp.
  - `T4U_NGUONG_CHUYEN_GIA = None`. Khi có chuyên gia thì điền `{"uplift": (q, p), "chi_phi": (q, p), "phu_hop": (q, p)}`, hàm `nguong` dùng số này thay cho cách của Podvezko.
- Mỗi module có hàm thuần để test và `main()` để chạy riêng. Đường dẫn lấy từ `src/paths.py`.
- CSV ghi vào `data/processed/tuan-4/` bằng `encoding="utf-8-sig"`, `float_format="%.10g"`, **trùng tên và trùng cột** với CSV của script. Nhờ vậy so hai bên bằng một vòng lặp, và chạy lại không làm git báo thay đổi vì sai số làm tròn.
- `--nhanh` ghi vào `data/interim/tuan-4/nhanh/`, không ghi đè bản đủ.
- Test dùng dữ liệu giả nhỏ, không đọc dữ liệu thật. Cả bộ test mới chạy dưới 2 phút.

## 4. Các bước

Làm đúng thứ tự. Mỗi bước xong thì chạy test của bước, commit bằng message tiếng Việt ngắn ("Tuần 4 uplift, bước N: ..."), cập nhật bảng trạng thái.

### Bước 0. Chuẩn bị

1. Kiểm tra đang ở thư mục Thesis gốc (có `.venv` và `data/raw/dunnhumby/causal_data.csv`), không phải một worktree riêng, đang ở nhánh `tuan-4`. `git status` chỉ nên có 3 file mới của kế hoạch này. Có thay đổi khác thì để yên, ghi vào báo cáo, không commit hộ.
2. Tạo nhánh `tuan-4-uplift`. Nhánh đã có thì chuyển sang và làm tiếp theo bảng trạng thái.
3. Tạo `notes/tuan-4/bao-cao-data-driven.md` với bảng trạng thái 8 bước.
4. Chạy toàn bộ test lấy mốc: 222 test đạt. Chờ test xong mới sang ý 5.
5. Chạy nền bản đủ: `.venv\Scripts\python notes/tuan-4/tham_khao_uplift.py`. Nó ghi 7 CSV vào `data/interim/tuan-4/tham_khao/`, là **bản chuẩn để so ở các bước sau**. So với mục 4 của kế hoạch:
   - Số nhóm hàng nhỏ khác 976 hoặc số dòng khác 88.918: dữ liệu hoặc cách lọc đã khác. Tìm nguyên nhân trước khi đi tiếp.
   - β lệch dưới 0,05: bình thường. Lệch từ 0,05 trở lên: ghi lên đầu báo cáo, vẫn làm tiếp và lấy số trên máy này làm chuẩn.
6. Commit 3 file: `ke-hoach-data-driven.md`, `task-tu-dong-uplift.md`, `tham_khao_uplift.py`.

### Bước 1. Bảng tuần [Thịnh]: `src/data_driven/bang_tuan.py`

- Gồm `doc_causal`, `cua_hang_va_tuan`, `doc_trung_bay`, `them_cot`, `bang_tuan`. Cho truyền đường dẫn file để test được.
- Biến được đo là `ds`, lượng mua tính bằng tiền theo giá gốc. `n` (số hộ mua) chỉ dùng làm trọng số và để so sánh.
- Ra: `data/interim/tuan-4/bang_tuan.parquet` (không commit), lưu bản **chưa lọc** 85% số tuần vì phần độ nhạy cần 70%.
- Xong khi: sau khi lọc 85% còn đúng 976 nhóm hàng nhỏ, 88.918 dòng.
- Test, trong `tests/test_uplift_double_ml.py`:
  - Đọc từng khối nhỏ (ví dụ 3 dòng một khối) cho cùng kết quả với đọc cả file rồi bỏ dòng trùng, kể cả khi hai dòng trùng nằm ở hai khối.
  - Tuần không liền nhau thì `d_sau` và các cột `d_truoc_k` là NaN.

### Bước 2. Double ML [Thịnh]: `src/data_driven/uplift_giam_gia.py`

- Gồm mọi hàm ở phần 2 của script: `phan_du`, `uoc_luong`, `gop_trung_vi`, `bang_uplift`, `khac_giua_phan_khuc`, `hoi_quy_thang`, `anh_huong`, `trung_binh_theo_doanh_so`, `trong_so_theo_phuong_sai`, `do_ca_nhom_hang`, `doi_chieu_econml`, `do_nhay_beta`.
- Ra (commit): `uplift_nhom_hang.csv`, `uplift_do_nhay_beta.csv`, `uplift_khac_phan_khuc.csv`, mỗi file 9 dòng.
- Xong khi: mọi ô số lệch CSV chuẩn không quá 1e-6 (tính theo tỷ lệ), mọi ô chữ giống hệt.
- Không nhóm hàng nào được giữ thì báo lỗi rõ ràng, không để chương trình sập ở bước sau.
- Test, cùng file với bước 1. Hàm `du_lieu_gia` để ở `tests/uplift_gia.py`. Các ngưỡng dưới đây đã thử với seed 0, 1, 2:
  - β thật là −1,2 và −0,6: Double ML (`mo_hinh=("GB",)`, 1 lần chia) lệch dưới 0,10; hồi quy thẳng không kiểm soát lệch trên 0,5.
  - Giả dược: |β| dưới 0,05.
  - Đo bằng số hộ mua (`n`) thay cho tiền (`ds`) thì |β| nhỏ hơn rõ, dưới 75% của bản đo bằng tiền.
  - `khac_giua_phan_khuc`: đặt At Risk lệch −0,6 ở rau quả thì p của rau quả dưới 0,01 và độ lệch ước lượng của At Risk từ −0,75 đến −0,3.
  - Không nhóm hàng nhỏ nào nằm ở cả phần học và phần thử.
  - `gop_trung_vi`: tính tay với 3 lần chia. Đầu vào không có NaN thì đầu ra không có NaN.
  - `uplift(0) = 0`; với β < 0 thì uplift tăng theo mức giảm.

### Bước 3. Đánh giá và PROMETHEE [Sinh]: `src/model_driven/evaluation_uplift.py`, `src/model_driven/promethee_chung.py`

- `evaluation_uplift.py` gồm `gio_theo_nhom`, `bang_danh_gia`. `promethee_chung.py` gồm `nguong`, `xep_hang_chung`, `hang_1`, `khoang_ngan_sach`, `promethee_v`.
- Gọi `promethee.chay_promethee`, không viết lại công thức. Chỉ xét ưu đãi loại C thuộc nhóm hàng có `giu = True`.
- Ra (commit): `uplift_xep_hang.csv` (mỗi dòng một cặp phân khúc × ưu đãi: 3 tiêu chí, chi phí, φ, hạng), `uplift_nguong.csv`, `uplift_phan_bo.csv` (5 mức ngân sách cách đều).
- Ra (**không commit**): `data/processed/ho/phan_bo_uplift.csv`, cột `muc, household_key, segment, offer_id`.
- Bộ ưu đãi vẫn thay được: đổi hai CSV của Thịnh là chạy, không sửa code.
- Xong khi: khớp CSV chuẩn như bước 2; tổng φ bằng 0 (sai số 1e-9).
- Test, trong `tests/test_uplift_promethee.py`:
  - Bảng 2 phân khúc × 2 nhóm hàng tính tay: đúng cả 3 tiêu chí và chi phí đợt.
  - Truyền ngưỡng cố định thì thêm một phương án cực lớn không làm đổi q, p.
  - PROMETHEE V: mỗi phân khúc đúng 1 ưu đãi, chi phí không vượt B, kết quả bằng cách thử hết mọi tổ hợp trên bảng nhỏ; B quá nhỏ thì trả về None.
  - Không hộ nào có 2 ưu đãi trong cùng một mức ngân sách.

### Bước 4. Độ nhạy và lệnh chạy cả luồng [Sinh]: `src/model_driven/do_nhay_uplift.py`, `src/run_uplift.py`

- `do_nhay_uplift.py` gồm phần 5 của script. Ngưỡng q, p **giữ nguyên của bảng chính**, trừ các dòng ghi rõ là đổi ngưỡng.
- Ra (commit): `uplift_do_nhay_hang.csv`.
- `run_uplift.py` theo đúng kiểu `run_tuan4.py`: chạy lần lượt bước 1 đến 4, mỗi bước một tiến trình, có `--tu N` và `--nhanh`, dừng ngay nếu một bước lỗi.
- Xong khi: khớp CSV chuẩn như bước 2. Bước này xong thì viết ngay bản nháp phần kết quả trong báo cáo.

### Bước 5. Báo cáo kết quả: `docs/tuan-4-uplift-ket-qua.md`

Người đọc là cô và Thịnh. Cô hay hỏi "con số này lấy từ đâu", nên mỗi số phải có nhãn và nguồn. Mọi con số lấy từ CSV do code sinh ra. Gồm:

1. Tóm tắt 5 dòng: câu hỏi, cách làm, kết quả, mức tin cậy, chỗ yếu nhất.
2. Luồng DSS lai (hình ở mục 1 của kế hoạch), phần nào data-driven, phần nào model-driven.
3. Vì sao Double ML, so với X-learner và DR-learner tuần 3 (số Qini lấy từ `data/processed/results.csv`).
4. Bảng "Con số này từ đâu ra": từ mục 2.3 của kế hoạch, thêm một cột "Tính bằng lệnh nào".
5. Công thức, và **một ví dụ tính tay từng bước** cho ưu đãi hạng 1 của Champions: từ β ra k, ra uplift theo % giỏ, ra chi phí, ra USD.
6. Uplift theo nhóm hàng: khoảng tin cậy, giả dược, giữ hay loại, vì sao loại.
7. Xếp hạng: bảng 6 phân khúc với hạng 1, 2, 3 kèm φ; các ưu đãi ngang hạng 1.
8. Phân bổ: bảng 5 mức ngân sách, ghi rõ 5 mức chỉ để minh họa vì ngân sách do người dùng nhập.
9. Độ nhạy: β theo cách làm khác, 66 bộ trọng số, 200 lần lấy mẫu β, các cấu hình. Nói thẳng ưu đãi nào vững, ưu đãi nào không.
10. Uplift có khác nhau giữa các phân khúc không.
11. Giới hạn: đủ 9 điểm ở mục 5 của kế hoạch.
12. Tài liệu tham khảo.

### Bước 6. Trang giao diện [Sinh]: `app/trang/9_uplift_promethee.py`

- Thêm vào `st.navigation`, tên "Uplift và xếp hạng ưu đãi". Đổi tên trang 8 thành "Xếp hạng ưu đãi (bản cũ)". Trang mặc định giữ nguyên.
- Theo mẫu trang 8: chỉ đọc bảng tổng hợp, đổi thư mục bằng biến môi trường `DSS_TUAN4_DATA`, thiếu file thì gọi `cm.chua_co(...)` với lệnh `python -m src.run_uplift`, tính toán gọi hàm trong `src/`, khóa widget bắt đầu bằng `t4u_`, có dòng ghi thanh bên không ảnh hưởng trang này.
- Nội dung từ trên xuống:
  1. Uplift theo nhóm hàng: biểu đồ khoảng tin cậy 95% ở mức 20%, nhóm bị loại tô xám và ghi lý do (ví dụ "trượt giả dược").
  2. Ba thanh trọng số, nút "Về mặc định Rajković", dòng ghi q, p đang dùng.
  3. Xếp hạng trong từng phân khúc, tô hạng 1 và các ưu đãi ngang hạng 1. Tên ưu đãi tự ghép từ nhóm hàng và mức giảm, ví dụ "Giảm 20% thịt, hải sản", không lấy từ file của Thịnh.
  4. Ô nhập ngân sách (USD) cho một đợt 39 ngày. Hiện mức thấp nhất và mức đủ cho mọi phân khúc nhận hạng 1, tính lại theo trọng số đang chọn. Bảng phân bổ: phân khúc, ưu đãi, số hộ, chi phí, tiền mua thêm. Ngân sách thiếu thì báo cần ít nhất bao nhiêu.
  5. Mục mở rộng "Các con số từ đâu ra".
- Test bằng AppTest trong `tests/test_uplift_app.py`, trên bảng giả: trang chạy không lỗi; đổi trọng số thì hạng đổi; ngân sách thiếu thì báo rõ; thiếu file thì báo rõ; mọi khóa widget bắt đầu bằng `t4u_`.

### Bước 7. Kết thúc

1. Chạy `python -m src.run_uplift` bản đủ từ đầu. `git status` phải cho thấy không CSV nào đổi so với bản đã commit (khác ở chữ số thứ 9 trở đi thì coi như không đổi).
2. Chạy toàn bộ test.
3. `CLAUDE.MD`: thêm lệnh, module mới, file cần đọc; đổi mục "Đang làm" sang luồng uplift; đổi câu "Không sửa thuật toán trong `src/data_driven/`" thành "Không sửa `features.py`, `run.py` trong `src/data_driven/`". Không viết lại cả file.
4. `notes/cau-hoi-mo.md`: Q3 và Q4 đã có lời đáp (PROMETHEE V là phần chính, mỗi phân khúc đúng 1 ưu đãi nên φ âm vẫn được chọn khi cần), Q16 đã có nguồn X-learner, DR-learner, còn thiếu bài gốc Qini.
5. `docs/tuan-4-ket-qua.md`: thêm một dòng ở đầu, ghi đây là bản cũ và trỏ sang `docs/tuan-4-uplift-ket-qua.md`.
6. Kiểm tra danh sách file đã commit: không có dữ liệu gốc, file của Thịnh hay file có `household_key`.
7. Hoàn thiện `bao-cao-data-driven.md`, commit lần cuối.

## 5. `bao-cao-data-driven.md`

Mình đọc file này đầu tiên. Viết tiếng Việt dễ hiểu, 1 đến 2 trang, **luôn có** kể cả khi chưa xong hết:

1. **Tóm tắt:** 3 đến 5 câu, xong tới đâu, kết quả chính là gì, có gì khác kế hoạch.
2. **Bảng trạng thái:** bước, xong / một phần / kẹt / chưa làm, commit, ghi chú.
3. **Kết quả:** bảng uplift 9 nhóm hàng; hạng 1, 2, 3 của 6 phân khúc; phân bổ 5 mức ngân sách.
4. **Chỗ cần cẩn thận:** kết quả nào chưa chắc và vì sao. Số nào khác kế hoạch thì ghi cả hai.
5. **Agent tự quyết định:** từng quyết định và lý do.
6. **Cần Sinh quyết định, hỏi Thịnh, hỏi cô:** ba danh sách ngắn.
7. **Test và cách chạy lại.**
8. **Việc còn lại**, theo thứ tự ưu tiên.

## 6. Hoàn thành khi

- Test cũ và mới đều đạt.
- `python -m src.run_uplift` chạy từ dữ liệu gốc đến bảng phân bổ, số khớp CSV chuẩn.
- Có `docs/tuan-4-uplift-ket-qua.md` và `notes/tuan-4/bao-cao-data-driven.md`.
- Không file cấm nào bị commit, chưa push gì.

Nếu hết thời gian hoặc hạn mức: bỏ bước 6 trước, rồi rút gọn bước 4 (bỏ các cấu hình phụ). Không bỏ báo cáo.
