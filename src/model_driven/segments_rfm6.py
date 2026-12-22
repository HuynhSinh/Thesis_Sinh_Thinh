"""Tuần 4, bước 1 (S2): chia khách thành 6 phân khúc RFM theo Hartmann (Klaviyo, 2023). Nhãn: PAPER.

Chạy từ gốc repo:  python -m src.model_driven.segments_rfm6

Cách chấm (kế hoạch tuần 4, mục 5.1), mốc T = DAY lớn nhất + 1:
  R = T - ngày mua cuối; F = số BASKET_ID khác nhau; M = tổng SALES_VALUE.
  Điểm F: a, b = phân vị 33, 66. F <= a -> 1; F <= max(a + 1, b) -> 2; còn lại 3.
  Điểm M: phân vị 33, 66; cao hơn thì điểm cao hơn.
  Điểm R: P50, P95 của "số ngày trung bình giữa hai lần mua" (chỉ các hộ mua từ 2 lần). R <= P50 -> 3; R <= P95 -> 2;
          còn lại 1.
  Ghép 3 điểm, tra bảng 27 tổ hợp (config.T4_SEGMENTS) ra 6 phân khúc.

Đầu ra:
  data/processed/ho/household_segment.csv        TỪNG HỘ (household_key) - chỉ local
  data/processed/tuan-4/segment_summary.csv      theo phân khúc: số hộ, trung vị R/F/M, % doanh thu
  data/processed/tuan-4/segment_cuts.csv         các mốc cắt
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from src import config as C
from src import dunnhumby as dh
from src.model_driven import rfm
from src.paths import DATA_HO, DATA_T4, tao_thu_muc


def diem_rfm6(h: pd.DataFrame, khoang: pd.Series) -> tuple[pd.DataFrame, dict]:
    """Điểm 1-3 và phân khúc từ recency_days, frequency, monetary. khoang: số ngày trung bình giữa hai lần mua của các
    hộ mua từ 2 lần (có thể rỗng: khi đó mọi hộ có cùng điểm R thấp nhất)."""
    h = h.copy()
    (r50, r95), (a, b) = C.T4_PHAN_VI_R, C.T4_PHAN_VI_FM
    cat = dict(r50=khoang.quantile(r50), r95=khoang.quantile(r95),
               f33=h["frequency"].quantile(a), f66=h["frequency"].quantile(b),
               m33=h["monetary"].quantile(a), m66=h["monetary"].quantile(b))
    h["r"] = np.where(h["recency_days"] <= cat["r50"], 3, np.where(h["recency_days"] <= cat["r95"], 2, 1))
    h["f"] = np.where(h["frequency"] <= cat["f33"], 1,
                      np.where(h["frequency"] <= max(cat["f33"] + 1, cat["f66"]), 2, 3))
    h["m"] = np.where(h["monetary"] <= cat["m33"], 1, np.where(h["monetary"] <= cat["m66"], 2, 3))
    h["rfm"] = h["r"].astype(str) + h["f"].astype(str) + h["m"].astype(str)
    h["segment"] = h["rfm"].map(C.T4_MA_SANG_NHOM)
    return h, cat


def phan_khuc(tx: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Giao dịch -> (bảng từng hộ có r, f, m, rfm, segment; các mốc cắt)."""
    ref = int(tx["DAY"].max()) + 1
    h = rfm.compute_rfm(tx, ref)[["household_key", "recency_days", "frequency", "monetary"]]
    ngay = tx.groupby("household_key")["DAY"].agg(["min", "max"])
    h = h.merge(ngay, left_on="household_key", right_index=True)
    du = h["frequency"] >= 2   # hộ chỉ mua 1 lần không có khoảng cách giữa hai lần mua
    khoang = (h["max"] - h["min"])[du] / (h["frequency"][du] - 1)
    return diem_rfm6(h.drop(columns=["min", "max"]), khoang)


def tom_tat(h: pd.DataFrame) -> pd.DataFrame:
    """Theo phân khúc, đủ 6 dòng kể cả phân khúc không có hộ nào."""
    g = h.groupby("segment")
    t = pd.DataFrame({
        "so_ho": g.size(), "recency_trung_vi": g["recency_days"].median(), "frequency_trung_vi": g["frequency"].median(),
        "monetary_trung_vi": g["monetary"].median(), "doanh_thu": g["monetary"].sum(),
    }).reindex(C.T4_SEG)
    t["so_ho"] = t["so_ho"].fillna(0).astype(int)
    t["doanh_thu"] = t["doanh_thu"].fillna(0.0)
    t.insert(1, "ty_le_ho", t["so_ho"] / len(h))
    t["ty_le_doanh_thu"] = t["doanh_thu"] / t["doanh_thu"].sum()
    t["to_hop_rfm"] = [C.T4_SEGMENTS[s] for s in t.index]
    t["nhan"] = "PAPER"
    return t.rename_axis("segment").reset_index()


def bang_moc_cat(cat: dict) -> pd.DataFrame:
    mo_ta = {"r50": ("R", "R <= mốc này được 3 điểm (ngày)"), "r95": ("R", "R <= mốc này được 2 điểm (ngày)"),
             "f33": ("F", "F <= mốc này được 1 điểm (lần mua)"),
             "f66": ("F", "F <= max(f33 + 1, mốc này) được 2 điểm (lần mua)"),
             "m33": ("M", "M <= mốc này được 1 điểm (USD)"), "m66": ("M", "M <= mốc này được 2 điểm (USD)")}
    return pd.DataFrame([dict(moc=k, bien=mo_ta[k][0], gia_tri=float(v), y_nghia=mo_ta[k][1], nhan="PAPER")
                         for k, v in cat.items()])


def doc_phan_khuc() -> pd.DataFrame:
    """Đọc lại household_segment.csv cho các bước sau."""
    p = DATA_HO / "household_segment.csv"
    if not p.exists():
        raise FileNotFoundError(f"Không thấy {p}. Chạy: python -m src.model_driven.segments_rfm6")
    return pd.read_csv(p, encoding="utf-8-sig", dtype={"rfm": str})


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    tao_thu_muc()
    tx = dh.doc_giao_dich(["household_key", "BASKET_ID", "DAY", "SALES_VALUE"])
    h, cat = phan_khuc(tx)
    assert h["segment"].notna().all() and not h["household_key"].duplicated().any()
    t = tom_tat(h)
    h.to_csv(DATA_HO / "household_segment.csv", index=False, encoding="utf-8-sig")
    t.to_csv(DATA_T4 / "segment_summary.csv", index=False, encoding="utf-8-sig")
    bang_moc_cat(cat).to_csv(DATA_T4 / "segment_cuts.csv", index=False, encoding="utf-8-sig")
    print("Mốc cắt:", {k: round(float(v), 2) for k, v in cat.items()})
    print(t.drop(columns=["to_hop_rfm", "nhan"]).round(3).to_string(index=False))
    print(f"Tổng {len(h):,} hộ. Đã lưu household_segment.csv (local), segment_summary.csv, segment_cuts.csv")


if __name__ == "__main__":
    main()
