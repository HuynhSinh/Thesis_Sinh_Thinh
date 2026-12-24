# Câu hỏi mở

> Ngày 22/12/2026 đã bỏ Q1, Q2, Q5, Q6, Q7, Q8, Q9, Q13 (đã có lời đáp hoặc không còn liên quan); bản cũ xem trong Git. Các câu còn lại giữ nguyên số.
> Lập ngày 11/12/2026, khi tổng hợp ghi chú tuần 1. Cập nhật file này khi có câu trả lời: ghi ngày và người chốt, rồi chuyển kết quả vào file chủ đề tương ứng.
> Viết tắt: [Sinh], [W1] = `bao cao week1`, [KLC] = kết luận chung. Chi tiết của từng câu xem ở [promethee.md](promethee.md), [causal-ml-uplift.md](causal-ml-uplift.md), [dss-hybrid.md](dss-hybrid.md).

## A. Cần nhóm chốt (ảnh hưởng đến cả thiết kế)

**Q3. PROMETHEE V là phần chính hay chỉ là hướng mở rộng?**
- **Đã có lời đáp (25/12/2026):** là phần chính, dùng để chia ngân sách trong luồng uplift tuần 4. Xem mục 3.9 của [ke-hoach-data-driven.md](tuan-4/ke-hoach-data-driven.md) và `src/model_driven/promethee_chung.py`.

**Q4. Trong PROMETHEE V, xử lý các phương án có $\phi<0$ thế nào?**
- **Đã có lời đáp (25/12/2026):** mỗi phân khúc nhận **đúng 1** ưu đãi, nên phương án có $\phi<0$ vẫn được chọn khi cần. Ví dụ Inactive: mọi ưu đãi đều có $\phi<0$, mô hình vẫn chọn một ưu đãi cho phân khúc này.

## B. Cần hỏi cô

**Q10. PROMETHEE III.** Cô có tài liệu gốc không? Có thể là Brans, Mareschal & Vincke (1984), hoặc sách *PROMETHEE-GAIA* (Brans & Mareschal, 2002). Chương trong bộ tài liệu không trình bày phần này (promethee.pdf, tr. 168). Cần nguồn để chốt định nghĩa $\sigma$, tâm khoảng và giá trị $\alpha$ mặc định.
- *Cập nhật 11/12/2026 (Sinh):* code tạm dùng mặc định `kieu_sigma="n-1"`: tâm khoảng là $\phi(a)$, $\sigma$ tính trên $n-1$ phương án kia. Có tùy chọn `kieu_sigma="n"` theo cách ghi trong [promethee.md](promethee.md) mục 4. **Cần đối chiếu bài gốc Brans, Mareschal & Vincke (1984)** để chốt một trong hai cách. Trên ví dụ tay 4 phương án, hai cách cho cùng kết luận.

**Q11. Phạm vi "tự cài đặt PROMETHEE"** ([KLC], tr. 3):
- Chỉ phần flow và ranking, hay cả GAIA (PCA)?
- Bài toán 0–1 của PROMETHEE V có được dùng solver có sẵn (PuLP, OR-Tools) không?

**Q12. Có cần hỗ trợ nhiều nhà quản lý cùng quyết định (PROMETHEE GDSS, promethee.pdf, tr. 183–186) không?** Hay chỉ cần một người dùng?

## C. Cần tìm thêm nguồn (chưa có trong `references/`)

**Q14.** Nguồn cho mô hình DSS gồm 5 thành phần ([W1], tr. 1). Mô hình này không có trong iDSS; có thể lấy từ Turban et al.

**Q15.** Nguồn cho phân loại Persuadables / Sure Things / Lost Causes / Sleeping Dogs ([W1], tr. 3).

**Q16.** Nguồn cho các meta-learner và định nghĩa Qini/AUUC.
- *Cập nhật 25/12/2026:* đã có nguồn cho X-learner (Künzel và cộng sự 2019) và DR-learner (Kennedy 2023), xem mục 6 của [ke-hoach-data-driven.md](tuan-4/ke-hoach-data-driven.md). **Còn thiếu bài gốc cho Qini** (thường dẫn Radcliffe 2007, chưa mở được bản gốc). Chưa tìm nguồn cho S-learner, T-learner, Class Transformation, Uplift Tree/Forest: chỉ cần nếu khóa luận có nhắc tới.

**Q17.** Nguồn cho bảng so sánh ELECTRE và PROMETHEE, và cách phân loại MCDA thành trường phái "hàm giá trị" và "outranking" ([Sinh], tr. 4).

**Q18.** Nguồn về kiến trúc web cho DSS. Đây là yêu cầu số 3 của cô, và INDEX mục 4 đã ghi là lỗ hổng.

**Q19.** Kiểm tra lại bảng so sánh thư viện ([W1], tr. 4–5) trên tài liệu chính thức: giấy phép của EconML; Qini trong EconML (`econml.validate`); Causal Forest và Qini/AUUC trong CausalML.

**Q20.** Visual PROMETHEE có bản miễn phí cho học thuật không ([KLC], tr. 3)? Cần biết để dùng phần mềm này kiểm chứng phần tự cài đặt.

## D. Câu hỏi tuần 4

Xem mục 10 của `notes/tuan-4/ke-hoach-tuan-4.md`.
