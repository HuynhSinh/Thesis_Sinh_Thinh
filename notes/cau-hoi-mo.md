# Câu hỏi mở

> Ngày 22/12/2026 đã bỏ Q1, Q2, Q5, Q6, Q7, Q8, Q9, Q13 (đã có lời đáp hoặc không còn liên quan); bản cũ xem trong Git. Các câu còn lại giữ nguyên số.
> Lập ngày 11/12/2026, khi tổng hợp ghi chú tuần 1. Cập nhật file này khi có câu trả lời: ghi ngày và người chốt, rồi chuyển kết quả vào file chủ đề tương ứng.
> Viết tắt: [Sinh], [W1] = `bao cao week1`, [KLC] = kết luận chung. Chi tiết của từng câu xem ở [promethee.md](promethee.md), [causal-ml-uplift.md](causal-ml-uplift.md), [dss-hybrid.md](dss-hybrid.md).

## A. Cần nhóm chốt (ảnh hưởng đến cả thiết kế)

**Q3. PROMETHEE V là phần chính hay chỉ là hướng mở rộng?**
- [Sinh] (tr. 10) coi là phần chính; [KLC] (tr. 2) coi là mở rộng.
- 💡 Claude đề xuất đưa vào phần chính. Lý do: phân bổ lần lượt theo hạng bỏ qua chi phí, trong khi bài toán 0–1 nhỏ giải gần như tức thì.

**Q4. Trong PROMETHEE V, xử lý các phương án có $\phi<0$ thế nào?**
- Vì $\sum\phi=0$, bài toán $\max\sum\phi x$ không bao giờ chọn phương án có $\phi<0$, kể cả khi ngân sách còn thừa (xem [promethee.md](promethee.md) mục 6).
- Các hướng có thể chọn: so sánh với phương án "Không tặng" của từng phân khúc; thêm ràng buộc tiêu tối thiểu một phần ngân sách; hoặc chấp nhận hành vi này và giải thích trong báo cáo.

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

**Q16.** Nguồn cho các meta-learner (S, T, X, DR), Class Transformation, Uplift Tree/Forest và định nghĩa Qini/AUUC. Gợi ý: các tài liệu [1], [10], [15] trong danh mục tham khảo của Albert-Goldenberg.

**Q17.** Nguồn cho bảng so sánh ELECTRE và PROMETHEE, và cách phân loại MCDA thành trường phái "hàm giá trị" và "outranking" ([Sinh], tr. 4).

**Q18.** Nguồn về kiến trúc web cho DSS. Đây là yêu cầu số 3 của cô, và INDEX mục 4 đã ghi là lỗ hổng.

**Q19.** Kiểm tra lại bảng so sánh thư viện ([W1], tr. 4–5) trên tài liệu chính thức: giấy phép của EconML; Qini trong EconML (`econml.validate`); Causal Forest và Qini/AUUC trong CausalML.

**Q20.** Visual PROMETHEE có bản miễn phí cho học thuật không ([KLC], tr. 3)? Cần biết để dùng phần mềm này kiểm chứng phần tự cài đặt.

## D. Câu hỏi tuần 4

Xem mục 10 của `notes/tuan-4/ke-hoach-tuan-4.md`.
