"""Uplift, bước 3a [Sinh]: ba tiêu chí cho mọi cặp phân khúc x ưu đãi, từ beta của Double ML. Nhãn: DATA.

Chạy từ gốc repo:  python -m src.model_driven.evaluation_uplift     (sau uplift_giam_gia)

Mục 3.7 của notes/tuan-4/ke-hoach-data-driven.md. Với phân khúc s, nhóm hàng c, mức giảm x, đặt k = (1 - x) ** beta_c = lượng mua khi
có ưu đãi chia cho lượng mua khi không có:
  uplift      (max)  tỷ trọng nhóm c trong các giỏ của s có mua c, nhân (k - 1)
  chi_phi     (min)  tỷ trọng x x x k, gồm cả phần giảm trên lượng mua thêm
  phu_hop     (max)  tỷ lệ hộ của s đã mua nhóm c trong 112 ngày cuối
  chi_phi_dot (USD)  chi tiêu của s cho c trong 112 ngày cuối, quy về một đợt ưu đãi, nhân x x k

Phương án: ưu đãi loại C (giảm theo nhóm hàng) thuộc nhóm hàng có giu = True trong uplift_nhom_hang.csv. Đổi bộ ưu đãi: thay hai file
CSV của Thịnh trong data/interim/dunnhumby_thinh/offer/ rồi chạy lại, không sửa code.

Đầu ra:
  data/interim/tuan-4/uplift_danh_gia.parquet   bảng phân khúc x ưu đãi - chỉ local
  data/interim/tuan-4/uplift_ho_mua.parquet     hộ nào đã mua nhóm hàng nào (household_key) - chỉ local
  data/processed/tuan-4/uplift_thong_so.csv     độ dài một đợt, cửa sổ, số chiến dịch: cho giao diện và báo cáo
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config as C
from src import dunnhumby as dh
from src import luu_bang as lb
from src.data_driven import uplift_giam_gia as ug
from src.model_driven import eligibility as el
from src.model_driven import evaluation as ev
from src.model_driven import segments_rfm6 as sg

LENH = "python -m src.model_driven.evaluation_uplift"


def gio_theo_nhom(tx: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(giỏ: tổng tiền, hộ, ngày, phân khúc; chi tiêu của từng giỏ theo nhóm hàng). tx cần cột nhom, segment."""
    gio = tx.groupby("BASKET_ID").agg(tong=("SALES_VALUE", "sum"), household_key=("household_key", "first"), DAY=("DAY", "first"),
                                      segment=("segment", "first"))
    gio["tong"] = gio["tong"].astype(float)
    return gio, tx.groupby(["BASKET_ID", "nhom"])["SALES_VALUE"].sum().astype(float).unstack(fill_value=0.0).reindex(gio.index)


def do_dai_dot(cd: pd.DataFrame) -> int:
    """Số ngày của một đợt ưu đãi = độ dài trung vị của các chiến dịch, làm tròn lên. DATA."""
    return int(np.ceil((cd["END_DAY"] - cd["START_DAY"] + 1).median()))


def chon_uu_dai(e: pd.DataFrame, giu: pd.Series) -> pd.DataFrame:
    """Ưu đãi giảm giá theo nhóm hàng, chỉ lấy nhóm hàng có uplift đo được. Trả về cột offer_id, nhom, x."""
    o = e[e["loai"] == "C"].drop_duplicates("offer_id")[["offer_id", "category", "x"]].rename(columns={"category": "nhom"})
    o = o[o["nhom"].isin(giu.index[giu.astype(bool)])]
    if o.empty:
        raise ValueError("Bộ ưu đãi không có ưu đãi giảm giá nào thuộc nhóm hàng được giữ: " + ", ".join(giu.index[giu]))
    return o


def bang_danh_gia(gio: pd.DataFrame, gc: pd.DataFrame, h: pd.DataFrame, beta: pd.Series | pd.DataFrame, uu_dai: pd.DataFrame,
                  ngay_dot: int, cua_so: int = C.T4_CUA_SO) -> tuple[pd.DataFrame, dict]:
    """uu_dai: cột offer_id, nhom, x. Trả về (bảng phân khúc x ưu đãi, {(phân khúc, nhóm hàng): tập hộ dùng được}).

    beta: một số cho mỗi nhóm hàng (bản chính), hoặc bảng nhóm hàng x phân khúc (chỉ dùng cho độ nhạy)."""
    gan, N, ra, ho = gio["DAY"] > gio["DAY"].max() - cua_so, h["segment"].value_counts(), [], {}
    for s in C.T4_SEG:
        for c in dict.fromkeys(uu_dai["nhom"]):
            m = (gio["segment"] == s) & (gio["tong"] > 0) & (gc[c] > 0)
            sh, S = gc.loc[m, c].sum() / gio.loc[m, "tong"].sum(), gc.loc[m & gan, c].sum() * ngay_dot / cua_so
            ho[s, c] = set(gio.loc[m & gan, "household_key"])
            for r in uu_dai[uu_dai["nhom"] == c].itertuples():
                k = (1 - r.x) ** (beta.loc[c, s] if isinstance(beta, pd.DataFrame) else beta[c])
                ra.append(dict(segment=s, offer_id=r.offer_id, nhom=c, x=r.x, ty_trong=sh, uplift=sh * (k - 1), chi_phi=sh * r.x * k,
                               phu_hop=len(ho[s, c]) / N[s], so_ho=int(N[s]), so_ho_nhan=len(ho[s, c]), chi_tieu_dot=S,
                               chi_phi_dot=S * r.x * k, mua_them_dot=S * (k - 1)))
    return pd.DataFrame(ra), ho


# ---------------------------------------------------------------------------- đọc dữ liệu và chạy
def bang_thong_so(cd: pd.DataFrame) -> pd.DataFrame:
    """Các số nền mà giao diện và báo cáo phải hiện, kèm nhãn căn cứ."""
    return pd.DataFrame([("ngay_dot", do_dai_dot(cd), "DATA", "số ngày một đợt ưu đãi = trung vị độ dài các chiến dịch, làm tròn lên"),
                         ("so_chien_dich", len(cd), "DATA", "số chiến dịch trong campaign_desc.csv"),
                         ("cua_so", C.T4_CUA_SO, "TAM", "cửa sổ gần đây (ngày), lấy theo file ưu đãi")],
                        columns=["thong_so", "gia_tri", "nhan", "y_nghia"])


def nap_du_lieu() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int]:
    """(giỏ, chi tiêu của giỏ theo nhóm hàng, phân khúc của hộ, số ngày một đợt)."""
    h = sg.doc_phan_khuc()
    tx = dh.doc_giao_dich(["household_key", "BASKET_ID", "DAY", "PRODUCT_ID", "SALES_VALUE"])
    gio, gc = gio_theo_nhom(ev.ghep_nhom_phan_khuc(tx, dh.doc_bang("product"), h))
    return gio, gc, h, do_dai_dot(dh.doc_bang("campaign_desc"))


def doc_uplift(nhanh: bool = False) -> pd.DataFrame:
    """Bảng uplift theo nhóm hàng, chỉ số là nhóm hàng. Đọc bản đủ chữ số, vì CSV làm tròn 10 chữ số thì q lệch ở chữ số thứ 6.
    Báo lỗi nếu không nhóm nào được giữ."""
    U = lb.doc_tam("uplift_nhom_hang", lb.thu_muc_tam(nhanh), ug.LENH)
    ug.kiem_tra_giu(U)
    return U


def main() -> None:
    nhanh = lb.tham_so_dong_lenh(__doc__)
    U, (gio, gc, h, ngay) = doc_uplift(nhanh), nap_du_lieu()
    o = chon_uu_dai(el.doc_uu_dai(), U["giu"])
    E, ho = bang_danh_gia(gio, gc, h, U["beta"], o, ngay)
    assert not E.isna().any().any(), "bảng đánh giá còn ô trống"
    E.to_parquet(lb.thu_muc_tam(nhanh) / "uplift_danh_gia.parquet", index=False)
    pd.DataFrame([(s, c, k) for (s, c), ds in ho.items() for k in sorted(ds)], columns=["segment", "nhom", "household_key"]).to_parquet(
        lb.thu_muc_tam(nhanh) / "uplift_ho_mua.parquet", index=False)
    lb.ghi(bang_thong_so(dh.doc_bang("campaign_desc")), "uplift_thong_so", lb.thu_muc_bang(nhanh))
    print(f"Giữ {o['nhom'].nunique()} nhóm hàng, {len(o)} ưu đãi: {', '.join(o['offer_id'])}. Một đợt = {ngay} ngày")
    print(E[E["segment"] == C.T4_SEG[0]].drop(columns=["segment"]).round(4).to_string(index=False))
    print(f"Đã lưu uplift_danh_gia.parquet ({len(E)} dòng), uplift_ho_mua.parquet (local), uplift_thong_so.csv")


if __name__ == "__main__":
    main()
