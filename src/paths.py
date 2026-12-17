"""Đường dẫn dùng chung, tính theo gốc repo (không phụ thuộc thư mục hiện tại)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # src/paths.py -> gốc repo

DATA_RAW = ROOT / "data" / "raw"              # dữ liệu gốc X5, không đẩy lên GitHub
DATA_PROCESSED = ROOT / "data" / "processed"  # dữ liệu do code sinh ra
FIGURES = ROOT / "outputs" / "figures"
