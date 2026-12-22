"""Tuần 4, bước 3 (S4): bảng đánh giá 3 tiêu chí cho mọi cặp (phân khúc, ưu đãi).

Chạy từ gốc repo:  python -m src.model_driven.evaluation     (sau segments_rfm6 và eligibility)

Công thức ở mục 5.2 của notes/tuan-4/ke-hoach-tuan-4.md:
  g1_effect (max)  mức tăng mua ước tính, % giỏ hàng. Từ độ dốc beta của phân khúc s với nhóm hàng c:
                     C:       sh_c * (exp(beta_sc * x) - 1),  sh_c = cost_pct_of_basket / x
                     D, P, F: tổng trên 9 nhóm của w_sc * (exp(beta_sc * x) - 1)
  g2_cost   (min)  cost_pct_of_basket trong file ưu đãi
  g3_fit    (max)  % hộ của phân khúc dùng được ưu đãi trong 112 ngày cuối
g1 là TƯƠNG QUAN, chỉ dùng để xếp hạng: tuần giảm giá thường đi kèm trưng bày và tờ rơi, và đo ở mức sản phẩm nên gồm
cả khách đổi nhãn hàng. Không đọc là "% doanh thu tăng thật".

Chỗ thay số của Thịnh: nếu có data/interim/dunnhumby_thinh/offer/danh_gia_thay_the.csv với các cột
  segment, offer_id, g1_effect, uplift_category, cost_pct_of_basket, source
thì các ô KHÔNG trống trong đó được dùng thay cho số tự tính. Chi phí mới được thay ngay từ đầu vào, nên trần, x của F
và sh_c của C tính lại theo chi phí mới. Chưa có file thì bỏ qua.

Đầu ra:
  data/processed/tuan-4/beta.csv               54 dòng (6 phân khúc x 9 nhóm hàng)
  data/processed/tuan-4/evaluation_table.csv   mỗi dòng một cặp (phân khúc, ưu đãi), có nhãn căn cứ
  data/processed/ho/ho_dung_duoc.csv           hộ nào dùng được ưu đãi nào (household_key) - chỉ local
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src import config as C
from src import dunnhumby as dh
from src.model_driven import eligibility as el
from src.model_driven import segments_rfm6 as sg
from src.paths import DATA_HO, DATA_T4, tao_thu_muc

FILE_THAY_THE = el.THU_MUC_UU_DAI / "danh_gia_thay_the.csv"
COT_THAY_THE = ["segment", "offer_id", "g1_effect", "uplift_category", "cost_pct_of_basket", "source"]
NGUON_MAC_DINH = "nhóm tự tính từ Dunnhumby và offers.csv"
COT_RA = ["segment", "offer_id", "offer_name", "loai", "x", "g1_effect", "g2_cost", "g3_fit", "uplift_category", "so_ho",
          "so_ho_dung_duoc", "gio_tb", "eligible", "eligible_v2", "nhan_g1", "nhan_g2", "nhan_g3", "source"]


# ---------------------------------------------------------------------------- nhóm hàng
def nhom_hang(department: str, commodity: str) -> str:
    """Ghép sản phẩm vào 8 nhóm của Thịnh + Other grocery + Khac. TAM: chờ Thịnh xác nhận cách ghép."""
    d, c = str(department).strip(), str(commodity).strip()
    if d == "PRODUCE":
        return "Produce"
    if d in ("MEAT", "MEAT-PCKGD", "SEAFOOD", "SEAFOOD-PCKGD"):
        return "Meat & Seafood"
    if d in ("DELI", "SALAD BAR", "PASTRY", "CHEF SHOPPE"):
        return "Deli & Bakery"
    if d in ("DRUG GM", "NUTRITION", "COSMETICS"):
        return "Drug GM & Beauty"
    if d in ("GROCERY", "FROZEN GROCERY"):  # xét theo đúng thứ tự này
        if re.search(r"FRZN|FROZEN|ICE CREAM", c):
            return "Frozen"
        if re.search(r"SOFT DRINK|JUICE|WATER|COFFEE|TEAS|BEER|WINE|ISOTONIC|DRINK|LIQUOR|COCOA", c):
            return "Beverages"
        if re.search(r"CHEESE|YOGURT|FLUID MILK|EGGS|DAIRY|MARGARINE|BUTTER|MILK BY", c) and "PNT" not in c:
            return "Dairy & Eggs"
        if re.search(r"SNACK|COOKIE|CRACKER|NUTS|CANDY|POPCORN|SWEET GOODS", c):
            return "Snacks & Sweets"
        return "Other grocery"
    return C.T4_NHOM_KHAC


# ---------------------------------------------------------------------------- độ dốc beta
def giai_beta(san_pham, x, n) -> dict:
    """Poisson có hiệu ứng cố định theo sản phẩm, dạng có điều kiện (Hausman, Hall & Griliches 1984), giải bằng Newton.

    E[n_it] = exp(alpha_i + beta x_it)  =>  n_it | N_i ~ Multinomial(N_i, p_it), p_it = exp(beta x_it) / sum_t exp(beta x_it)
    se_cum = sai số chuẩn gom cụm theo sản phẩm. Không có thông tin (x không đổi) thì beta = NaN.
    """
    i, ma = pd.factorize(np.asarray(san_pham))
    k, xv, nv = len(ma), np.asarray(x, dtype=float), np.asarray(n, dtype=float)
    ket = dict(beta=np.nan, se=np.nan, se_cum=np.nan, so_san_pham=k, so_luot=int(nv.sum()))
    if k == 0:
        return ket
    N, b = np.bincount(i, nv, k)[i], 0.0
    for _ in range(50):
        ex = np.exp(b * xv)
        p = ex / np.bincount(i, ex, k)[i]
        lech = xv - np.bincount(i, p * xv, k)[i]
        U, I = (nv * lech).sum(), (N * p * lech ** 2).sum()
        if I <= 0:
            return ket
        b += U / I
        if abs(U / I) < 1e-10:
            break
    else:
        raise RuntimeError("Ước lượng beta không hội tụ sau 50 vòng Newton")
    cum = np.bincount(i, (nv - N * p) * lech, k)
    ket.update(beta=float(b), se=float(1 / np.sqrt(I)), se_cum=float(np.sqrt((cum ** 2).sum()) / I))
    return ket


def do_doc_beta(tx: pd.DataFrame, ty_le_tuan: float = C.T4_TY_LE_TUAN) -> pd.DataFrame:
    """beta của từng (phân khúc, nhóm hàng). tx cần cột nhom và segment (xem ghep_nhom_phan_khuc)."""
    t = tx[(tx["QUANTITY"] > 0) & (tx["SALES_VALUE"] > 0) & (tx["RETAIL_DISC"] >= 0) & tx["nhom"].isin(C.T4_NHOM_9)].copy()
    t["gia_goc"] = t["SALES_VALUE"].astype(float) + t["RETAIL_DISC"] + t["COUPON_MATCH_DISC"]
    so_tuan = t["WEEK_NO"].nunique()
    tuan_ban = t.groupby("PRODUCT_ID")["WEEK_NO"].nunique()
    t = t[t["PRODUCT_ID"].isin(tuan_ban.index[tuan_ban >= np.ceil(ty_le_tuan * so_tuan)])]
    X = t.groupby(["PRODUCT_ID", "WEEK_NO"]).agg(goc=("gia_goc", "sum"), giam=("RETAIL_DISC", "sum"),
                                                 nhom=("nhom", "first")).reset_index()
    X["x"] = X["giam"].astype(float) / X["goc"]
    X = X[X["x"] <= C.T4_X_MAX]   # tuần không bán cho ai thì không có dòng; có bán nhưng phân khúc không mua thì n = 0
    n = t.groupby(["segment", "PRODUCT_ID", "WEEK_NO"])["household_key"].nunique()
    co = set(n.index.get_level_values("segment"))
    rows = []
    for s in C.T4_SEG:
        ns = n.loc[s] if s in co else n.iloc[:0].droplevel("segment")
        for c in C.T4_NHOM_9:
            y = X[X["nhom"] == c].copy()
            y["n"] = ns.reindex(pd.MultiIndex.from_frame(y[["PRODUCT_ID", "WEEK_NO"]])).fillna(0).to_numpy(dtype=float)
            y = y[y.groupby("PRODUCT_ID")["n"].transform("sum") > 0]
            rows.append(dict(segment=s, nhom=c, **giai_beta(y["PRODUCT_ID"], y["x"], y["n"])))
    return pd.DataFrame(rows).assign(nhan="DATA")


# ---------------------------------------------------------------------------- g2, g3 và các số nền
def bang_co_so(tx: pd.DataFrame, h: pd.DataFrame, e: pd.DataFrame) -> tuple[pd.DataFrame, dict, dict]:
    """Mọi thứ trừ g1. Trả về (bảng, tỷ trọng nhóm hàng theo đơn tối thiểu, {(phân khúc, mã): tập hộ dùng được})."""
    gio = tx.groupby("BASKET_ID").agg(tong=("SALES_VALUE", "sum"), household_key=("household_key", "first"),
                                      DAY=("DAY", "first"), segment=("segment", "first"))
    gio["tong"] = gio["tong"].astype(float)
    gc = tx.groupby(["BASKET_ID", "nhom"])["SALES_VALUE"].sum().astype(float).unstack(fill_value=0.0)
    gc = gc.reindex(gio.index).reindex(columns=[*C.T4_NHOM_9, C.T4_NHOM_KHAC], fill_value=0.0)
    gan = gio["DAY"] > gio["DAY"].max() - C.T4_CUA_SO
    ho_mua = {c: set(gio.loc[gan & (gc[c] > 0), "household_key"]) for c in C.T4_NHOM_8}
    N = h["segment"].value_counts().reindex(C.T4_SEG, fill_value=0)
    ty_trong = {}
    for m in sorted(e["min_basket"].unique()):  # tỷ trọng chi tiêu theo nhóm, chỉ trên các giỏ đạt đơn tối thiểu
        dat = gio["tong"] >= max(m, 0.01)
        tu = gc.loc[dat, C.T4_NHOM_9].groupby(gio.loc[dat, "segment"]).sum()
        ty_trong[m] = tu.div(gio.loc[dat].groupby("segment")["tong"].sum(), axis=0).reindex(C.T4_SEG).fillna(0.0)
    rows, ho_theo_uu_dai = [], {}
    for r in e.itertuples(index=False):
        dat = gan & (gio["segment"] == r.segment) & (gio["tong"] >= max(r.min_basket, 0.01))
        ho = set(gio.loc[dat, "household_key"])
        if r.loai == "C":
            ho &= ho_mua[r.category]
            dat &= gc[r.category] > 0          # chi phí của C tính trên giỏ có nhóm hàng đó
        rows.append(dict(
            segment=r.segment, offer_id=r.offer_id, offer_name=r.offer_name, loai=r.loai, nhom=r.category,
            min_basket=r.min_basket, x=r.x, g2_cost=r.cost_pct_of_basket, g3_fit=len(ho) / max(int(N[r.segment]), 1),
            so_ho=int(N[r.segment]), so_ho_dung_duoc=len(ho), gio_tb=float(gio.loc[dat, "tong"].mean()) if ho else 0.0,
            eligible=r.eligible, eligible_v2=r.eligible_v2, nhan_g1=C.T4_NHAN_G1[r.loai], nhan_g2=C.T4_NHAN_G2[r.loai],
            nhan_g3=C.T4_NHAN_G3[r.loai], uplift_category=np.nan, source=NGUON_MAC_DINH))
        ho_theo_uu_dai[r.segment, r.offer_id] = ho
    return pd.DataFrame(rows), ty_trong, ho_theo_uu_dai


def them_g1(E0: pd.DataFrame, ty_trong: dict, beta: pd.DataFrame) -> pd.DataFrame:
    """Thêm cột g1_effect. beta trống thì g1 trống (không coi là 0)."""
    x = E0["x"].to_numpy(dtype=float)
    B = beta.pivot(index="segment", columns="nhom", values="beta").reindex(columns=C.T4_NHOM_9).loc[E0["segment"]].to_numpy()
    tang = np.expm1(B * x[:, None])            # mỗi dòng một ưu đãi, mỗi cột một nhóm hàng
    # D, P, F: cộng 9 nhóm theo tỷ trọng chi tiêu; nhóm "Khac" coi như 0
    w = np.zeros_like(tang)
    for m, tt in ty_trong.items():
        dong = (E0["min_basket"] == m).to_numpy()
        w[dong] = tt.loc[E0.loc[dong, "segment"], C.T4_NHOM_9].to_numpy()
    ca_don = (w * tang).sum(axis=1)
    # C: sh_c = cost_pct / x là tỷ trọng nhóm c trong giỏ có nhóm c
    cot = pd.Index(C.T4_NHOM_9).get_indexer(E0["nhom"])
    mot_nhom = E0["g2_cost"].to_numpy(dtype=float) / x * tang[np.arange(len(E0)), cot]
    return E0.assign(g1_effect=np.where(E0["loai"] == "C", mot_nhom, ca_don))


# ---------------------------------------------------------------------------- chỗ thay số của Thịnh
def doc_thay_the(p: Path, e: pd.DataFrame) -> pd.DataFrame | None:
    """Đọc và kiểm tra file thay thế. Không có file thì trả về None."""
    if not Path(p).exists():
        return None
    t = pd.read_csv(p, encoding="utf-8-sig")
    thieu = [c for c in COT_THAY_THE if c not in t.columns]
    if thieu:
        raise ValueError(f"{Path(p).name}: thiếu cột {', '.join(thieu)}")
    khoa = pd.MultiIndex.from_frame(t[["segment", "offer_id"]])
    la = ~khoa.isin(pd.MultiIndex.from_frame(e[["segment", "offer_id"]]))
    if la.any() or khoa.duplicated().any():
        dong = (np.flatnonzero(la | khoa.duplicated(keep=False)) + 2).tolist()
        raise ValueError(f"{Path(p).name}: cặp (segment, offer_id) lạ hoặc trùng ở dòng {', '.join(map(str, dong[:10]))}")
    for c in ("g1_effect", "uplift_category", "cost_pct_of_basket"):
        so = pd.to_numeric(t[c], errors="coerce")
        sai = t[c].notna() & (so.isna() | ((so <= 0) if c == "cost_pct_of_basket" else False))
        if sai.any():
            raise ValueError(f"{Path(p).name}: cột {c} không hợp lệ ở dòng "
                             f"{', '.join(map(str, (np.flatnonzero(sai) + 2)[:10]))}")
        t[c] = so
    return t


def _ghep(d: pd.DataFrame, t: pd.DataFrame, cot: str) -> pd.Series:
    """Giá trị mới của `cot` theo thứ tự dòng của d; NaN ở ô không được thay."""
    v = t.set_index(["segment", "offer_id"])[cot].reindex(pd.MultiIndex.from_frame(d[["segment", "offer_id"]]))
    return pd.Series(v.to_numpy(), index=d.index)


def thay_chi_phi(e: pd.DataFrame, t: pd.DataFrame | None) -> pd.DataFrame:
    """Thay cost_pct_of_basket, rồi tính lại trần và x của F."""
    if t is None:
        return e
    e = e.assign(cost_pct_of_basket=_ghep(e, t, "cost_pct_of_basket").fillna(e["cost_pct_of_basket"]))
    e["x"] = np.where(e["loai"] == "F", e["cost_pct_of_basket"], e["x"])
    return el.ap_tran(e)


def thay_hieu_qua(E: pd.DataFrame, t: pd.DataFrame | None) -> pd.DataFrame:
    """Thay g1_effect, uplift_category và ghi nguồn. Nhãn căn cứ giữ nguyên theo loại ưu đãi (chặt hơn)."""
    if t is None:
        return E
    moi = pd.concat([_ghep(E, t, c) for c in ("g1_effect", "uplift_category", "cost_pct_of_basket")], axis=1).notna().any(axis=1)
    nguon = _ghep(E, t, "source").where(moi)
    return E.assign(g1_effect=_ghep(E, t, "g1_effect").fillna(E["g1_effect"]),
                    uplift_category=_ghep(E, t, "uplift_category").fillna(E["uplift_category"]),
                    source=nguon.fillna(E["source"]))


# ---------------------------------------------------------------------------- ghép và chạy
def ghep_nhom_phan_khuc(tx: pd.DataFrame, sp: pd.DataFrame, h: pd.DataFrame) -> pd.DataFrame:
    """Thêm cột nhom (nhóm hàng) và segment (phân khúc) vào giao dịch."""
    sp = sp[["PRODUCT_ID"]].assign(nhom=[nhom_hang(a, b) for a, b in zip(sp["DEPARTMENT"], sp["COMMODITY_DESC"])])
    return tx.merge(sp, on="PRODUCT_ID", how="left").merge(h[["household_key", "segment"]], on="household_key")


def doc_giao_dich_du(h: pd.DataFrame) -> pd.DataFrame:
    tx = dh.doc_giao_dich(["household_key", "BASKET_ID", "DAY", "PRODUCT_ID", "QUANTITY", "SALES_VALUE", "RETAIL_DISC",
                           "COUPON_DISC", "COUPON_MATCH_DISC", "WEEK_NO"])
    return ghep_nhom_phan_khuc(tx, dh.doc_bang("product"), h)


def kiem_tra_beta(beta: pd.DataFrame) -> None:
    trong = beta[beta["beta"].isna()]
    if len(trong):
        raise ValueError("Không đủ dữ liệu để ước lượng beta cho: "
                         + ", ".join(f"{a} / {b}" for a, b in trong[["segment", "nhom"]].to_numpy()[:10]))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    tao_thu_muc()
    h, e = sg.doc_phan_khuc(), el.doc_uu_dai()
    tt = doc_thay_the(FILE_THAY_THE, e)
    print("Số thay thế của Thịnh:", "chưa có file, bỏ qua" if tt is None else f"{len(tt)} dòng từ {FILE_THAY_THE.name}")
    e = thay_chi_phi(e, tt)
    tx = doc_giao_dich_du(h)
    beta = do_doc_beta(tx)
    kiem_tra_beta(beta)
    E0, ty_trong, ho = bang_co_so(tx, h, e)
    E = thay_hieu_qua(them_g1(E0, ty_trong, beta), tt)
    trong = E[["g1_effect", "g2_cost", "g3_fit", "gio_tb"]].isna().sum().sum()
    assert trong == 0, f"còn {trong} ô trống trong bảng đánh giá"

    beta.to_csv(DATA_T4 / "beta.csv", index=False, encoding="utf-8-sig")
    E[COT_RA].to_csv(DATA_T4 / "evaluation_table.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([(s, o, k) for (s, o), ds in ho.items() for k in sorted(ds)],
                 columns=["segment", "offer_id", "household_key"]).to_csv(DATA_HO / "ho_dung_duoc.csv", index=False,
                                                                         encoding="utf-8-sig")
    print("\nbeta (tương quan giữa mức giảm và số hộ mua):")
    print(beta.pivot(index="segment", columns="nhom", values="beta").reindex(C.T4_SEG)[C.T4_NHOM_9].round(2).to_string())
    print(f"\nĐã lưu beta.csv ({len(beta)} dòng), evaluation_table.csv ({len(E)} dòng), ho_dung_duoc.csv (local)")


if __name__ == "__main__":
    main()
