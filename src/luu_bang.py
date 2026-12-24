"""Ghi và đọc các bảng của luồng uplift (Double ML -> PROMETHEE). Dùng chung cho src/data_driven và src/model_driven.

Bản đủ: bảng tổng hợp vào data/processed/tuan-4/, file trung gian vào data/interim/tuan-4/.
Bản --nhanh: tất cả vào data/interim/tuan-4/nhanh/, không ghi đè bản đủ.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from src.paths import DATA_HO, DATA_T4, DATA_T4_NHANH, DATA_T4_TAM, tao_thu_muc


def tham_so_dong_lenh(mo_ta: str | None) -> bool:
    """Đọc dòng lệnh của một bước, trả về có --nhanh hay không. Tạo sẵn thư mục đầu ra."""
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=mo_ta, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nhanh", action="store_true", help="1 mô hình học, 1 lần chia, bỏ độ nhạy của beta: chỉ để thử luồng")
    nhanh = ap.parse_args().nhanh
    tao_thu_muc()
    DATA_T4_NHANH.mkdir(parents=True, exist_ok=True)
    return nhanh


def thu_muc_bang(nhanh: bool = False) -> Path:
    """Bảng tổng hợp, không có household_key."""
    return DATA_T4_NHANH if nhanh else DATA_T4


def thu_muc_tam(nhanh: bool = False) -> Path:
    """File trung gian, không commit."""
    return DATA_T4_NHANH if nhanh else DATA_T4_TAM


def thu_muc_ho(nhanh: bool = False) -> Path:
    """Kết quả từng hộ (có household_key), không commit."""
    return DATA_T4_NHANH if nhanh else DATA_HO


def ghi(d: pd.DataFrame, ten: str, thu_muc: Path) -> None:
    """Ghi 10 chữ số: chạy đa luồng làm chữ số thứ 15-16 đổi giữa hai lần chạy, ghi đủ thì git luôn báo file thay đổi."""
    d.to_csv(Path(thu_muc) / f"{ten}.csv", index=d.index.name is not None, encoding="utf-8-sig", float_format="%.10g")


def _co(p: Path, lenh: str) -> Path:
    if not p.exists():
        raise FileNotFoundError(f"Không thấy {p}. Chạy: {lenh}")
    return p


def doc(ten: str, thu_muc: Path, lenh: str, chi_so: str | None = None) -> pd.DataFrame:
    """Đọc lại bảng do ghi() tạo. chi_so: cột làm chỉ số (nhom, tieu_chi)."""
    d = pd.read_csv(_co(Path(thu_muc) / f"{ten}.csv", lenh), encoding="utf-8-sig")
    return d.set_index(chi_so) if chi_so else d


def doc_tam(ten: str, thu_muc: Path, lenh: str) -> pd.DataFrame:
    return pd.read_parquet(_co(Path(thu_muc) / f"{ten}.parquet", lenh))
