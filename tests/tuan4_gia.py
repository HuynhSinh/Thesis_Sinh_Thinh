"""Dữ liệu giả dùng chung cho các test tuần 4 (không phải file test, pytest không tự chạy)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src import config as C

TRAN = dict(zip(C.T4_SEG, [15, 12, 10, 8, 5, 3]))


def uu_dai_5() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Bộ 5 ưu đãi, mã và mức giảm khác hẳn bộ của Thịnh. Đủ 4 loại D, C, P, F."""
    o = pd.DataFrame([
        ("X1", "Giảm 7%", "discount", None, 7.0, 15.0, None, None),
        ("X2", "Giảm 25% rau quả", "category", "Produce", 25.0, 15.0, None, None),
        ("X3", "Giảm 5% đồ uống", "category", "Beverages", 5.0, None, None, None),
        ("X4", "Gấp 4 điểm", "points", None, None, None, 4.0, None),
        ("X5", "Miễn phí giao", "freeship", None, None, 30.0, None, 5.0),
    ], columns=["offer_id", "offer_name", "offer_type", "category", "discount_pct", "min_basket_usd", "points_multiplier",
                "shipping_value_usd"])
    phi = {"X1": 0.07, "X2": 0.03, "X3": 0.006, "X4": 0.03, "X5": 0.09}
    e = pd.DataFrame([dict(segment=s, cap_pct=t, offer_id=i, offer_name="", offer_type=lo, cost_pct_of_basket=phi[i],
                           needs_category_purchase=int(lo == "category"),
                           eligible=int(lo in ("points", "freeship") or phi[i] * 100 <= t))
                      for s, t in TRAN.items() for i, lo in o[["offer_id", "offer_type"]].to_numpy()])
    return o, e


def ghi_uu_dai(thu_muc: Path, o: pd.DataFrame, e: pd.DataFrame) -> Path:
    thu_muc.mkdir(parents=True, exist_ok=True)
    o.to_csv(thu_muc / "offers.csv", index=False, encoding="utf-8-sig")
    e.to_csv(thu_muc / "offer_eligibility.csv", index=False, encoding="utf-8-sig")
    return thu_muc


def bang_danh_gia(n: int = 8, seed: int = 0) -> pd.DataFrame:
    """evaluation_table giả: 6 phân khúc x n ưu đãi, loại lần lượt C, D, P, F. Hiệu quả tăng theo chi phí, có nhiễu."""
    rng, rows = np.random.default_rng(seed), []
    for k, s in enumerate(C.T4_SEG):
        for i in range(n):
            loai = "CDPF"[i % 4]
            phi = 0.01 * (i + 1)
            rows.append(dict(
                segment=s, offer_id=f"{loai}{i + 1:02d}", offer_name=f"Ưu đãi {i + 1}", loai=loai, x=phi,
                g1_effect=phi * rng.uniform(1, 4), g2_cost=phi, g3_fit=rng.uniform(0.3, 1), uplift_category=np.nan,
                so_ho=100 + 10 * k, so_ho_dung_duoc=50 + i, gio_tb=rng.uniform(20, 70), eligible=1,
                eligible_v2=int(phi * 100 <= TRAN[s]), nhan_g1=C.T4_NHAN_G1[loai], nhan_g2=C.T4_NHAN_G2[loai],
                nhan_g3="DATA", source="test"))
    return pd.DataFrame(rows)
