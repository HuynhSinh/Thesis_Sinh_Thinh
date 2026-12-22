"""Bản tham khảo cho luồng tuần 4 (S2 -> S7). Đã chạy trên dữ liệu gốc Dunnhumby ngày 22/12/2026.

Chỉ để agent chép LOGIC vào src/model_driven/ và để ĐỐI CHIẾU SỐ. Không import file này từ src/, app/ hay tests/.
Script chỉ in ra màn hình, không ghi file nào. Mất khoảng 1 phút.

Chạy từ gốc repo:  .venv\\Scripts\\python notes/tuan-4/tham_khao_tuan_4.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.optimize import linprog  # noqa: E402

from src import config as C  # noqa: E402
from src import dunnhumby as dh  # noqa: E402
from src.model_driven import promethee as pm  # noqa: E402
from src.model_driven import rfm  # noqa: E402
from src.paths import DATA_HO, DATA_THINH  # noqa: E402

# ======================================================================= tham số (khi chép: đưa vào src/config.py)
SEGMENTS = {  # PAPER: Hartmann (2023), bảng 27 tổ hợp
    "Champions": "333 332 323", "Loyal": "331 322 321 233 232", "Recent": "313 312 311 223 222",
    "Needs Attention": "221 213 133 132 123", "At Risk": "231 212 211 131 122", "Inactive": "121 113 112 111"}
MA_SANG_NHOM = {ma: ten for ten, ds in SEGMENTS.items() for ma in ds.split()}
SEG = list(SEGMENTS)
CUA_SO = 112             # TAM: cửa sổ "gần đây" (ngày), lấy theo điều kiện trong file ưu đãi của Thịnh
TY_LE_TUAN = 0.85        # TAM: sản phẩm phải bán ở ít nhất 85% số tuần
X_MAX = 0.45             # TAM: bỏ các tuần giảm sâu hơn 45%
DIEM_PCT = 0.01          # TAM: 1 USD = 1 điểm, 1 điểm = 0,01 USD
LOAI_UU_DAI = {"discount": "D", "category": "C", "freeship": "F", "points": "P"}
LOAI_BAT = ("C", "D", "P")  # TAM: F đang tắt
TIEU_CHI, HUONG = ["g1", "g2", "g3"], ["max", "min", "max"]
W = np.array([0.330, 0.295, 0.135])  # PAPER: Rajković và cộng sự (2020); chuẩn hóa -> 0,434 / 0,388 / 0,178
W = W / W.sum()
NGAN_SACH = (0.25, 0.50, 0.75)       # TAM
SAI_SO = 1e-9

NHOM_8 = ["Produce", "Meat & Seafood", "Deli & Bakery", "Drug GM & Beauty", "Beverages", "Dairy & Eggs", "Frozen",
          "Snacks & Sweets"]
NHOM_9 = NHOM_8 + ["Other grocery"]  # nhóm thứ 9 chỉ dùng cho ưu đãi cả đơn (D, P, F)


# ======================================================================= S2: 6 phân khúc
def phan_khuc(tx: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    ref = int(tx["DAY"].max()) + 1
    h = rfm.compute_rfm(tx, ref)[["household_key", "recency_days", "frequency", "monetary"]]
    ngay = tx.groupby("household_key")["DAY"].agg(["min", "max"])
    h = h.merge(ngay, left_on="household_key", right_index=True)
    du = h["frequency"] >= 2
    khoang = (h["max"] - h["min"])[du] / (h["frequency"][du] - 1)  # số ngày trung bình giữa hai lần mua
    cat = dict(r50=khoang.quantile(.50), r95=khoang.quantile(.95),
               f33=h["frequency"].quantile(.33), f66=h["frequency"].quantile(.66),
               m33=h["monetary"].quantile(.33), m66=h["monetary"].quantile(.66))
    h["r"] = np.where(h["recency_days"] <= cat["r50"], 3, np.where(h["recency_days"] <= cat["r95"], 2, 1))
    h["f"] = np.where(h["frequency"] <= cat["f33"], 1,
                      np.where(h["frequency"] <= max(cat["f33"] + 1, cat["f66"]), 2, 3))
    h["m"] = np.where(h["monetary"] <= cat["m33"], 1, np.where(h["monetary"] <= cat["m66"], 2, 3))
    h["rfm"] = h["r"].astype(str) + h["f"].astype(str) + h["m"].astype(str)
    h["segment"] = h["rfm"].map(MA_SANG_NHOM)
    return h.drop(columns=["min", "max"]), cat


# ======================================================================= nhóm hàng (khớp 8 nhóm của Thịnh)
def nhom_hang(department: str, commodity: str) -> str:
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
    return "Khac"  # xăng, hoa, rượu mạnh, phí...: không ước lượng, coi hiệu quả = 0


# ======================================================================= S3: ưu đãi
def doc_uu_dai() -> pd.DataFrame:
    d = DATA_THINH / "offer"
    o = pd.read_csv(d / "offers.csv", encoding="utf-8-sig")
    e = pd.read_csv(d / "offer_eligibility.csv", encoding="utf-8-sig")
    e = e.merge(o[["offer_id", "category", "discount_pct", "min_basket_usd", "points_multiplier"]], on="offer_id",
                validate="many_to_one")
    e["loai"] = e["offer_type"].map(LOAI_UU_DAI)         # lấy từ cột offer_type, không đoán từ mã
    assert e["loai"].notna().all(), "có offer_type lạ"
    e["min_basket"] = e["min_basket_usd"].fillna(0.0)    # P không có đơn tối thiểu
    e["vuot_tran"] = e["cost_pct_of_basket"] * 100 > e["cap_pct"] + SAI_SO
    e["eligible_v2"] = ((e["eligible"] == 1) & ~e["vuot_tran"]).astype(int)
    e["x"] = np.select([e["loai"].isin(["D", "C"]), e["loai"] == "P"],
                       [e["discount_pct"] / 100, (e["points_multiplier"] - 1) * DIEM_PCT], e["cost_pct_of_basket"])
    return e


# ======================================================================= S4a: độ dốc beta
def do_doc_beta(tx: pd.DataFrame, ty_le_tuan: float = TY_LE_TUAN) -> pd.DataFrame:
    """Poisson có hiệu ứng cố định theo sản phẩm, viết dạng có điều kiện theo tổng số lượt của từng sản phẩm.

    E[n_it] = exp(alpha_i + beta * x_it)  =>  n_it | N_i ~ Multinomial(N_i, p_it), p_it = exp(beta x_it) / sum_t exp(beta x_it)
    Giải bằng Newton. se_cum = sai số chuẩn gom cụm theo sản phẩm.
    """
    t = tx[(tx["QUANTITY"] > 0) & (tx["SALES_VALUE"] > 0) & (tx["RETAIL_DISC"] >= 0) & tx["nhom"].isin(NHOM_9)].copy()
    t["gia_goc"] = t["SALES_VALUE"].astype(float) + t["RETAIL_DISC"] + t["COUPON_MATCH_DISC"]
    so_tuan = t["WEEK_NO"].nunique()
    tuan_ban = t.groupby("PRODUCT_ID")["WEEK_NO"].nunique()
    t = t[t["PRODUCT_ID"].isin(tuan_ban.index[tuan_ban >= np.ceil(ty_le_tuan * so_tuan)])]
    X = t.groupby(["PRODUCT_ID", "WEEK_NO"]).agg(goc=("gia_goc", "sum"), giam=("RETAIL_DISC", "sum"),
                                                 nhom=("nhom", "first")).reset_index()
    X["x"] = X["giam"].astype(float) / X["goc"]
    X = X[X["x"] <= X_MAX]
    n = t.groupby(["segment", "PRODUCT_ID", "WEEK_NO"])["household_key"].nunique()
    rows = []
    for s in SEG:
        ns = n.loc[s]
        for c in NHOM_9:
            y = X[X["nhom"] == c].copy()
            y["n"] = ns.reindex(pd.MultiIndex.from_frame(y[["PRODUCT_ID", "WEEK_NO"]])).fillna(0).to_numpy()
            y = y[y.groupby("PRODUCT_ID")["n"].transform("sum") > 0]
            i, k = pd.factorize(y["PRODUCT_ID"])[0], y["PRODUCT_ID"].nunique()
            xv, nv = y["x"].to_numpy(), y["n"].to_numpy()
            N, b = np.bincount(i, nv, k)[i], 0.0
            for _ in range(50):
                ex = np.exp(b * xv)
                p = ex / np.bincount(i, ex, k)[i]
                lech = xv - np.bincount(i, p * xv, k)[i]
                U, I = (nv * lech).sum(), (N * p * lech ** 2).sum()
                b += U / I
                if abs(U / I) < 1e-10:
                    break
            cum = np.bincount(i, (nv - N * p) * lech, k)
            rows.append(dict(segment=s, nhom=c, beta=b, se=1 / np.sqrt(I), se_cum=np.sqrt((cum ** 2).sum()) / I,
                             so_san_pham=k, so_luot=int(nv.sum())))
    return pd.DataFrame(rows)


# ======================================================================= S4b: bảng đánh giá 6 x 28 = 168 dòng
def bang_co_so(tx, h, e) -> tuple[pd.DataFrame, dict, dict]:
    """Mọi thứ trừ g1. Trả về (bảng, tỷ trọng nhóm hàng theo đơn tối thiểu, {(phân khúc, mã): tập hộ dùng được})."""
    gio = tx.groupby("BASKET_ID").agg(tong=("SALES_VALUE", "sum"), household_key=("household_key", "first"),
                                      DAY=("DAY", "first"), segment=("segment", "first"))
    gio["tong"] = gio["tong"].astype(float)
    gc = tx.groupby(["BASKET_ID", "nhom"])["SALES_VALUE"].sum().astype(float).unstack(fill_value=0.0)
    gc = gc.reindex(gio.index)
    gan = gio["DAY"] > gio["DAY"].max() - CUA_SO
    ho_mua = {c: set(gio.loc[gan & (gc[c] > 0), "household_key"]) for c in NHOM_8}
    N = h["segment"].value_counts()
    ty_trong = {}
    for m in sorted(e["min_basket"].unique()):  # tỷ trọng chi tiêu theo nhóm, chỉ trên các giỏ đạt đơn tối thiểu
        dat = gio["tong"] >= max(m, 0.01)
        tu = gc.loc[dat, NHOM_9].groupby(gio.loc[dat, "segment"]).sum()
        ty_trong[m] = tu.div(gio.loc[dat].groupby("segment")["tong"].sum(), axis=0)
    rows, ho_theo_uu_dai = [], {}
    for r in e.itertuples(index=False):
        dat = gan & (gio["segment"] == r.segment) & (gio["tong"] >= max(r.min_basket, 0.01))
        ho = set(gio.loc[dat, "household_key"])
        if r.loai == "C":
            ho &= ho_mua[r.category]
            dat &= gc[r.category] > 0          # chi phí của C tính trên giỏ có nhóm hàng đó
        rows.append(dict(segment=r.segment, offer_id=r.offer_id, offer_name=r.offer_name, loai=r.loai, nhom=r.category,
                         min_basket=r.min_basket, x=r.x, g2=r.cost_pct_of_basket, g3=len(ho) / N[r.segment],
                         so_ho=int(N[r.segment]), so_ho_dung_duoc=len(ho), gio_tb=gio.loc[dat, "tong"].mean() if ho else 0.0,
                         eligible=r.eligible, eligible_v2=r.eligible_v2))
        ho_theo_uu_dai[r.segment, r.offer_id] = ho
    return pd.DataFrame(rows), ty_trong, ho_theo_uu_dai


def them_g1(E0: pd.DataFrame, ty_trong: dict, beta: pd.DataFrame) -> pd.DataFrame:
    B = beta.pivot(index="segment", columns="nhom", values="beta")
    g1 = []
    for r in E0.itertuples(index=False):
        if r.loai == "C":                      # sh_c = cost_pct / x: tỷ trọng nhóm c trong giỏ có nhóm c, từ 20 USD
            g1.append(r.g2 / r.x * np.expm1(B.loc[r.segment, r.nhom] * r.x))
        else:                                  # D, P, F: cộng 9 nhóm; nhóm "Khac" coi như 0
            g1.append(float((ty_trong[r.min_basket].loc[r.segment, NHOM_9] * np.expm1(B.loc[r.segment, NHOM_9] * r.x)).sum()))
    return E0.assign(g1=g1)


# ======================================================================= S5: PROMETHEE trong từng phân khúc
def nguong(cot) -> tuple[float, float]:
    """PAPER: Podvezko & Podviezko (2010). q = chênh lệch nhỏ nhất, p = chênh lệch lớn nhất giữa các phương án."""
    v = np.sort(np.asarray(cot, dtype=float))
    return float(np.diff(v).min()), float(v[-1] - v[0])


def xep_hang(d: pd.DataFrame, w) -> tuple[pd.DataFrame, dict]:
    """d: các ưu đãi được xét của MỘT phân khúc."""
    d = d.reset_index(drop=True)
    ham, w2 = [], np.array(w, dtype=float)
    for j, c in enumerate(TIEU_CHI):
        q, p = nguong(d[c])
        if p - q <= SAI_SO:                    # tiêu chí không phân biệt được các phương án
            w2[j], q, p = 0.0, 0.0, 1.0
        ham.append({"loai": "linear", "q": q, "p": p})
    kq = pm.chay_promethee(d[TIEU_CHI].to_numpy(), HUONG, w2, ham, C.ALPHA, C.KIEU_SIGMA)
    d = d.assign(phi_cong=kq["phi_cong"], phi_tru=kq["phi_tru"], phi=kq["phi"], hang=kq["hang_II"],
                 can_duoi=kq["can_duoi"], can_tren=kq["can_tren"])
    dau = int(d["phi"].idxmax())
    d["ngang_hang_1"] = [i == dau or kq["quan_he_III"][dau, i] == "I" for i in range(len(d))]
    d["khong_so_sanh_voi_hang_1"] = [i != dau and kq["quan_he_I"][dau, i] == "R" for i in range(len(d))]
    return d.sort_values(["hang", "offer_id"]).reset_index(drop=True), kq


def xep_hang_tat_ca(E, w=W, cot="eligible_v2", loai=LOAI_BAT) -> pd.DataFrame:
    E = E[(E[cot] == 1) & E["loai"].isin(loai) & (E["so_ho_dung_duoc"] > 0)]
    return pd.concat([xep_hang(E[E["segment"] == s], w)[0] for s in SEG], ignore_index=True)


# ======================================================================= S7: quy hoạch tuyến tính
def phan_bo(top: pd.DataFrame, ty_le: float) -> tuple[pd.DataFrame, float]:
    """top: ưu đãi hạng 1 của mỗi phân khúc (K = 1). Mỗi hộ dùng ưu đãi 1 lần (TAM). Trả về (bảng, B)."""
    assert not top["segment"].duplicated().any(), "bản này chỉ làm K = 1"
    t = top.copy()
    t["e"], t["c"] = t["g1"] * t["gio_tb"], t["g2"] * t["gio_tb"]
    B = ty_le * float((t["c"] * t["so_ho_dung_duoc"]).sum())
    # K = 1 nên ràng buộc "mỗi hộ tối đa 1 ưu đãi" trùng với cận trên y <= số hộ dùng được
    kq = linprog(-t["e"].to_numpy(), A_ub=t["c"].to_numpy()[None, :], b_ub=[B],
                 bounds=[(0, u) for u in t["so_ho_dung_duoc"]], method="highs")
    assert kq.success, kq.message
    t["so_ho_gui"] = np.floor(kq.x + 1e-6).astype(int)
    t["chi_phi"] = t["so_ho_gui"] * t["c"]
    return t, B


def chon_ho(t: pd.DataFrame, ho_theo_uu_dai: dict, uplift: pd.Series) -> pd.DataFrame:
    """Trong mỗi phân khúc, lấy so_ho_gui hộ có uplift_x cao nhất trong số hộ dùng được ưu đãi. TAM: Qini tuần 3 đang âm."""
    rows = []
    for r in t.itertuples(index=False):
        ho = sorted(ho_theo_uu_dai[r.segment, r.offer_id], key=lambda k: (-uplift.loc[k], k))[:r.so_ho_gui]
        rows += [dict(household_key=k, segment=r.segment, offer_id=r.offer_id, uplift_x=uplift.loc[k]) for k in ho]
    return pd.DataFrame(rows, columns=["household_key", "segment", "offer_id", "uplift_x"])


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    pd.set_option("display.width", 220)
    tx = dh.doc_giao_dich(["household_key", "BASKET_ID", "DAY", "PRODUCT_ID", "QUANTITY", "SALES_VALUE", "RETAIL_DISC",
                           "COUPON_DISC", "COUPON_MATCH_DISC", "WEEK_NO"])
    sp = dh.doc_bang("product")
    sp["nhom"] = [nhom_hang(a, b) for a, b in zip(sp["DEPARTMENT"], sp["COMMODITY_DESC"])]
    h, cat = phan_khuc(tx)
    print("Mốc cắt:", {k: round(float(v), 2) for k, v in cat.items()})
    print(h["segment"].value_counts().reindex(SEG).to_dict(), "tổng", len(h))
    tx = tx.merge(sp[["PRODUCT_ID", "nhom"]], on="PRODUCT_ID", how="left").merge(h[["household_key", "segment"]],
                                                                                  on="household_key")
    e = doc_uu_dai()
    print("Ô vượt trần nhưng eligible = 1:", [f"{a} {b}" for a, b in e.loc[e["vuot_tran"] & (e["eligible"] == 1),
                                                                         ["segment", "offer_id"]].to_numpy()])
    beta = do_doc_beta(tx)
    print("\nbeta\n", beta.pivot(index="segment", columns="nhom", values="beta").reindex(SEG)[NHOM_9].round(2).to_string())
    E0, ty_trong, ho_theo_uu_dai = bang_co_so(tx, h, e)
    E = them_g1(E0, ty_trong, beta)
    print("\nSố dòng", len(E), "| ô trống", int(E[["g1", "g2", "g3", "gio_tb"]].isna().sum().sum()))
    R = xep_hang_tat_ca(E)
    for s in SEG:
        d = R[R["segment"] == s]
        print(f"\n{s}: {len(d)} ưu đãi, tổng phi = {d['phi'].sum():.1e}")
        print(d.head(5)[["hang", "offer_id", "g1", "g2", "g3", "phi_cong", "phi_tru", "phi", "so_ho_dung_duoc",
                         "gio_tb"]].round(4).to_string(index=False))
        print("  ngang hạng 1 (PROMETHEE III):", d.loc[d["ngang_hang_1"], "offer_id"].tolist())
        print("  không so sánh được với hạng 1 (PROMETHEE I):", d.loc[d["khong_so_sanh_voi_hang_1"], "offer_id"].tolist())

    print("\n=== Độ nhạy: 66 bộ trọng số (bước 0,1), số lần đứng hạng 1")
    luoi = [(a / 10, b / 10, (10 - a - b) / 10) for a in range(11) for b in range(11 - a)]
    dem = {s: {} for s in SEG}
    for w in luoi:
        d = xep_hang_tat_ca(E, w)
        for s, o in d.loc[d["hang"] == 1, ["segment", "offer_id"]].to_numpy():
            dem[s][o] = dem[s].get(o, 0) + 1
    for s in SEG:
        print(f"  {s}: {dict(sorted(dem[s].items(), key=lambda t: -t[1]))}")
    print("\n=== Hạng 1 khi đổi cấu hình")
    for ten, kw in [("mặc định", {}), ("bật F", dict(loai=("C", "D", "P", "F"))), ("tắt P", dict(loai=("C", "D"))),
                    ("trần theo cột gốc", dict(cot="eligible")),
                    ("trần theo cột gốc, bật F", dict(cot="eligible", loai=("C", "D", "P", "F")))]:
        d = xep_hang_tat_ca(E, **kw)
        print(f"  {ten}:", d[d["hang"] == 1].groupby("segment")["offer_id"].agg("/".join).reindex(SEG).to_dict())

    for ty_le in (0.70, 0.50):
        d = xep_hang_tat_ca(them_g1(E0, ty_trong, do_doc_beta(tx, ty_le)))
        print(f"  sản phẩm bán ở ít nhất {ty_le:.0%} số tuần:",
              d[d["hang"] == 1].groupby("segment")["offer_id"].agg("/".join).reindex(SEG).to_dict())

    print("\n=== Độ nhạy theo sai số của beta: 200 lần lấy mẫu chuẩn quanh beta, độ lệch = se_cum, seed 42")
    rng, dem, nhat = np.random.default_rng(42), {s: {} for s in SEG}, {}
    for _ in range(200):
        E1 = them_g1(E0, ty_trong, beta.assign(beta=beta["beta"] + rng.normal(size=len(beta)) * beta["se_cum"]))
        d = xep_hang_tat_ca(E1)
        d = d[d["hang"] == 1].drop_duplicates("segment").set_index("segment")
        for s in SEG:
            dem[s][d.loc[s, "offer_id"]] = dem[s].get(d.loc[s, "offer_id"], 0) + 1
        dau = (d["g1"] / d["g2"]).idxmax()
        nhat[dau] = nhat.get(dau, 0) + 1
    for s in SEG:
        print(f"  {s}: {dict(sorted(dem[s].items(), key=lambda t: -t[1]))}")
    print("  phân khúc được LP cấp tiền đầu tiên:", dict(sorted(nhat.items(), key=lambda t: -t[1])))

    print("\n=== Phân bổ, K = 1")
    top = R[R["hang"] == 1].drop_duplicates("segment")
    for f in NGAN_SACH:
        t, B = phan_bo(top, f)
        print(f"  B = {f:.0%} = {B:,.2f} USD, dùng {t['chi_phi'].sum():,.2f} USD:",
              {f"{a}-{b}": f"{c}/{d}" for a, b, c, d in t[["segment", "offer_id", "so_ho_gui", "so_ho_dung_duoc"]].to_numpy()})
        if (DATA_HO / "hh_uplift.csv").exists():
            u = pd.read_csv(DATA_HO / "hh_uplift.csv").set_index("household_key")["uplift_x"]
            chon = chon_ho(t, ho_theo_uu_dai, u)
            assert len(chon) == t["so_ho_gui"].sum() and not chon["household_key"].duplicated().any()
    t["g1/g2"] = t["g1"] / t["g2"]
    print("\nTỷ số g1/g2 quyết định thứ tự phân khúc trong bài toán này:",
          t.set_index("segment")["g1/g2"].sort_values(ascending=False).round(2).to_dict())


if __name__ == "__main__":
    main()
