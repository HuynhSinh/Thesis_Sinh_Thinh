"""Đường dẫn dùng chung, tính theo gốc repo (không phụ thuộc thư mục hiện tại)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # src/paths.py -> gốc repo

DATA_RAW = ROOT / "data" / "raw"                       # dữ liệu gốc, không đẩy lên GitHub
DATA_DUNNHUMBY = DATA_RAW / "dunnhumby"                # 8 CSV gốc Dunnhumby "The Complete Journey" (gitignore)
DATA_THINH = ROOT / "data" / "interim" / "dunnhumby_thinh"  # file trung gian của Thịnh (gitignore)
DATA_PROCESSED = ROOT / "data" / "processed"           # dữ liệu do code sinh ra; chỉ CSV tổng hợp được commit
DATA_HO = DATA_PROCESSED / "ho"                        # kết quả TỪNG HỘ (có household_key) - gitignore, chỉ để local
DATA_APP = DATA_PROCESSED / "app"                      # dữ liệu cho giao diện (có household_key) - gitignore
DATA_T4 = DATA_PROCESSED / "tuan-4"                    # bảng tổng hợp tuần 4, không có household_key - được commit
DATA_T4_TAM = ROOT / "data" / "interim" / "tuan-4"     # file trung gian tuần 4 (gần như file của Thịnh) - gitignore
DATA_T4_NHANH = DATA_T4_TAM / "nhanh"                  # đầu ra của src.run_uplift --nhanh, chỉ để thử luồng - gitignore
FIGURES = ROOT / "outputs" / "figures"


def tao_thu_muc() -> None:
    """Tạo các thư mục đầu ra nếu chưa có."""
    for d in (DATA_PROCESSED, DATA_HO, DATA_APP, DATA_T4, DATA_T4_TAM, FIGURES):
        d.mkdir(parents=True, exist_ok=True)
