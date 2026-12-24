"""Uplift, bước 1 [Thịnh]: bảng nhóm hàng nhỏ x tuần cho Double ML. Nhãn: DATA.

Chạy từ gốc repo:  python -m src.data_driven.bang_tuan     (sau src.run_tuan4, để có household_segment.csv)

Mỗi dòng là một nhóm hàng nhỏ i (SUB_COMMODITY_DESC trong một nhóm hàng lớn) ở tuần t:
  ds             lượng mua tính bằng tiền theo giá gốc (giá chưa giảm x số lượng). ĐÂY là biến được đo
  n, sl, ds_cat  số hộ mua (chỉ dùng làm trọng số và để so sánh), số lượng, ds sau khi cắt 1% lần chi tiêu lớn nhất
  x              mức giảm giá trung bình các sản phẩm, trọng số cố định theo doanh số cả kỳ
  tb, tr         tỷ lệ cửa hàng đang trưng bày, có tờ rơi (causal_data.csv)
  ty_0 ... ty_5  tỷ lệ của từng phân khúc trong ds, chỉ dùng để kiểm uplift có khác nhau giữa các phân khúc không
Vì sao không đếm số hộ mua: khi giảm giá, mỗi hộ còn mua nhiều hơn. Công thức chi phí và uplift tính bằng tiền nên phải đo
bằng tiền. Vì sao dùng nhóm hàng nhỏ: khách đổi từ sản phẩm này sang sản phẩm kia không phải là mua thêm (van Heerde, Gupta &
Wittink 2003). Xem mục 3.2 của notes/tuan-4/ke-hoach-data-driven.md.

Đầu ra: data/interim/tuan-4/bang_tuan.parquet (không commit), CHƯA lọc ty_le_tuan >= T4_TY_LE_TUAN vì độ nhạy cần mốc 70%.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

from src import config as C
from src import dunnhumby as dh
from src import luu_bang as lb
from src.model_driven import evaluation as ev
from src.model_driven import segments_rfm6 as sg
from src.paths import DATA_DUNNHUMBY

FILE_CAUSAL = DATA_DUNNHUMBY / "causal_data.csv"
COT_GIAO_DICH = ["household_key", "BASKET_ID", "DAY", "PRODUCT_ID", "STORE_ID", "QUANTITY", "SALES_VALUE", "RETAIL_DISC",
                 "COUPON_DISC", "COUPON_MATCH_DISC", "WEEK_NO"]


# ---------------------------------------------------------------------------- trưng bày và tờ rơi
def doc_causal(cot: list[str], khoi: int = C.T4U_KHOI_DOC, duong_dan: Path = FILE_CAUSAL):
    """Đọc causal_data.csv (36,8 triệu dòng, 700 MB) từng khối để không tốn bộ nhớ."""
    if not Path(duong_dan).exists():
        raise FileNotFoundError(f"Không thấy {duong_dan}. Cần causal_data.csv của Dunnhumby để kiểm soát trưng bày và tờ rơi.")
    kieu = {"PRODUCT_ID": "int32", "STORE_ID": "int32", "WEEK_NO": "int32", "display": "str", "mailer": "str"}
    return pd.read_csv(duong_dan, usecols=cot, dtype={c: kieu[c] for c in cot}, chunksize=khoi)


def cua_hang_va_tuan(duong_dan: Path = FILE_CAUSAL) -> tuple[set, int, int]:
    """Cửa hàng có trong causal_data và khoảng tuần có số liệu trưng bày, tờ rơi."""
    ch, t0, t1 = set(), 10 ** 6, -1
    for c in doc_causal(["STORE_ID", "WEEK_NO"], 4 * C.T4U_KHOI_DOC, duong_dan):
        ch |= set(c["STORE_ID"].unique().tolist())
        t0, t1 = min(t0, int(c["WEEK_NO"].min())), max(t1, int(c["WEEK_NO"].max()))
    return ch, t0, t1


def doc_trung_bay(ty_trong_ch: pd.Series, san_pham: set, khoi: int = C.T4U_KHOI_DOC, duong_dan: Path = FILE_CAUSAL) -> pd.DataFrame:
    """Tỷ lệ cửa hàng (trọng số = tỷ trọng số giỏ) đang trưng bày (tb) / có tờ rơi (tr), theo sản phẩm x tuần.

    File gốc xếp theo sản phẩm và có 15.245 dòng lặp, luôn nằm ngay cạnh nhau: bỏ dòng trùng khóa với dòng liền trước, kể cả khi
    dòng liền trước nằm ở khối trước."""
    khoa, cuoi, ra = ["PRODUCT_ID", "STORE_ID", "WEEK_NO"], None, []
    for c in doc_causal([*khoa, "display", "mailer"], khoi, duong_dan):
        trung = (c[khoa] == c[khoa].shift()).all(axis=1).to_numpy().copy()
        trung[0] = cuoi is not None and bool((c[khoa].iloc[0].to_numpy() == cuoi).all())
        cuoi = c[khoa].iloc[-1].to_numpy()
        c = c[~trung & c["PRODUCT_ID"].isin(san_pham).to_numpy()]
        w = c["STORE_ID"].map(ty_trong_ch).fillna(0.0).astype(float)
        ra.append(pd.DataFrame({"PRODUCT_ID": c["PRODUCT_ID"], "WEEK_NO": c["WEEK_NO"], "tb": w * (c["display"] != "0"),
                                "tr": w * (c["mailer"] != "0")}).groupby(["PRODUCT_ID", "WEEK_NO"])[["tb", "tr"]].sum())
    return pd.concat(ra).groupby(level=[0, 1]).sum()


# ---------------------------------------------------------------------------- bảng nhóm hàng nhỏ x tuần
def them_cot(g: pd.DataFrame) -> pd.DataFrame:
    """Từ bảng (i, nhom, WEEK_NO, n, ds, x, tb, tr) thêm: y = ln(ds), d = ln(1 - x), trong_so = số hộ mua trung bình của i,
    d_sau = d của tuần sau, d_truoc_k = d của k tuần trước. Tuần đó không có dòng thì để NaN."""
    g = g.sort_values(["i", "WEEK_NO"]).reset_index(drop=True)
    g["y"], g["d"] = np.log(g["ds"]), np.log(1 - g["x"].clip(upper=0.95))
    g["trong_so"] = g.groupby("i")["n"].transform("mean")
    d = g.set_index(["i", "WEEK_NO"])["d"]
    for ten, k in (("d_sau", 1), *((f"d_truoc_{j}", -j) for j in range(1, C.T4U_SO_TUAN_CONG_DON[-1]))):
        g[ten] = d.reindex(pd.MultiIndex.from_arrays([g["i"], g["WEEK_NO"] + k])).to_numpy()
    return g


def bang_tuan(tx: pd.DataFrame, sp: pd.DataFrame, khoi: int = C.T4U_KHOI_DOC, duong_dan: Path = FILE_CAUSAL) -> pd.DataFrame:
    """Mỗi dòng: nhóm hàng nhỏ i, tuần t (các cột ở đầu file). Cột ty_le_tuan để lọc theo T4_TY_LE_TUAN sau.
    tx cần cột nhom, segment (evaluation.ghep_nhom_phan_khuc)."""
    ch, t0, t1 = cua_hang_va_tuan(duong_dan)
    a = tx[(tx["QUANTITY"] > 0) & (tx["SALES_VALUE"] > 0) & (tx["RETAIL_DISC"] >= 0) & tx["nhom"].isin(C.T4_NHOM_9)
           & tx["STORE_ID"].isin(ch) & tx["WEEK_NO"].between(t0, t1)].copy()
    a["goc"] = a["SALES_VALUE"].astype(float) + a["RETAIL_DISC"] + a["COUPON_MATCH_DISC"]
    a["i"] = a["nhom"] + "|" + a["PRODUCT_ID"].map(sp.set_index("PRODUCT_ID")["SUB_COMMODITY_DESC"].astype(str).str.strip())
    gio = a.groupby("STORE_ID")["BASKET_ID"].nunique()
    f = a.groupby(["PRODUCT_ID", "WEEK_NO"]).agg(goc=("goc", "sum"), giam=("RETAIL_DISC", "sum"), nhom=("nhom", "first"),
                                                 i=("i", "first")).reset_index()
    f["x"] = f["giam"].astype(float) / f["goc"]
    f = f.join(doc_trung_bay(gio / gio.sum(), set(f["PRODUCT_ID"]), khoi, duong_dan), on=["PRODUCT_ID", "WEEK_NO"])
    f = f.fillna({"tb": 0.0, "tr": 0.0})
    f["w"] = f["PRODUCT_ID"].map(f.groupby("PRODUCT_ID")["goc"].sum())   # trọng số cố định: tuần giảm giá không tự nặng lên
    for v in ("x", "tb", "tr"):
        f[v] *= f["w"]
    g = f.groupby(["i", "WEEK_NO"]).agg(w=("w", "sum"), x=("x", "sum"), tb=("tb", "sum"), tr=("tr", "sum"), nhom=("nhom", "first"))
    g[["x", "tb", "tr"]] = g[["x", "tb", "tr"]].div(g.pop("w"), axis=0)
    pk = a.groupby(["i", "WEEK_NO", "segment"])["goc"].sum().unstack(fill_value=0.0).reindex(columns=C.T4_SEG, fill_value=0.0)
    pk.columns = C.T4U_COT_PK
    ho = a.groupby(["i", "WEEK_NO", "household_key"])["goc"].sum()
    ds_cat = np.minimum(ho, ho.index.get_level_values("i").map(ho.groupby("i").quantile(0.99))).groupby(["i", "WEEK_NO"]).sum()
    g = g.join(pk.div(pk.sum(axis=1), axis=0)).join(ds_cat.rename("ds_cat")).join(a.groupby(["i", "WEEK_NO"]).agg(
        n=("household_key", "nunique"), sl=("QUANTITY", "sum"), ds=("goc", "sum"))).reset_index()
    g["ty_le_tuan"] = g.groupby("i")["WEEK_NO"].transform("size") / (t1 - t0 + 1)
    return them_cot(g)


def loc_tuan(g0: pd.DataFrame, ty_le: float = C.T4_TY_LE_TUAN) -> pd.DataFrame:
    """Chỉ giữ nhóm hàng nhỏ bán ở ít nhất `ty_le` số tuần."""
    return g0[g0["ty_le_tuan"] >= ty_le]


def main() -> None:
    nhanh, t = lb.tham_so_dong_lenh(__doc__), time.time()
    sp = dh.doc_bang("product")
    g0 = bang_tuan(ev.ghep_nhom_phan_khuc(dh.doc_giao_dich(COT_GIAO_DICH), sp, sg.doc_phan_khuc()), sp)
    g0.to_parquet(lb.thu_muc_tam(nhanh) / "bang_tuan.parquet", index=False)
    g = loc_tuan(g0)
    print(f"[{time.time() - t:.0f} s] Chưa lọc: {g0['i'].nunique()} nhóm hàng nhỏ, {len(g0):,} dòng, tuần {g0['WEEK_NO'].min()}-{g0['WEEK_NO'].max()}")
    print(f"Bán ở ít nhất {C.T4_TY_LE_TUAN:.0%} số tuần: {g['i'].nunique()} nhóm hàng nhỏ, {len(g):,} dòng")
    print("Đã lưu bang_tuan.parquet (local)")


if __name__ == "__main__":
    main()
