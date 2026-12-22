# data/raw: dữ liệu Dunnhumby "The Complete Journey" (KHÔNG commit)

Repo public: dữ liệu gốc bị `.gitignore` chặn và **không được commit**. Mỗi người tự chép 8 CSV vào `data/raw/dunnhumby/`.
Code đọc qua `src/dunnhumby.py`, đường dẫn lấy từ `DATA_DUNNHUMBY` trong `src/paths.py`.

| File trong `data/raw/dunnhumby/` | Dùng ở đâu |
|---|---|
| `transaction_data.csv` (~135 MB) | `dunnhumby.doc_giao_dich()`; chỉ đọc cột cần, giảm giá đổi sang số dương |
| `campaign_table.csv` | `dunnhumby.doc_tat_ca()`, `src/data_driven/features.py` |
| `campaign_desc.csv` | `dunnhumby.doc_tat_ca()`, `src/data_driven/features.py` |
| `coupon.csv` | `dunnhumby.doc_tat_ca()` |
| `coupon_redempt.csv` | `dunnhumby.doc_tat_ca()`, `src/data_driven/features.py` |
| `hh_demographic.csv` | đọc được bằng `dunnhumby.doc_bang()`, luồng chính chưa dùng |
| `product.csv` | đọc được bằng `dunnhumby.doc_bang()`, luồng chính chưa dùng |
| `causal_data.csv` (~660 MB) | không đọc |

Dữ liệu X5 của tuần 2 đã xóa khỏi máy ngày 22/12/2026 (xem `archive/x5_tuan2/README.md`).
