"""Tuần 4, bước 5 (S7): quy hoạch tuyến tính chia ngân sách cho 6 phân khúc.

Chạy từ gốc repo:  python -m src.model_driven.allocate_lp     (sau rank_by_segment)

Mỗi phân khúc chỉ gửi ưu đãi hạng 1 của nó (K = 1). Biến y_s >= 0 là số hộ được gửi (mục 5.4 của kế hoạch tuần 4):
    max   sum_s e_s y_s        e_s = g1_s x giỏ_s
    s.t.  sum_s c_s y_s <= B   c_s = g2_s x giỏ_s
          0 <= y_s <= số hộ dùng được ưu đãi của s
  - B = 25%, 50%, 75% của chi phí khi gửi cho mọi hộ dùng được (TAM: kịch bản).
  - Mỗi hộ dùng ưu đãi 1 lần (TAM). Vì K = 1 nên cận trên của y_s cũng bảo đảm không hộ nào nhận 2 ưu đãi.
  - Mục tiêu KHÔNG dùng tổng phi: phi khác thang giữa các phân khúc. Đây là điểm khác PROMETHEE V.
  - Với một ràng buộc ngân sách, nghiệm tương đương cấp tiền lần lượt theo tỷ số e/c = g1/g2 từ cao xuống. Năm phân khúc
    đầu có tỷ số gần bằng nhau, nên thứ tự được cấp tiền chưa đáng tin (xem sensitivity_beta.csv).
  - Làm tròn xuống số hộ, rồi trong mỗi phân khúc lấy các hộ có uplift tuần 3 cao nhất (TAM: Qini tuần 3 đang âm).

Đầu ra:
  data/processed/tuan-4/allocation_by_segment.csv    theo mức ngân sách và phân khúc
  data/processed/ho/allocation_tuan_4.csv            TỪNG HỘ (household_key) - chỉ local
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from src import config as C
from src.model_driven import rank_by_segment as rk
from src.paths import DATA_HO, DATA_T4, tao_thu_muc

COT_RA = ["ngan_sach", "B", "segment", "offer_id", "offer_name", "loai", "so_hang_1", "g1_effect", "g2_cost", "gio_tb",
          "e", "c", "ty_so_e_c", "so_ho", "so_ho_dung_duoc", "y_lp", "so_ho_gui", "chi_phi", "muc_tieu_lp", "nhan"]


def phan_bo(top: pd.DataFrame, ty_le: float) -> tuple[pd.DataFrame, float]:
    """top: ưu đãi hạng 1 của mỗi phân khúc (rank_by_segment.uu_dai_hang_1). Trả về (bảng phân bổ, B)."""
    if top["segment"].duplicated().any():
        raise ValueError("Mỗi phân khúc chỉ được có 1 ưu đãi (K = 1)")
    if ty_le < 0:
        raise ValueError("Tỷ lệ ngân sách phải không âm")
    t = top.reset_index(drop=True).copy()
    t["e"], t["c"] = t["g1_effect"] * t["gio_tb"], t["g2_cost"] * t["gio_tb"]
    t["ty_so_e_c"] = t["g1_effect"] / t["g2_cost"]
    B = ty_le * float((t["c"] * t["so_ho_dung_duoc"]).sum())
    kq = linprog(-t["e"].to_numpy(), A_ub=t["c"].to_numpy()[None, :], b_ub=[B],
                 bounds=[(0, u) for u in t["so_ho_dung_duoc"]], method="highs")
    if not kq.success:
        raise RuntimeError(f"linprog không giải được: {kq.message}")
    t["y_lp"] = np.clip(kq.x, 0, None)
    t["so_ho_gui"] = np.floor(kq.x + 1e-6).astype(int)   # 1e-6: tránh 801,9999999 bị làm tròn xuống 801
    t["chi_phi"] = t["so_ho_gui"] * t["c"]
    t["muc_tieu_lp"] = t["e"] * t["y_lp"]
    t["ngan_sach"], t["B"], t["nhan"] = ty_le, B, "TAM"
    return t, B


def chon_ho(t: pd.DataFrame, ho_theo_uu_dai: dict, uplift: pd.Series) -> pd.DataFrame:
    """Trong mỗi phân khúc, lấy so_ho_gui hộ có uplift cao nhất trong số hộ dùng được ưu đãi. TAM: Qini tuần 3 đang âm.
    Hộ không có số uplift xếp cuối; uplift bằng nhau thì lấy household_key nhỏ hơn."""
    u = uplift.to_dict()
    rows = []
    for r in t.itertuples(index=False):
        ho = sorted(ho_theo_uu_dai.get((r.segment, r.offer_id), ()), key=lambda k: (-u.get(k, -np.inf), k))[:r.so_ho_gui]
        rows += [dict(household_key=k, segment=r.segment, offer_id=r.offer_id, uplift_x=u.get(k, np.nan)) for k in ho]
    return pd.DataFrame(rows, columns=["household_key", "segment", "offer_id", "uplift_x"])


def phan_bo_cac_muc(top: pd.DataFrame, cac_ty_le=C.T4_NGAN_SACH) -> pd.DataFrame:
    return pd.concat([phan_bo(top, f)[0] for f in cac_ty_le], ignore_index=True)[COT_RA]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    tao_thu_muc()
    R, _ = rk.xep_hang_tat_ca(rk.doc_bang_danh_gia())
    top = rk.uu_dai_hang_1(R)
    A = phan_bo_cac_muc(top)
    A.to_csv(DATA_T4 / "allocation_by_segment.csv", index=False, encoding="utf-8-sig")
    for f, t in A.groupby("ngan_sach"):
        print(f"\nB = {f:.0%} = {t['B'].iat[0]:,.2f} USD, dùng {t['chi_phi'].sum():,.2f} USD")
        print(t[["segment", "offer_id", "ty_so_e_c", "so_ho_dung_duoc", "so_ho_gui", "chi_phi"]].round(2).to_string(index=False))
    trung = top[top["so_hang_1"] > 1]
    print("\nPhân khúc có nhiều ưu đãi cùng hạng 1 (đã lấy mã nhỏ hơn):", ", ".join(trung["segment"]) or "không có")

    f_uplift, f_ho = DATA_HO / "hh_uplift.csv", DATA_HO / "ho_dung_duoc.csv"
    if not f_uplift.exists():
        print("CHƯA chọn từng hộ: thiếu data/processed/ho/hh_uplift.csv (uplift tuần 3, tạo bằng python -m src.run_all)")
        return
    ho = {k: set(g) for k, g in pd.read_csv(f_ho, encoding="utf-8-sig").groupby(["segment", "offer_id"])["household_key"]}
    u = pd.read_csv(f_uplift, encoding="utf-8-sig").set_index("household_key")["uplift_x"]
    chon = pd.concat([chon_ho(t, ho, u).assign(ngan_sach=f) for f, t in A.groupby("ngan_sach")], ignore_index=True)
    assert len(chon) == A["so_ho_gui"].sum() and not chon.duplicated(["ngan_sach", "household_key"]).any()
    chon.to_csv(DATA_HO / "allocation_tuan_4.csv", index=False, encoding="utf-8-sig")
    print(f"Đã lưu allocation_by_segment.csv, allocation_tuan_4.csv ({len(chon):,} dòng, chỉ local)")


if __name__ == "__main__":
    main()
