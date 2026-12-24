"""Uplift, bước 4 [Sinh]: hạng 1 vững tới đâu khi đổi trọng số, beta, cửa sổ và ngưỡng.

Chạy từ gốc repo:  python -m src.model_driven.do_nhay_uplift     (sau promethee_chung)

  1. trong_so       66 bộ trọng số (lưới bước 0,1)
  2. lay_mau_beta   lấy mẫu lại beta 200 lần theo sai số chuẩn. PAPER: Krinsky & Robb (1986). Số lần: TAM
  3. cau_hinh       đổi cửa sổ, nhân p, chạy riêng từng phân khúc, và beta theo từng cách làm khác (uplift_do_nhay_beta.csv)
Ngưỡng q, p GIỮ NGUYÊN của bảng chính, trừ các dòng ghi rõ là đổi ngưỡng: q, p là sở thích của người quyết định (Brans & Mareschal
2005, tr. 171), không phải của dữ liệu. Có --nhanh thì bỏ các dòng "beta: ...", vì bản nhanh không tính độ nhạy của beta.

Đầu ra: data/processed/tuan-4/uplift_do_nhay_hang.csv, mỗi dòng: phép thử, cấu hình, phân khúc, ưu đãi đứng hạng 1, số lần / tổng số
lần, tương quan hạng với bản chính (tính trong từng phân khúc rồi lấy trung bình, chỉ có ở cau_hinh).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from src import config as C
from src import luu_bang as lb
from src.data_driven import uplift_giam_gia as ug
from src.model_driven import eligibility as el
from src.model_driven import evaluation_uplift as eu
from src.model_driven import promethee_chung as pc
from src.model_driven.sensitivity_segment import luoi_trong_so

LENH = "python -m src.model_driven.do_nhay_uplift"
SEG = C.T4_SEG
COT_NHAY = ["phep_thu", "cau_hinh", "segment", "offer_id", "so_lan", "tong_lan", "giong_ban_chinh"]


def dem(cac_top: list[pd.Series]) -> pd.DataFrame:
    """Số lần mỗi ưu đãi đứng hạng 1, theo phân khúc."""
    return pd.DataFrame({s: pd.Series([t[s] for t in cac_top]).value_counts() for s in SEG}).fillna(0).astype(int).sort_index()


def dem_dai(cac_top: list[pd.Series], phep_thu: str) -> pd.DataFrame:
    """Bảng dài: mỗi dòng là số lần một ưu đãi đứng hạng 1 trong một phân khúc."""
    d = dem(cac_top).rename_axis("offer_id").reset_index().melt("offer_id", var_name="segment", value_name="so_lan")
    return d[d["so_lan"] > 0].assign(phep_thu=phep_thu, cau_hinh="", tong_lan=len(cac_top), giong_ban_chinh=np.nan)[COT_NHAY]


def giong(G: pd.DataFrame, G_khac: pd.DataFrame) -> float:
    """Tương quan hạng Spearman với bản chính, tính trong từng phân khúc rồi lấy trung bình."""
    d = pd.concat([x.set_index(["segment", "offer_id"])["hang"] for x in (G, G_khac)], axis=1, keys=["a", "b"])
    return float(np.mean([spearmanr(x["a"], x["b"])[0] for _, x in d.groupby(level="segment")]))


def thu_trong_so(E: pd.DataFrame, ng: dict) -> list[pd.Series]:
    return [pc.hang_1(pc.xep_hang_chung(E, w, ng)) for w in luoi_trong_so()]


def thu_lay_mau_beta(E: pd.DataFrame, U: pd.DataFrame, ng: dict, so_lan: int = C.T4_SO_LAN_LAY_MAU) -> list[pd.Series]:
    """Lấy mẫu beta theo sai số chuẩn. PAPER: Krinsky & Robb (1986)."""
    rng, tops = np.random.default_rng(C.SEED), []
    for _ in range(so_lan):
        k = (1 - E["x"]) ** E["nhom"].map(U["beta"] + rng.normal(size=len(U)) * U["se"])
        tops.append(pc.hang_1(pc.xep_hang_chung(E.assign(uplift=E["ty_trong"] * (k - 1), chi_phi=E["ty_trong"] * E["x"] * k), ng=ng)))
    return tops


def cac_cau_hinh(G, E, ng, U, danh_gia, K=None, L=None) -> dict[str, pd.DataFrame]:
    """{tên cấu hình: bảng xếp hạng}. danh_gia(beta, cua_so) trả về bảng đánh giá mới. K, L: bảng beta theo cách làm khác và theo phân
    khúc, để None thì bỏ các cấu hình đó."""
    ch = {"bản chính": G}
    ch |= {f"cửa sổ {n} ngày": pc.xep_hang_chung(danh_gia(U["beta"], n), ng=ng) for n in C.T4U_CUA_SO_THU}
    ch |= {f"p nhân {m}": pc.xep_hang_chung(E, ng={c: (q, p * m) for c, (q, p) in ng.items()}) for m in C.T4U_NHAN_P}
    ch["chạy riêng từng phân khúc, ngưỡng chung"] = pd.concat([pc.xep_hang_chung(E[E["segment"] == s], ng=ng) for s in SEG])
    ch["chạy riêng từng phân khúc, ngưỡng riêng"] = pd.concat([pc.xep_hang_chung(E[E["segment"] == s]) for s in SEG])
    if K is not None:
        ch |= {f"beta: {ten}": pc.xep_hang_chung(danh_gia(K[ten], C.T4_CUA_SO), ng=ng) for ten in C.T4U_BETA_THU}
    if L is not None:
        E_pk = danh_gia(pd.DataFrame({s: U["beta"] + L[f"lech_{s}"] for s in SEG}), C.T4_CUA_SO)
        ch["beta: riêng từng phân khúc"] = pc.xep_hang_chung(E_pk, ng=ng)
        ch["beta: riêng từng phân khúc, tính lại q và p"] = pc.xep_hang_chung(E_pk)   # cho thấy vì sao phải giữ nguyên ngưỡng
    return ch


def do_nhay_hang(G, E, ng, U, danh_gia, K=None, L=None, so_lan: int = C.T4_SO_LAN_LAY_MAU) -> pd.DataFrame:
    """Gộp ba phép thử thành một bảng dài. Ngưỡng q, p giữ nguyên của bản chính, trừ các dòng ghi rõ là đổi ngưỡng."""
    ra = [dem_dai(thu_trong_so(E, ng), "trong_so"), dem_dai(thu_lay_mau_beta(E, U, ng, so_lan), "lay_mau_beta")]
    for ten, k in cac_cau_hinh(G, E, ng, U, danh_gia, K, L).items():
        ra.append(pd.DataFrame(dict(phep_thu="cau_hinh", cau_hinh=ten, segment=SEG, offer_id=pc.hang_1(k).to_numpy(), so_lan=1, tong_lan=1,
                                    giong_ban_chinh=giong(G, k))))
    return pd.concat(ra, ignore_index=True)


def main() -> None:
    nhanh = lb.tham_so_dong_lenh(__doc__)
    ra, tam = lb.thu_muc_bang(nhanh), lb.thu_muc_tam(nhanh)
    pd.set_option("display.width", 220)
    U, ng = eu.doc_uplift(nhanh), pc.doc_nguong(nhanh)
    E, G = lb.doc_tam("uplift_danh_gia", tam, eu.LENH), lb.doc("uplift_xep_hang", ra, pc.LENH)
    K, L = (None, None) if nhanh else (lb.doc(t, ra, ug.LENH, "nhom") for t in ("uplift_do_nhay_beta", "uplift_khac_phan_khuc"))
    gio, gc, h, ngay = eu.nap_du_lieu()
    o = eu.chon_uu_dai(el.doc_uu_dai(), U["giu"])
    N = do_nhay_hang(G, E, ng, U, lambda b, n: eu.bang_danh_gia(gio, gc, h, b, o, ngay, n)[0], K, L)
    lb.ghi(N, "uplift_do_nhay_hang", ra)
    for ten in ("trong_so", "lay_mau_beta"):
        d = N[N["phep_thu"] == ten]
        print(f"\nHạng 1, {ten}, {d['tong_lan'].iloc[0]} lần\n",
              d.pivot(index="offer_id", columns="segment", values="so_lan")[SEG].fillna(0).astype(int).to_string())
    d = N[N["phep_thu"] == "cau_hinh"]
    print("\nHạng 1 theo cấu hình\n", d.pivot(index="cau_hinh", columns="segment", values="offer_id")[SEG].join(
        d.groupby("cau_hinh")["giong_ban_chinh"].first().round(2)).reindex(d["cau_hinh"].unique()).to_string())
    print("Đã lưu uplift_do_nhay_hang.csv")


if __name__ == "__main__":
    main()
