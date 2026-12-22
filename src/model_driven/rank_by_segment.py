"""Tuần 4, bước 4 (S5): PROMETHEE I, II, III xếp hạng ưu đãi, chạy RIÊNG cho từng phân khúc.

Chạy từ gốc repo:  python -m src.model_driven.rank_by_segment     (sau evaluation)

Phương án = các ưu đãi hợp lệ, đang bật và có ít nhất một hộ dùng được. Công thức nằm trong promethee.py, file này chỉ
chuẩn bị ngưỡng và gọi chay_promethee (mục 5.3 của kế hoạch tuần 4).
  Hàm ưu tiên: Type V (linear) cho cả 3 tiêu chí; q = chênh lệch nhỏ nhất, p = chênh lệch lớn nhất giữa các phương án
  trong chính phân khúc đó. PAPER: Podvezko & Podviezko (2010).
  Trọng số mặc định PAPER: Rajković và cộng sự (2020).
KHÔNG so phi giữa các phân khúc: mỗi phân khúc có tập phương án và ngưỡng riêng.

Đầu ra (data/processed/tuan-4/):
  ranking_by_segment.csv   phi+, phi-, phi, hạng, khoảng PROMETHEE III, quan hệ với ưu đãi hạng 1
  thresholds.csv           q, p, trọng số của từng phân khúc và tiêu chí
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from src import config as C
from src.model_driven import promethee as pm
from src.paths import DATA_T4, tao_thu_muc

SAI_SO = pm.SAI_SO


def nguong(cot) -> tuple[float, float]:
    """(q, p) = (chênh lệch nhỏ nhất, chênh lệch lớn nhất) giữa các phương án. Cần ít nhất 2 phương án."""
    v = np.sort(np.asarray(cot, dtype=float))
    return float(np.diff(v).min()), float(v[-1] - v[0])


def _khong_phan_biet(d: np.ndarray) -> np.ndarray:
    """P_j = 0 với mọi cặp: dùng khi p = q, hàm linear không xác định (kế hoạch, mục 5.3)."""
    return np.zeros_like(d)


def xep_hang(d: pd.DataFrame, w=C.T4_W) -> tuple[pd.DataFrame, pd.DataFrame]:
    """d: các ưu đãi được xét của MỘT phân khúc. Trả về (bảng xếp hạng, bảng ngưỡng)."""
    d = d.reset_index(drop=True)
    n, w = len(d), pm.chuan_hoa_trong_so(w)
    ham, ng = [], []
    for j, c in enumerate(C.T4_TIEU_CHI):
        q, p = nguong(d[c]) if n >= 2 else (0.0, 0.0)
        bo = p - q <= SAI_SO
        ham.append(_khong_phan_biet if bo else {"loai": "linear", "q": q, "p": p})
        ng.append(dict(segment=d["segment"].iat[0], tieu_chi=c, huong=C.T4_HUONG[j], ham="linear", q=q, p=p,
                       trong_so=w[j], so_uu_dai=n, bo_qua=bo, nhan="PAPER"))
    if n == 1:   # chỉ còn một ưu đãi thì không có gì để so: đứng hạng 1, phi = 0
        d = d.assign(phi_cong=0.0, phi_tru=0.0, phi=0.0, hang=1, can_duoi=0.0, can_tren=0.0)
        qh_I = qh_III = np.full((1, 1), "", dtype=object)
    else:
        kq = pm.chay_promethee(d[C.T4_TIEU_CHI].to_numpy(), C.T4_HUONG, w, ham, C.ALPHA, C.KIEU_SIGMA)
        d = d.assign(phi_cong=kq["phi_cong"], phi_tru=kq["phi_tru"], phi=kq["phi"], hang=kq["hang_II"],
                     can_duoi=kq["can_duoi"], can_tren=kq["can_tren"])
        qh_I, qh_III = kq["quan_he_I"], kq["quan_he_III"]
    dau = d.loc[d["hang"] == 1, "offer_id"].idxmin() if n > 1 else 0   # nhiều ưu đãi cùng hạng 1: lấy mã nhỏ hơn
    d["ngang_hang_1"] = [i == dau or qh_III[dau, i] == "I" for i in range(n)]
    d["khong_so_sanh_voi_hang_1"] = [i != dau and qh_I[dau, i] == "R" for i in range(n)]
    return d.sort_values(["hang", "offer_id"]).reset_index(drop=True), pd.DataFrame(ng)


def loc_phuong_an(E: pd.DataFrame, cot: str = C.T4_COT_HOP_LE, loai=C.T4_LOAI_BAT) -> pd.DataFrame:
    """Ưu đãi hợp lệ theo cột `cot`, thuộc loại đang bật, và có hộ dùng được."""
    return E[(E[cot] == 1) & E["loai"].isin(list(loai)) & (E["so_ho_dung_duoc"] > 0)]


def xep_hang_tat_ca(E: pd.DataFrame, w=C.T4_W, cot: str = C.T4_COT_HOP_LE,
                    loai=C.T4_LOAI_BAT) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Xếp hạng từng phân khúc. Phân khúc không còn ưu đãi nào thì không có dòng trong kết quả."""
    E = loc_phuong_an(E, cot, loai)
    kq = [xep_hang(E[E["segment"] == s], w) for s in C.T4_SEG if (E["segment"] == s).any()]
    if not kq:
        raise ValueError("Không còn ưu đãi hợp lệ nào ở mọi phân khúc")
    return pd.concat([a for a, _ in kq], ignore_index=True), pd.concat([b for _, b in kq], ignore_index=True)


def uu_dai_hang_1(R: pd.DataFrame) -> pd.DataFrame:
    """Một dòng cho mỗi phân khúc. R đã sắp theo (hạng, mã) nên trùng hạng 1 thì lấy mã nhỏ hơn; so_hang_1 ghi số ưu
    đãi cùng hạng 1."""
    top = R[R["hang"] == 1]
    dem = top.groupby("segment")["offer_id"].size()
    top = top.drop_duplicates("segment")
    return top.assign(so_hang_1=top["segment"].map(dem)).reset_index(drop=True)


def cap_khong_so_sanh(d: pd.DataFrame, top: int = 5) -> list[tuple[str, str]]:
    """PROMETHEE I: các cặp không so sánh được (R) trong `top` hạng đầu của MỘT phân khúc (d đã sắp theo hạng)."""
    t = d.head(top)
    M = pm.ma_tran_quan_he_I(t["phi_cong"], t["phi_tru"])
    ma = t["offer_id"].tolist()
    return [(ma[a], ma[b]) for a in range(len(ma)) for b in range(a + 1, len(ma)) if M[a, b] == "R"]


def canh_bao(ng: pd.DataFrame) -> list[str]:
    """Tiêu chí bị bỏ qua vì không phân biệt được các ưu đãi (p = q)."""
    return [f"{s}: tiêu chí {C.T4_TEN_TIEU_CHI[c]} không phân biệt được các ưu đãi (p = q), đã bỏ qua"
            for s, c in ng.loc[ng["bo_qua"] & (ng["so_uu_dai"] > 1), ["segment", "tieu_chi"]].to_numpy()]


def doc_bang_danh_gia(thu_muc=DATA_T4) -> pd.DataFrame:
    p = thu_muc / "evaluation_table.csv"
    if not p.exists():
        raise FileNotFoundError(f"Không thấy {p}. Chạy: python -m src.model_driven.evaluation")
    return pd.read_csv(p, encoding="utf-8-sig")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    tao_thu_muc()
    R, ng = xep_hang_tat_ca(doc_bang_danh_gia())
    R.drop(columns=["eligible", "eligible_v2"]).to_csv(DATA_T4 / "ranking_by_segment.csv", index=False, encoding="utf-8-sig")
    ng.to_csv(DATA_T4 / "thresholds.csv", index=False, encoding="utf-8-sig")
    for s in C.T4_SEG:
        d = R[R["segment"] == s]
        print(f"\n{s}: {len(d)} ưu đãi, tổng phi = {d['phi'].sum():.1e}")
        print(d.head(5)[["hang", "offer_id", "g1_effect", "g2_cost", "g3_fit", "phi_cong", "phi_tru", "phi"]]
              .round(4).to_string(index=False))
        print("  ngang hạng 1 (PROMETHEE III):", ", ".join(d.loc[d["ngang_hang_1"], "offer_id"]))
        print("  cặp không so sánh được trong 5 hạng đầu (PROMETHEE I):",
              ", ".join("-".join(c) for c in cap_khong_so_sanh(d)) or "không có")
    trung = uu_dai_hang_1(R).query("so_hang_1 > 1")
    print("\nPhân khúc có nhiều ưu đãi cùng hạng 1:", ", ".join(trung["segment"]) or "không có")
    for c in canh_bao(ng):
        print("CẢNH BÁO", c)
    print("Đã lưu ranking_by_segment.csv, thresholds.csv")


if __name__ == "__main__":
    main()
