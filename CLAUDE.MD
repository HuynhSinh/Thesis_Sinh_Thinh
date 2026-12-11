# Khóa luận: DSS phân bổ ưu đãi khách hàng

## Đề tài
"Xây dựng hệ thống hỗ trợ ra quyết định phân bổ ưu đãi khách hàng dựa trên học máy nhân quả và phương pháp vượt trội đa tiêu chí"

- Nhóm 2 người: **Sinh** và **Thịnh**. Khi chia việc, ghi rõ tên người làm.
- Thời hạn: khoảng 5 tháng, tính từ cuối 11/2026.
- Giai đoạn hiện tại: tìm hiểu lý thuyết, chuẩn bị cụ thể hóa PROMETHEE.

## Các quyết định đã chốt
- Hybrid DSS: **data-driven** (causal ML / uplift modeling) chạy trước, sau đó đến **model-driven** (PROMETHEE).
- Hệ thống làm dưới dạng **web app**.

## Yêu cầu của giảng viên hướng dẫn (cô)
- Phần model-driven phải dùng **PROMETHEE I / II / III**.
- Cần trình bày cụ thể:
  1. Cách áp dụng PROMETHEE trên giao diện (người dùng nhập gì, xem gì).
  2. Các kiểu dữ liệu cần dùng (đầu vào, đầu ra, trọng số, hàm ưu tiên).
  3. Kiến trúc phần mềm và nền tảng đã chọn (web), kèm lý do chọn.

## Cấu trúc thư mục
- `references/pdf/` chứa PDF gốc (sách và bài báo cô gửi). Không commit lên Git.
- `references/md/` chứa bản text/markdown chuyển từ PDF. Ưu tiên đọc ở đây.
- `references/INDEX.md` là mục lục: mỗi tài liệu nói về gì, chương và trang nào liên quan.
- `notes/` chứa kiến thức nhóm đã tìm hiểu, mỗi chủ đề một file.
- `docs/` chứa bản thảo các chương báo cáo.
- `src/` chứa code (giai đoạn sau).
- `data/` chứa dữ liệu mẫu.

## Quy tắc làm việc
- Trả lời bằng tiếng Việt. Giữ thuật ngữ chuyên môn bằng tiếng Anh khi cần, ví dụ: preference function, net flow, uplift, CATE.
- Trước khi trả lời về lý thuyết, xem `notes/` và `references/INDEX.md` trước.
- Khi nêu kiến thức từ tài liệu, ghi nguồn theo dạng `(tên file, tr. X)`. Không bịa nguồn hay số trang.
- Tách rõ nội dung **lấy từ tài liệu** và nội dung **đề xuất hoặc suy luận** của Claude.
- Công thức viết bằng LaTeX (`$...$`). Ví dụ số dùng dữ liệu nhỏ, tính tay được, để kiểm tra lại.
- Phép tính PROMETHEE (flow, ranking) phải chạy bằng code để kiểm tra. Không tính nhẩm.
- Kết quả đã chốt thì lưu vào `notes/` hoặc `docs/` để buổi sau dùng tiếp.