"""Code tham khảo: uplift bằng Double Machine Learning, đưa vào PROMETHEE (24/12/2026).

Chạy từ gốc repo:
  python notes/tuan-4/tham_khao_uplift.py               bản đủ: 3 mô hình học, 11 lần chia mẫu, mọi phép kiểm (khoảng 11 phút trên máy 2 nhân)
  python notes/tuan-4/tham_khao_uplift.py --nhanh       1 mô hình học, 1 lần chia, bỏ độ nhạy của beta: chỉ để thử luồng (dưới 1 phút),
                                                        nhóm hàng được giữ có thể khác bản đủ nên không dùng để kết luận
  python notes/tuan-4/tham_khao_uplift.py --kiem-thu    chỉ chạy trên dữ liệu giả biết trước đáp án, không cần dữ liệu thật

Mô hình (ke-hoach-data-driven.md, mục 3):
  ln(S_it) = beta_c * ln(P_it) + g(W_it) + alpha_i + u_it
  i = nhóm hàng nhỏ (SUB_COMMODITY_DESC), t = tuần, c = nhóm hàng lớn (8 nhóm + Other grocery)
  S = lượng mua tính bằng tiền theo giá GỐC (giá chưa giảm x số lượng), P = giá thực trả / giá gốc = 1 - mức giảm,
  W = tỷ lệ cửa hàng có trưng bày, có tờ rơi, tuần, nhóm hàng
  Vì sao không đếm số hộ mua: khi giảm giá, mỗi hộ còn mua nhiều hơn. Công thức chi phí và uplift tính bằng tiền nên phải đo bằng tiền.
  Dạng lũy thừa theo chỉ số giá: SCAN*PRO, xem van Heerde, Leeflang & Wittink (2002).
  Khử alpha_i bằng sai phân (first difference, exact), chia mẫu theo i: Clarke & Polselli (2026).
  Phần dư hồi quy theo phần dư, chia 5 phần, lặp lại nhiều lần chia rồi lấy trung vị: Chernozhukov và cộng sự (2018).
  uplift(x) = (1 - x) ** beta - 1

Mỗi phần dưới đây ghi module đích. Khi chép: hằng số vào src/config.py (tiền tố T4U_), đường dẫn vào src/paths.py.
Đầu ra của file này: in ra màn hình và ghi CSV vào data/interim/tuan-4/tham_khao/ (gitignore; --nhanh ghi vào thư mục con nhanh/). Module trong src/ ghi CSV cùng
tên, cùng cột vào data/processed/tuan-4/ để so hai bên với nhau.
"""
import itertools
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.optimize import Bounds, LinearConstraint, milp  # noqa: E402
from scipy.stats import chi2, spearmanr  # noqa: E402
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor  # noqa: E402
from sklearn.linear_model import Lasso  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402
from sklearn.preprocessing import PolynomialFeatures, StandardScaler  # noqa: E402

import tham_khao_tuan_4 as T  # noqa: E402
from src import config as C  # noqa: E402
from src import dunnhumby as dh  # noqa: E402
from src.model_driven import promethee as pm  # noqa: E402

RAW = ROOT / "data" / "raw" / "dunnhumby"
RA = ROOT / "data" / "interim" / "tuan-4" / "tham_khao"
SEG, NHOM_9 = T.SEG, T.NHOM_9

# ======================================================================= hằng số -> src/config.py
SO_PHAN = 5                # PAPER: Chernozhukov và cộng sự (2018), Remark 3.1: 4 hoặc 5 phần tốt hơn 2
SO_LAN_CHIA = 11           # PAPER: gộp nhiều lần chia bằng trung vị, Definition 3.3 của bài trên. Số lần (11): TAM, chọn số lẻ để trung vị
#                            là một lần chia có thật. Cột so_lan_giu cho biết bao nhiêu trong 11 lần cho cùng kết luận "giữ"
MO_HINH = ("GB", "ET", "LA")  # PAPER: Clarke & Polselli (2026) khuyên kết hợp nhiều mô hình học. Siêu tham số: TAM
T_NGUONG = 1.96            # mức ý nghĩa 5%, hai phía
TY_LE_TUAN = 0.85          # TAM: nhóm hàng nhỏ phải bán ở ít nhất 85% số tuần
CUA_SO = 112               # TAM: cửa sổ "gần đây" (ngày) cho độ phù hợp và chi phí, lấy theo file ưu đãi của Thịnh
TIEU_CHI, HUONG = ["uplift", "chi_phi", "phu_hop"], ["max", "min", "max"]
SO_MUC_B, SO_LAN_LAY_MAU, SEED = 5, 200, 42
COT_PK = [f"ty_{k}" for k in range(len(SEG))]


# ======================================================================= 1. src/data_driven/bang_tuan.py
def doc_causal(cot: list[str], khoi: int = 2_000_000):
    """Đọc causal_data.csv (36,8 triệu dòng, 700 MB) từng khối để không tốn bộ nhớ."""
    kieu = {"PRODUCT_ID": "int32", "STORE_ID": "int32", "WEEK_NO": "int32", "display": "str", "mailer": "str"}
    return pd.read_csv(RAW / "causal_data.csv", usecols=cot, dtype={c: kieu[c] for c in cot}, chunksize=khoi)


def cua_hang_va_tuan() -> tuple[set, int, int]:
    """Cửa hàng có trong causal_data và khoảng tuần có số liệu trưng bày, tờ rơi."""
    ch, t0, t1 = set(), 10 ** 6, -1
    for c in doc_causal(["STORE_ID", "WEEK_NO"], 8_000_000):
        ch |= set(c["STORE_ID"].unique().tolist())
        t0, t1 = min(t0, int(c["WEEK_NO"].min())), max(t1, int(c["WEEK_NO"].max()))
    return ch, t0, t1


def doc_trung_bay(ty_trong_ch: pd.Series, san_pham: set) -> pd.DataFrame:
    """Tỷ lệ cửa hàng (trọng số = tỷ trọng số giỏ) đang trưng bày (tb) / có tờ rơi (tr), theo sản phẩm x tuần.

    File gốc xếp theo sản phẩm và có 15.245 dòng lặp, luôn nằm ngay cạnh nhau: bỏ dòng trùng khóa với dòng liền trước."""
    khoa, cuoi, ra = ["PRODUCT_ID", "STORE_ID", "WEEK_NO"], None, []
    for c in doc_causal([*khoa, "display", "mailer"]):
        trung = (c[khoa] == c[khoa].shift()).all(axis=1).to_numpy().copy()
        trung[0] = cuoi is not None and bool((c[khoa].iloc[0].to_numpy() == cuoi).all())
        cuoi = c[khoa].iloc[-1].to_numpy()
        c = c[~trung & c["PRODUCT_ID"].isin(san_pham).to_numpy()]
        w = c["STORE_ID"].map(ty_trong_ch).fillna(0.0).astype(float)
        ra.append(pd.DataFrame({"PRODUCT_ID": c["PRODUCT_ID"], "WEEK_NO": c["WEEK_NO"], "tb": w * (c["display"] != "0"),
                                "tr": w * (c["mailer"] != "0")}).groupby(["PRODUCT_ID", "WEEK_NO"])[["tb", "tr"]].sum())
    return pd.concat(ra).groupby(level=[0, 1]).sum()


def them_cot(g: pd.DataFrame) -> pd.DataFrame:
    """Từ bảng (i, nhom, WEEK_NO, n, ds, x, tb, tr) thêm: y = ln(ds), d = ln(1 - x), trọng số = số hộ mua trung bình của i,
    d_sau = d của tuần sau, d_truoc_k = d của k tuần trước."""
    g = g.sort_values(["i", "WEEK_NO"]).reset_index(drop=True)
    g["y"], g["d"] = np.log(g["ds"]), np.log(1 - g["x"].clip(upper=0.95))
    g["trong_so"] = g.groupby("i")["n"].transform("mean")
    d = g.set_index(["i", "WEEK_NO"])["d"]
    for ten, k in (("d_sau", 1), *((f"d_truoc_{j}", -j) for j in range(1, 5))):
        g[ten] = d.reindex(pd.MultiIndex.from_arrays([g["i"], g["WEEK_NO"] + k])).to_numpy()
    return g


def bang_tuan(tx: pd.DataFrame, sp: pd.DataFrame) -> pd.DataFrame:
    """Mỗi dòng: nhóm hàng nhỏ i, tuần t. Cột ty_le_tuan để lọc theo TY_LE_TUAN sau. tx cần cột nhom, segment.

    n = số hộ mua, sl = số lượng, ds = doanh số theo giá gốc, ds_cat = ds sau khi cắt 1% lần chi tiêu lớn nhất của hộ. Cột ty_0 ... ty_5: tỷ lệ của từng phân khúc (thứ tự SEG) trong ds,
    chỉ dùng cho khac_giua_phan_khuc."""
    ch, t0, t1 = cua_hang_va_tuan()
    a = tx[(tx["QUANTITY"] > 0) & (tx["SALES_VALUE"] > 0) & (tx["RETAIL_DISC"] >= 0) & tx["nhom"].isin(NHOM_9)
           & tx["STORE_ID"].isin(ch) & tx["WEEK_NO"].between(t0, t1)].copy()
    a["goc"] = a["SALES_VALUE"].astype(float) + a["RETAIL_DISC"] + a["COUPON_MATCH_DISC"]
    a["i"] = a["nhom"] + "|" + a["PRODUCT_ID"].map(sp.set_index("PRODUCT_ID")["SUB_COMMODITY_DESC"].astype(str).str.strip())
    gio = a.groupby("STORE_ID")["BASKET_ID"].nunique()
    f = a.groupby(["PRODUCT_ID", "WEEK_NO"]).agg(goc=("goc", "sum"), giam=("RETAIL_DISC", "sum"), nhom=("nhom", "first"),
                                                 i=("i", "first")).reset_index()
    f["x"] = f["giam"].astype(float) / f["goc"]
    f = f.join(doc_trung_bay(gio / gio.sum(), set(f["PRODUCT_ID"])), on=["PRODUCT_ID", "WEEK_NO"]).fillna({"tb": 0.0, "tr": 0.0})
    f["w"] = f["PRODUCT_ID"].map(f.groupby("PRODUCT_ID")["goc"].sum())   # trọng số cố định: tuần giảm giá không tự nặng lên
    for v in ("x", "tb", "tr"):
        f[v] *= f["w"]
    g = f.groupby(["i", "WEEK_NO"]).agg(w=("w", "sum"), x=("x", "sum"), tb=("tb", "sum"), tr=("tr", "sum"), nhom=("nhom", "first"))
    g[["x", "tb", "tr"]] = g[["x", "tb", "tr"]].div(g.pop("w"), axis=0)
    pk = a.groupby(["i", "WEEK_NO", "segment"])["goc"].sum().unstack(fill_value=0.0).reindex(columns=SEG, fill_value=0.0)
    pk.columns = COT_PK
    ho = a.groupby(["i", "WEEK_NO", "household_key"])["goc"].sum()
    ds_cat = np.minimum(ho, ho.index.get_level_values("i").map(ho.groupby("i").quantile(0.99))).groupby(["i", "WEEK_NO"]).sum()
    g = g.join(pk.div(pk.sum(axis=1), axis=0)).join(ds_cat.rename("ds_cat")).join(a.groupby(["i", "WEEK_NO"]).agg(
        n=("household_key", "nunique"), sl=("QUANTITY", "sum"), ds=("goc", "sum"))).reset_index()
    g["ty_le_tuan"] = g.groupby("i")["WEEK_NO"].transform("size") / (t1 - t0 + 1)
    return them_cot(g)


# ======================================================================= 2. src/data_driven/uplift_giam_gia.py
def _hoc(ten: str):
    if ten == "GB":
        return HistGradientBoostingRegressor(max_iter=150, learning_rate=0.06, max_leaf_nodes=15, min_samples_leaf=100,
                                             random_state=SEED)
    if ten == "ET":
        return ExtraTreesRegressor(n_estimators=100, min_samples_leaf=20, max_features=0.7, n_jobs=-1, random_state=SEED)
    return Lasso(alpha=1e-4, max_iter=20000, precompute=True)   # precompute: cùng kết quả, nhanh hơn khoảng 25 lần


def phan_du(g: pd.DataFrame, bien=("d",), kieu: str = "FD", mo_hinh=MO_HINH, seed: int = SEED) -> tuple[pd.DataFrame, np.ndarray]:
    """Double ML, bước 1: phần dư của y và của từng biến tác động. Dự đoán ngoài mẫu, chia SO_PHAN phần theo nhóm hàng nhỏ.

    kieu = "FD": sai phân, bản exact (đưa cả W_t và W_{t-1} vào hàm g). kieu = "WG": trừ trung bình của chính nhóm hàng nhỏ.
    Trả về (các dòng dùng được, ma trận phần dư: cột 0 là y, các cột sau theo thứ tự của bien). Ô thiếu dữ liệu là NaN."""
    g = g.sort_values(["i", "WEEK_NO"]).reset_index(drop=True)
    nh, W = g.groupby("i"), ["tb", "tr"]
    if kieu == "FD":
        giu = (g["WEEK_NO"] - nh["WEEK_NO"].shift(1) == 1).to_numpy()
        V = np.column_stack([(g[c] - nh[c].shift(1)).to_numpy() for c in ("y", *bien)])
        X = np.column_stack([g[W].to_numpy(float), nh[W].shift(1).to_numpy(float)])
    else:
        giu = np.ones(len(g), bool)
        V = np.column_stack([(g[c] - nh[c].transform("mean")).to_numpy() for c in ("y", *bien)])
        X = np.column_stack([g[W].to_numpy(float), g[W].to_numpy(float) - nh[W].transform("mean").to_numpy(float)])
    e, V, X = g[giu].reset_index(drop=True), V[giu], X[giu]
    c, w = pd.Categorical(e["nhom"], NHOM_9).codes, e["trong_so"].to_numpy()
    dau_vao = {"cay": np.column_stack([X, e["WEEK_NO"], c])}
    if "LA" in mo_hinh:   # Lasso: đa thức bậc 3 của trưng bày, tờ rơi, cộng biến giả nhóm hàng và tuần
        P = PolynomialFeatures(3, include_bias=False).fit_transform(StandardScaler().fit_transform(X))
        dau_vao["LA"] = np.column_stack([StandardScaler().fit_transform(P), np.eye(len(NHOM_9))[c],
                                         np.eye(int(e["WEEK_NO"].max()) + 1)[e["WEEK_NO"]]])
    R = np.full_like(V, np.nan)
    for hoc, thu in GroupKFold(SO_PHAN, shuffle=True, random_state=seed).split(X, groups=e["i"]):
        for j in range(V.shape[1]):
            co, du = hoc[~np.isnan(V[hoc, j])], []
            for m in mo_hinh:
                Z = dau_vao["LA" if m == "LA" else "cay"]
                du.append(_hoc(m).fit(Z[co], V[co, j], sample_weight=w[co]).predict(Z[thu]))
            R[thu, j] = V[thu, j] - np.mean(du, axis=0)
    return e, R


def uoc_luong(e: pd.DataFrame, R: np.ndarray, to_hop=None) -> pd.DataFrame:
    """Double ML, bước 2: phần dư y hồi quy theo phần dư tác động, riêng từng nhóm hàng, trọng số = số hộ mua trung bình.

    to_hop: tổ hợp các hệ số cần lấy, ví dụ (0, 1) = hệ số thứ hai, (1, 1, 1) = tổng ba hệ số. Mặc định hệ số đầu.
    Sai số chuẩn gom cụm theo nhóm hàng nhỏ."""
    v, ra, du = np.eye(R.shape[1] - 1)[0] if to_hop is None else np.asarray(to_hop, float), [], ~np.isnan(R).any(axis=1)
    for c in [c for c in NHOM_9 if (e["nhom"] == c).any()]:
        m = (e["nhom"] == c).to_numpy() & du
        y, x, w, cum = R[m, 0], R[m, 1:], e["trong_so"].to_numpy()[m], pd.factorize(e["i"][m])[0]
        A = np.linalg.inv((x * w[:, None]).T @ x)
        b = A @ ((x * w[:, None]).T @ y)
        S = np.column_stack([np.bincount(cum, x[:, j] * w * (y - x @ b)) for j in range(x.shape[1])])
        se = float(np.sqrt(v @ A @ (S.T @ S) @ A @ v))
        ra.append(dict(nhom=c, beta=float(v @ b), se=se, t=float(v @ b) / se, so_nhom_nho=int(cum.max()) + 1, so_dong=int(m.sum())))
    return pd.DataFrame(ra).set_index("nhom")


def gop_trung_vi(cac_lan: list[pd.DataFrame]) -> pd.DataFrame:
    """Gộp nhiều lần chia mẫu. PAPER: Chernozhukov và cộng sự (2018), Definition 3.3 và công thức 3.14 (bản trung vị).

    beta = trung vị các beta_s;  se^2 = trung vị của (se_s^2 + (beta_s - beta)^2), nên đã gồm cả dao động do cách chia."""
    b, se = (pd.concat([k[c] for k in cac_lan], axis=1, keys=range(len(cac_lan))) for c in ("beta", "se"))
    r = cac_lan[0].assign(beta=b.median(axis=1))
    r["se"] = np.sqrt((se ** 2 + b.sub(r["beta"], axis=0) ** 2).median(axis=1))
    return r.assign(t=r["beta"] / r["se"])


def bang_uplift(g: pd.DataFrame, muc=(0.10, 0.20), mo_hinh=MO_HINH, so_lan: int = SO_LAN_CHIA) -> tuple[pd.DataFrame, tuple]:
    """Bảng chính: beta, giả dược, quyết định giữ hay loại, uplift kèm khoảng tin cậy 95%.

    Giả dược: thêm mức giảm TUẦN SAU vào mô hình. Nó không thể làm tăng lượng mua tuần này nên hệ số phải gần 0.
    Trả về thêm phần dư của lần chia đầu, để kiểm ảnh hưởng của từng nhóm hàng nhỏ."""
    cac_lan = [phan_du(g, ("d", "d_sau"), mo_hinh=mo_hinh, seed=SEED + s) for s in range(so_lan)]
    U = gop_trung_vi([uoc_luong(e, R[:, :2]) for e, R in cac_lan])
    gd = gop_trung_vi([uoc_luong(e, R, (0, 1)) for e, R in cac_lan])
    U["gia_duoc_beta"], U["gia_duoc_t"] = gd["beta"], gd["t"]
    U["khac_0"], U["qua_gia_duoc"] = U["t"].abs() > T_NGUONG, U["gia_duoc_t"].abs() < T_NGUONG
    U["giu"] = U["khac_0"] & U["qua_gia_duoc"] & (U["beta"] < 0)
    U["so_lan_giu"] = sum(((a["t"] < -T_NGUONG) & (b["t"].abs() < T_NGUONG)).astype(int) for a, b in   # xét riêng từng lần chia
                          ((uoc_luong(e, R[:, :2]), uoc_luong(e, R, (0, 1))) for e, R in cac_lan))
    for x in muc:
        for ten, b in (("", U["beta"]), ("_thap", U["beta"] + T_NGUONG * U["se"]), ("_cao", U["beta"] - T_NGUONG * U["se"])):
            U[f"uplift_{round(100 * x)}{ten}"] = (1 - x) ** b - 1
        U[f"ty_le_dong_giam_tu_{round(100 * x)}"] = (g["x"] >= x).groupby(g["nhom"]).mean()   # mức x có nằm trong vùng dữ liệu không
    return U, (cac_lan[0][0], cac_lan[0][1][:, :2])


def khac_giua_phan_khuc(g: pd.DataFrame, mo_hinh=("GB",)) -> pd.DataFrame:
    """Uplift có khác nhau giữa các phân khúc không?

    Nếu phân khúc s nhạy hơn mức chung thì khi giảm giá, tỷ lệ của s trong lượng mua phải tăng. Hồi quy phần dư của tỷ lệ đó theo phần
    dư của ln(P) (cùng cách làm Double ML), chia cho tỷ lệ trung bình thì ra độ lệch beta_s - beta. Cột p: kiểm định Wald chung cho mọi
    phân khúc, giả thuyết là không phân khúc nào lệch."""
    e, R = phan_du(g, ("d", *COT_PK), mo_hinh=mo_hinh)
    ra = []
    for c in [c for c in NHOM_9 if (e["nhom"] == c).any()]:
        m = (e["nhom"] == c).to_numpy()
        x, S, w, cum = R[m, 1], R[m, 2:], e["trong_so"].to_numpy()[m], pd.factorize(e["i"][m])[0]
        A, tb = (w * x * x).sum(), np.average(e.loc[m, COT_PK], axis=0, weights=w)
        b = (w * x) @ S / A
        psi = np.column_stack([np.bincount(cum, w * x * (S[:, k] - x * b[k])) for k in range(len(SEG))]) / A
        V, k = psi.T @ psi, len(SEG) - 1                                     # các tỷ lệ cộng lại bằng 1 nên chỉ còn k chiều tự do
        ra.append(dict(nhom=c, p=chi2.sf(b[:k] @ np.linalg.solve(V[:k, :k], b[:k]), k),
                       **{f"lech_{s}": b[j] / tb[j] for j, s in enumerate(SEG)},
                       **{f"t_{s}": b[j] / np.sqrt(V[j, j]) for j, s in enumerate(SEG)}))
    return pd.DataFrame(ra).set_index("nhom")


def hoi_quy_thang(g: pd.DataFrame, kiem_soat: bool) -> pd.Series:
    """Đối chứng không dùng học máy: hồi quy sai phân có trọng số, biến giả tuần, có hoặc không có trưng bày và tờ rơi."""
    g = g.sort_values(["i", "WEEK_NO"]).reset_index(drop=True)
    nh = g.groupby("i")
    cot, giu = ["d", *(["tb", "tr"] if kiem_soat else [])], (g["WEEK_NO"] - nh["WEEK_NO"].shift(1) == 1).to_numpy()
    D, e, ra = np.column_stack([(g[c] - nh[c].shift(1)).to_numpy() for c in ("y", *cot)])[giu], g[giu], {}
    for c in [c for c in NHOM_9 if (e["nhom"] == c).any()]:
        m = (e["nhom"] == c).to_numpy()
        X = np.column_stack([D[m, 1:], pd.get_dummies(e.loc[m, "WEEK_NO"]).to_numpy(float)])
        s = np.sqrt(e.loc[m, "trong_so"].to_numpy())
        ra[c] = np.linalg.lstsq(X * s[:, None], D[m, 0] * s, rcond=None)[0][0]
    return pd.Series(ra)


def anh_huong(e: pd.DataFrame, R: np.ndarray) -> pd.DataFrame:
    """Bỏ lần lượt từng nhóm hàng nhỏ: beta thấp nhất, cao nhất, và nhóm hàng nhỏ làm beta đổi nhiều nhất."""
    ra = []
    for c in [c for c in NHOM_9 if (e["nhom"] == c).any()]:
        m = (e["nhom"] == c).to_numpy()
        w = e["trong_so"].to_numpy()[m]
        d = pd.DataFrame({"i": e["i"][m].to_numpy(), "xx": w * R[m, 1] ** 2, "xy": w * R[m, 1] * R[m, 0]}).groupby("i").sum()
        b, bo = d["xy"].sum() / d["xx"].sum(), (d["xy"].sum() - d["xy"]) / (d["xx"].sum() - d["xx"])
        k = (bo - b).abs().idxmax()
        ra.append(dict(nhom=c, bo_1_thap_nhat=bo.min(), bo_1_cao_nhat=bo.max(), nhom_nho_anh_huong_nhat=k.split("|", 1)[1],
                       beta_khi_bo_nhom_do=bo[k], ty_trong_nhom_do=d["xx"][k] / d["xx"].sum()))
    return pd.DataFrame(ra).set_index("nhom")


def trung_binh_theo_doanh_so(e: pd.DataFrame, R: np.ndarray, se_toi_da: float = 1.5) -> pd.Series:
    """Ước lượng beta riêng cho từng nhóm hàng nhỏ rồi lấy trung bình theo doanh số (bỏ nhóm có sai số chuẩn từ 1,5 trở lên, TAM).

    Bản chính là một hồi quy chung nên nhóm hàng nhỏ hay đổi giá có tiếng nói lớn hơn. Bản này bỏ ảnh hưởng đó để so sánh."""
    d = pd.DataFrame({"i": e["i"], "x": R[:, 1], "y": R[:, 0]}).assign(xx=lambda t: t["x"] ** 2, xy=lambda t: t["x"] * t["y"])
    k = d.groupby("i").agg(xx=("xx", "sum"), xy=("xy", "sum"), so=("x", "size"))
    k["b"] = k["xy"] / k["xx"]
    du = ((d["y"] - d["i"].map(k["b"]) * d["x"]) ** 2).groupby(d["i"]).sum()
    k = k.assign(se=np.sqrt(du / (k["so"] - 1) / k["xx"]), w=e.groupby("i")["ds"].mean(), nhom=e.groupby("i")["nhom"].first())
    k = k[k["se"] < se_toi_da]
    return (k["w"] * k["b"]).groupby(k["nhom"]).sum() / k.groupby("nhom")["w"].sum()


def trong_so_theo_phuong_sai(g: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """Kiểm tra có cần trọng số không, theo cách Solon, Haider & Wooldridge (2015) gợi ý: hồi quy bình phương phần dư của bản KHÔNG trọng số
    theo 1/(số hộ mua trung bình). Ra phương sai = a + b/n. Trả về (trọng số 1/(a + b/n), bảng a, b theo nhóm hàng)."""
    e, R = phan_du(g.assign(trong_so=1.0), mo_hinh=("GB",))
    u = R[:, 0] - e["nhom"].map(uoc_luong(e, R)["beta"]).to_numpy() * R[:, 1]
    n = e["i"].map(g.groupby("i")["n"].mean()).to_numpy()
    ab = {c: np.linalg.lstsq(np.column_stack([np.ones(m.sum()), 1 / n[m]]), u[m] ** 2, rcond=None)[0].clip(min=1e-6)
          for c in NHOM_9 if (m := (e["nhom"] == c).to_numpy()).any()}
    ab = pd.DataFrame(ab, index=["phuong_sai_a", "phuong_sai_b"]).T
    return 1 / (g["nhom"].map(ab["phuong_sai_a"]) + g["nhom"].map(ab["phuong_sai_b"]) / g["trong_so"]), ab


def doi_chieu_econml(g: pd.DataFrame) -> pd.Series:
    """Cùng bài toán, giao cho thư viện EconML (LinearDML) giải: beta phải gần với code tự viết."""
    from econml.dml import LinearDML
    g = g.sort_values(["i", "WEEK_NO"]).reset_index(drop=True)
    nh, W = g.groupby("i"), ["tb", "tr"]
    giu = (g["WEEK_NO"] - nh["WEEK_NO"].shift(1) == 1).to_numpy()
    e, c = g[giu], pd.Categorical(g["nhom"], NHOM_9).codes[giu]
    sai_phan = {k: (g[k] - nh[k].shift(1)).to_numpy()[giu] for k in ("y", "d")}
    m = LinearDML(model_y=_hoc("GB"), model_t=_hoc("GB"), fit_cate_intercept=False, cv=GroupKFold(SO_PHAN), random_state=SEED)
    m.fit(sai_phan["y"], sai_phan["d"], X=np.eye(len(NHOM_9))[c][:, np.unique(c)], groups=pd.factorize(e["i"])[0],
          W=np.column_stack([g[W].to_numpy(float)[giu], nh[W].shift(1).to_numpy(float)[giu], e["WEEK_NO"], c]),
          sample_weight=e["trong_so"].to_numpy(), inference=None)
    return pd.Series(np.ravel(m.coef_), index=[NHOM_9[k] for k in np.unique(c)])


def do_ca_nhom_hang(g: pd.DataFrame) -> pd.DataFrame:
    """Gộp mỗi nhóm hàng lớn thành MỘT chuỗi theo tuần rồi hồi quy sai phân, có trưng bày, tờ rơi và biến giả tuần chung.

    Bản chính đo ở nhóm hàng nhỏ. Khi giảm giá cả nhóm hàng lớn, khách có thể chỉ đổi từ món này sang món kia (gà sang bò), và phần đó
    không phải mua thêm. Đo ở mức nhóm lớn thì phần đổi qua lại tự triệt tiêu. Ít dữ liệu nên sai số lớn. Sai số gom cụm theo tuần."""
    w = g.groupby("i")["ds"].transform("mean")
    z = g[["d", "tb", "tr"]].mul(w, axis=0).assign(nhom=g["nhom"], WEEK_NO=g["WEEK_NO"], ds=g["ds"], w=w).groupby(["nhom", "WEEK_NO"]).sum()
    z = z[["d", "tb", "tr"]].div(z["w"], axis=0).assign(y=np.log(z["ds"])).groupby(level="nhom").diff().dropna().reset_index()
    ten = [c for c in NHOM_9 if (z["nhom"] == c).any()]
    X = np.column_stack([*((z["nhom"] == c) * z[v] for v in ("d", "tb", "tr") for c in ten), pd.get_dummies(z["WEEK_NO"])]).astype(float)
    A = np.linalg.pinv(X.T @ X)
    b = A @ X.T @ z["y"].to_numpy()
    S = np.zeros((z["WEEK_NO"].nunique(), X.shape[1]))
    np.add.at(S, pd.factorize(z["WEEK_NO"])[0], X * (z["y"].to_numpy() - X @ b)[:, None])
    return pd.DataFrame({"ca_nhom_hang": b[:len(ten)], "ca_nhom_hang_se": np.sqrt(np.diag(A @ (S.T @ S) @ A))[:len(ten)]}, index=ten)


def do_nhay_beta(g0: pd.DataFrame, chinh: pd.Series, er: tuple) -> pd.DataFrame:
    """beta theo từng cách làm khác. g0: bảng CHƯA lọc ty_le_tuan. Trừ cột 'chinh', các cột khác dùng 1 mô hình học, 1 lần chia."""
    g, b = g0[g0["ty_le_tuan"] >= TY_LE_TUAN], lambda d, **k: uoc_luong(*phan_du(d, **{"mo_hinh": ("GB",), **k}))["beta"]
    giua = (g["WEEK_NO"].min() + g["WEEK_NO"].max()) / 2
    w_ps, ab = trong_so_theo_phuong_sai(g)

    def cong_don(so_tuan: int) -> pd.Series:   # tổng tác động của tuần này và các tuần trước: có mua trữ thì tổng nhỏ hơn hẳn
        c = ["d", *(f"d_truoc_{j}" for j in range(1, so_tuan))]
        return uoc_luong(*phan_du(g.dropna(subset=c), c, mo_hinh=("GB",)), to_hop=(1,) * so_tuan)["beta"]
    ra = {"chinh": chinh, "chi_GB": b(g), "chi_ET": b(g, mo_hinh=("ET",)), "chi_LA": b(g, mo_hinh=("LA",)),
          "tru_trung_binh_WG": b(g, kieu="WG"),
          "econml_LinearDML": doi_chieu_econml(g),
          "khong_trung_bay_to_roi": b(g.assign(tb=0.0, tr=0.0)),
          "hoi_quy_thang": hoi_quy_thang(g, True), "hoi_quy_thang_khong_kiem_soat": hoi_quy_thang(g, False),
          "tong_3_tuan": cong_don(3), "tong_5_tuan": cong_don(5),
          "do_bang_so_ho_mua": b(g.assign(y=np.log(g["n"]))), "do_bang_so_luong": b(g.assign(y=np.log(g["sl"]))),
          "cat_1pct_chi_tieu_lon": b(g.assign(y=np.log(g["ds_cat"]))),
          "trong_so_deu": b(g.assign(trong_so=1.0)), "trong_so_phuong_sai": b(g.assign(trong_so=w_ps)),
          "trung_binh_theo_doanh_so": trung_binh_theo_doanh_so(*er),
          "tuan_70": b(g0[g0["ty_le_tuan"] >= 0.70]), "tuan_95": b(g0[g0["ty_le_tuan"] >= 0.95]),
          "nua_dau": b(g[g["WEEK_NO"] <= giua]), "nua_sau": b(g[g["WEEK_NO"] > giua]),
          # dạng hàm: thêm d bình phương, |t| < 1,96 thì dạng lũy thừa đủ dùng
          "bac_hai_t": uoc_luong(*phan_du(g.assign(d2=g["d"] ** 2), ("d", "d2"), mo_hinh=("GB",)), to_hop=(0, 1))["t"]}
    return pd.DataFrame(ra).reindex(chinh.index).join(do_ca_nhom_hang(g)).join(ab).join(anh_huong(*er))


# ======================================================================= 3. src/model_driven/evaluation_uplift.py
def gio_theo_nhom(tx: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(giỏ: tổng tiền, hộ, ngày, phân khúc; chi tiêu của từng giỏ theo nhóm hàng). tx cần cột nhom, segment."""
    gio = tx.groupby("BASKET_ID").agg(tong=("SALES_VALUE", "sum"), household_key=("household_key", "first"), DAY=("DAY", "first"),
                                      segment=("segment", "first"))
    gio["tong"] = gio["tong"].astype(float)
    return gio, tx.groupby(["BASKET_ID", "nhom"])["SALES_VALUE"].sum().astype(float).unstack(fill_value=0.0).reindex(gio.index)


def bang_danh_gia(gio, gc, h: pd.DataFrame, beta: pd.Series | pd.DataFrame, uu_dai: pd.DataFrame, ngay_dot: int,
                  cua_so: int = CUA_SO) -> tuple[pd.DataFrame, dict]:
    """uu_dai: cột offer_id, nhom, x. Trả về (bảng phân khúc x ưu đãi, {(phân khúc, nhóm hàng): tập hộ dùng được}).

    beta: một số cho mỗi nhóm hàng (bản chính), hoặc bảng nhóm hàng x phân khúc (chỉ dùng cho độ nhạy).

    uplift  = tỷ trọng nhóm hàng trong giỏ * (k - 1),  k = (1 - x) ** beta = lượng mua khi có ưu đãi / khi không có
    chi_phi = tỷ trọng * x * k                         (tính cả phần giảm trên lượng mua thêm)
    phu_hop = tỷ lệ hộ của phân khúc đã mua nhóm hàng trong `cua_so` ngày cuối"""
    gan, N, ra, ho = gio["DAY"] > gio["DAY"].max() - cua_so, h["segment"].value_counts(), [], {}
    for s in SEG:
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


# ======================================================================= 4. src/model_driven/promethee_chung.py
def nguong(E: pd.DataFrame) -> dict:
    """q = chênh lệch nhỏ nhất, p = chênh lệch lớn nhất. PAPER: Podvezko & Podviezko (2010). Có ý kiến chuyên gia thì thay ở đây.

    Tính MỘT lần trên bảng chính rồi giữ nguyên cho mọi phép thử độ nhạy: q, p là sở thích của người quyết định, không phải của dữ liệu.
    Tính lại ngưỡng theo từng bảng thì chỉ một ô thay đổi cũng làm đảo cả bảng hạng."""
    return {c: T.nguong(E[c]) for c in TIEU_CHI}


def xep_hang_chung(E: pd.DataFrame, w=T.W, ng: dict | None = None) -> pd.DataFrame:
    """PROMETHEE I, II, III chạy MỘT lần trên mọi cặp phân khúc x ưu đãi, để phi cùng thang và dùng được cho PROMETHEE V."""
    thu_tu = {s: i for i, s in enumerate(SEG)}
    E = E.assign(_s=E["segment"].map(thu_tu)).sort_values(["_s", "offer_id"]).drop(columns="_s").reset_index(drop=True)
    ng = ng or nguong(E)
    kq = pm.chay_promethee(E[TIEU_CHI].to_numpy(float), HUONG, w, [dict(loai="linear", q=ng[c][0], p=ng[c][1]) for c in TIEU_CHI],
                           C.ALPHA, C.KIEU_SIGMA)
    G = E.assign(phi_cong=kq["phi_cong"], phi_tru=kq["phi_tru"], phi=kq["phi"])
    G["hang"] = G.groupby("segment")["phi"].rank(ascending=False, method="min").astype(int)
    dau = {s: d["hang"].idxmin() for s, d in G.groupby("segment")}            # trùng hạng 1 thì lấy mã nhỏ hơn
    G["ngang_hang_1"] = [i == dau[s] or kq["quan_he_III"][dau[s], i] == "I" for i, s in enumerate(G["segment"])]
    G["khong_so_sanh_voi_hang_1"] = [i != dau[s] and kq["quan_he_I"][dau[s], i] == "R" for i, s in enumerate(G["segment"])]
    return G.assign(_s=G["segment"].map(thu_tu)).sort_values(["_s", "hang", "offer_id"]).drop(columns="_s").reset_index(drop=True)


def hang_1(G: pd.DataFrame) -> pd.Series:
    return G[G["hang"] == 1].drop_duplicates("segment").set_index("segment")["offer_id"].reindex(SEG)


def khoang_ngan_sach(G: pd.DataFrame) -> tuple[float, float]:
    """(ít nhất để mỗi phân khúc có 1 ưu đãi, chi phí khi mọi phân khúc nhận ưu đãi hạng 1)."""
    return float(G.groupby("segment")["chi_phi_dot"].min().sum()), float(G[G["hang"] == 1].drop_duplicates("segment")["chi_phi_dot"].sum())


def promethee_v(G: pd.DataFrame, B: float) -> pd.DataFrame | None:
    """max sum(phi z) với sum(chi_phi_dot z) <= B, mỗi phân khúc đúng 1 ưu đãi, z nhị phân. B không đủ thì trả về None.

    PAPER: Brans & Mareschal (2005), công thức 5.25-5.27."""
    co = [s for s in SEG if (G["segment"] == s).any()]
    A = np.array([(G["segment"] == s).to_numpy(float) for s in co])
    r = milp(-G["phi"].to_numpy(), integrality=np.ones(len(G)), bounds=Bounds(0, 1),
             constraints=[LinearConstraint(A, 1, 1), LinearConstraint(G["chi_phi_dot"].to_numpy()[None, :], -np.inf, B)])
    return None if r.x is None else G[r.x > 0.5].set_index("segment").loc[co].reset_index()


def luoi_trong_so(m: int = 10) -> list[tuple]:
    return [(i / m, j / m, (m - i - j) / m) for i, j in itertools.product(range(m + 1), repeat=2) if i + j <= m]


def dem(cac_top: list[pd.Series]) -> pd.DataFrame:
    """Số lần mỗi ưu đãi đứng hạng 1, theo phân khúc."""
    return pd.DataFrame({s: pd.Series([t[s] for t in cac_top]).value_counts() for s in SEG}).fillna(0).astype(int).sort_index()


# ======================================================================= 5. src/model_driven/do_nhay_uplift.py
def dem_dai(cac_top: list[pd.Series], phep_thu: str) -> pd.DataFrame:
    """Bảng dài: mỗi dòng là số lần một ưu đãi đứng hạng 1 trong một phân khúc."""
    d = dem(cac_top).rename_axis("offer_id").reset_index().melt("offer_id", var_name="segment", value_name="so_lan")
    return d[d["so_lan"] > 0].assign(phep_thu=phep_thu, cau_hinh="", tong_lan=len(cac_top), giong_ban_chinh=np.nan)[COT_NHAY]


COT_NHAY = ["phep_thu", "cau_hinh", "segment", "offer_id", "so_lan", "tong_lan", "giong_ban_chinh"]


def giong(G: pd.DataFrame, G_khac: pd.DataFrame) -> float:
    """Tương quan hạng Spearman với bản chính, tính trong từng phân khúc rồi lấy trung bình."""
    d = pd.concat([x.set_index(["segment", "offer_id"])["hang"] for x in (G, G_khac)], axis=1, keys=["a", "b"])
    return float(np.mean([spearmanr(x["a"], x["b"])[0] for _, x in d.groupby(level="segment")]))


def do_nhay_hang(G, E, ng, U, danh_gia, K=None, L=None) -> pd.DataFrame:
    """Hạng 1 đổi thế nào khi đổi trọng số, beta, cửa sổ, ngưỡng. danh_gia(beta, cua_so) trả về bảng đánh giá mới.

    Ngưỡng q, p giữ nguyên của bản chính, trừ các dòng ghi rõ là đổi ngưỡng."""
    ra = [dem_dai([hang_1(xep_hang_chung(E, w, ng)) for w in luoi_trong_so()], "trong_so")]
    rng, tops = np.random.default_rng(SEED), []
    for _ in range(SO_LAN_LAY_MAU):                                          # PAPER: Krinsky & Robb (1986). Số lần: TAM
        k = (1 - E["x"]) ** E["nhom"].map(U["beta"] + rng.normal(size=len(U)) * U["se"])
        tops.append(hang_1(xep_hang_chung(E.assign(uplift=E["ty_trong"] * (k - 1), chi_phi=E["ty_trong"] * E["x"] * k), ng=ng)))
    ra.append(dem_dai(tops, "lay_mau_beta"))
    ch = {"bản chính": G}
    ch |= {f"cửa sổ {n} ngày": xep_hang_chung(danh_gia(U["beta"], n), ng=ng) for n in (39, 56)}
    ch |= {f"p nhân {m}": xep_hang_chung(E, ng={c: (q, p * m) for c, (q, p) in ng.items()}) for m in (0.5, 2)}
    ch["chạy riêng từng phân khúc, ngưỡng chung"] = pd.concat([xep_hang_chung(E[E["segment"] == s], ng=ng) for s in SEG])
    ch["chạy riêng từng phân khúc, ngưỡng riêng"] = pd.concat([xep_hang_chung(E[E["segment"] == s]) for s in SEG])
    if K is not None:
        for ten in ("chi_GB", "chi_ET", "chi_LA", "tru_trung_binh_WG", "tong_3_tuan", "tong_5_tuan", "do_bang_so_ho_mua",
                    "do_bang_so_luong", "trong_so_deu", "trong_so_phuong_sai", "trung_binh_theo_doanh_so", "ca_nhom_hang", "beta_khi_bo_nhom_do"):
            ch[f"beta: {ten}"] = xep_hang_chung(danh_gia(K[ten], CUA_SO), ng=ng)
    if L is not None:
        E_pk = danh_gia(pd.DataFrame({s: U["beta"] + L[f"lech_{s}"] for s in SEG}), CUA_SO)
        ch["beta: riêng từng phân khúc"] = xep_hang_chung(E_pk, ng=ng)
        ch["beta: riêng từng phân khúc, tính lại q và p"] = xep_hang_chung(E_pk)   # cho thấy vì sao phải giữ nguyên ngưỡng
    for ten, k in ch.items():
        ra.append(pd.DataFrame(dict(phep_thu="cau_hinh", cau_hinh=ten, segment=SEG, offer_id=hang_1(k).to_numpy(), so_lan=1, tong_lan=1,
                                    giong_ban_chinh=giong(G, k))))
    return pd.concat(ra, ignore_index=True)


# ======================================================================= dữ liệu giả cho test
def du_lieu_gia(beta: dict, lech: dict | None = None, so_nhom_nho: int = 60, so_tuan: int = 93, seed: int = 0) -> pd.DataFrame:
    """Bảng tuần giả có đáp án biết trước. Trưng bày và tờ rơi VỪA đi kèm giảm giá VỪA tự làm tăng lượng mua (gây nhiễu).

    lech: {(nhóm hàng, số thứ tự phân khúc): beta của phân khúc đó lệch bao nhiêu}, để thử khac_giua_phan_khuc."""
    rng, ra, ty = np.random.default_rng(seed), [], np.array([0.33, 0.19, 0.18, 0.04, 0.16, 0.10])
    for c, b in beta.items():
        bs = b + np.array([(lech or {}).get((c, j), 0.0) for j in range(len(SEG))])
        for k in range(so_nhom_nho):
            t = np.arange(so_tuan)
            bat = rng.random(so_tuan) < 0.35                                  # tuần có chương trình giảm giá
            x = np.where(bat, rng.uniform(0.05, 0.35, so_tuan), 0.0)
            tb = np.clip(np.where(bat, rng.uniform(0.1, 0.9, so_tuan), 0.0) + (rng.random(so_tuan) < 0.1) * 0.4, 0, 1)
            tr = np.clip(np.where(bat, rng.uniform(0.0, 0.8, so_tuan), 0.0) + (rng.random(so_tuan) < 0.1) * 0.3, 0, 1)
            nen = np.exp(rng.normal(4.5, 0.4) + 0.5 * np.sqrt(tb) + 0.3 * tr + 0.15 * np.sin(2 * np.pi * t / 52))
            pk = rng.poisson(nen[:, None] * ty * (1 - x)[:, None] ** (0.6 * bs))      # số hộ mua của từng phân khúc: 60% của phản ứng
            tien = pk * (1 - x)[:, None] ** (0.4 * bs) * rng.lognormal(1.0, 0.1, pk.shape)   # mỗi hộ mua nhiều hơn: 40% còn lại
            ds = np.maximum(tien.sum(axis=1), 1.0)
            ra.append(pd.DataFrame(dict(i=f"{c}|{k}", nhom=c, WEEK_NO=t + 9, n=np.maximum(pk.sum(axis=1), 1), ds=ds, x=x, tb=tb, tr=tr,
                                        **{ten: tien[:, j] / ds for j, ten in enumerate(COT_PK)})))
    return them_cot(pd.concat(ra, ignore_index=True).assign(ty_le_tuan=1.0))


def kiem_thu() -> None:
    dap_an = {"Produce": -1.2, "Beverages": -0.6}
    for seed in range(3):
        g = du_lieu_gia(dap_an, seed=seed)
        U, _ = bang_uplift(g, mo_hinh=("GB",), so_lan=1)
        k = pd.DataFrame({"dap_an": dap_an, "double_ml": U["beta"], "se": U["se"], "gia_duoc_beta": U["gia_duoc_beta"],
                          "do_bang_so_ho": uoc_luong(*phan_du(g.assign(y=np.log(g["n"])), mo_hinh=("GB",)))["beta"],
                          "thang_khong_kiem_soat": hoi_quy_thang(g, False), "thang_kiem_soat": hoi_quy_thang(g, True)})
        print(f"\nseed {seed}\n{k.round(3).to_string()}")
        L = khac_giua_phan_khuc(du_lieu_gia(dap_an, {("Produce", 4): -0.6}, seed=seed))
        print("Rau quả: phân khúc At Risk được đặt lệch -0,6. Đồ uống: không phân khúc nào lệch\n",
              L[["p", *[f"lech_{s}" for s in SEG]]].round(3).to_string())


# =======================================================================
def ghi(d: pd.DataFrame, ten: str, thu_muc: Path = RA) -> None:
    thu_muc.mkdir(parents=True, exist_ok=True)
    # 10 chữ số: chạy đa luồng làm chữ số thứ 15-16 đổi giữa hai lần chạy, ghi đủ thì git luôn báo file thay đổi
    d.to_csv(thu_muc / f"{ten}.csv", index=d.index.name is not None, encoding="utf-8-sig", float_format="%.10g")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    pd.set_option("display.width", 220)
    if "--kiem-thu" in sys.argv:
        return kiem_thu()
    nhanh, t = "--nhanh" in sys.argv, time.time()
    ra = RA / "nhanh" if nhanh else RA                                       # bản nhanh không ghi đè bản đủ
    tx = dh.doc_giao_dich(["household_key", "BASKET_ID", "DAY", "PRODUCT_ID", "STORE_ID", "QUANTITY", "SALES_VALUE", "RETAIL_DISC",
                           "COUPON_DISC", "COUPON_MATCH_DISC", "WEEK_NO"])
    sp = dh.doc_bang("product")
    h, _ = T.phan_khuc(tx)
    tx["nhom"] = tx["PRODUCT_ID"].map(dict(zip(sp["PRODUCT_ID"], map(T.nhom_hang, sp["DEPARTMENT"], sp["COMMODITY_DESC"]))))
    tx["segment"] = tx["household_key"].map(h.set_index("household_key")["segment"])

    # ---- data-driven
    g0 = bang_tuan(tx, sp)
    g = g0[g0["ty_le_tuan"] >= TY_LE_TUAN]
    print(f"[{time.time() - t:.0f} s] {g['i'].nunique()} nhóm hàng nhỏ, {len(g)} dòng, tuần {g['WEEK_NO'].min()}-{g['WEEK_NO'].max()}", flush=True)
    U, er = bang_uplift(g, mo_hinh=("GB",), so_lan=1) if nhanh else bang_uplift(g)
    print(f"\n[{time.time() - t:.0f} s] Uplift theo nhóm hàng\n", U.round(3).to_string(), flush=True)
    ghi(U, "uplift_nhom_hang", ra)
    if not U["giu"].any():
        raise SystemExit("Không nhóm hàng nào vừa có uplift khác 0 vừa qua giả dược, nên không có ưu đãi để xếp hạng.")
    K = L = None
    if not nhanh:
        K, L = do_nhay_beta(g0, U["beta"], er), khac_giua_phan_khuc(g)
        ghi(K, "uplift_do_nhay_beta", ra)
        ghi(L, "uplift_khac_phan_khuc", ra)
        print(f"\n[{time.time() - t:.0f} s] Độ nhạy của beta\n", K.T.map(lambda v: round(v, 2) if isinstance(v, float) else v).to_string())
        print("Hai nửa thời gian, tương quan hạng:", round(spearmanr(K["nua_dau"], K["nua_sau"])[0], 2))
        print("\nBeta của từng phân khúc lệch bao nhiêu so với beta chung\n", L.round(3).to_string(), flush=True)

    # ---- model-driven
    cd = dh.doc_bang("campaign_desc")
    ngay = int(np.ceil((cd["END_DAY"] - cd["START_DAY"] + 1).median()))      # DATA: độ dài trung vị của 30 chiến dịch
    o = T.doc_uu_dai().query("loai == 'C'").drop_duplicates("offer_id")[["offer_id", "category", "x"]].rename(columns={"category": "nhom"})
    o = o[o["nhom"].map(U["giu"])]
    gio, gc = gio_theo_nhom(tx)
    E, ho = bang_danh_gia(gio, gc, h, U["beta"], o, ngay)
    ng = nguong(E)
    G = xep_hang_chung(E, ng=ng)
    ghi(G, "uplift_xep_hang", ra)
    ghi(pd.DataFrame(ng, index=["q", "p"]).T.rename_axis("tieu_chi"), "uplift_nguong", ra)
    print(f"\n[{time.time() - t:.0f} s] Giữ {o['nhom'].nunique()} nhóm hàng, {len(o)} ưu đãi: {', '.join(o['offer_id'])}. Một đợt = {ngay} ngày. "
          f"Tổng phi = {G['phi'].sum():.1e}")
    print("\nq, p:", {c: (round(q, 6), round(p, 4)) for c, (q, p) in ng.items()})
    print("\nHạng trong từng phân khúc\n", G.pivot(index="offer_id", columns="segment", values="hang")[SEG].to_string())
    print("\nphi\n", G.pivot(index="offer_id", columns="segment", values="phi")[SEG].round(3).to_string())
    print("\nChampions\n", G[G["segment"] == "Champions"].round(4).to_string())
    print("\nNgang hạng 1 (PROMETHEE III):", {s: G.loc[(G["segment"] == s) & G["ngang_hang_1"], "offer_id"].tolist() for s in SEG})
    print("Không so được với hạng 1 (PROMETHEE I):", {s: G.loc[(G["segment"] == s) & G["khong_so_sanh_voi_hang_1"], "offer_id"].tolist() for s in SEG})

    thap, cao = khoang_ngan_sach(G)
    print(f"\nPROMETHEE V: ít nhất {thap:,.0f} USD, mọi phân khúc nhận hạng 1 {cao:,.0f} USD")
    pb, ds = [], []
    for muc, B in enumerate(np.ceil(np.linspace(thap, cao, SO_MUC_B)), 1):
        v = promethee_v(G, B)
        print(f"  B = {B:,.0f}:", dict(zip(v["segment"], v["offer_id"])), f"hộ {v['so_ho_nhan'].sum():,}, chi phí {v['chi_phi_dot'].sum():,.0f}, "
              f"mua thêm {v['mua_them_dot'].sum():,.0f}, tổng phi {v['phi'].sum():.3f}")
        pb.append(v.assign(muc=muc, ngan_sach=B)[["muc", "ngan_sach", "segment", "offer_id", "nhom", "x", "phi", "hang", "so_ho_nhan",
                                                  "chi_phi_dot", "mua_them_dot"]])
        ds += [dict(muc=muc, household_key=k, segment=r.segment, offer_id=r.offer_id) for r in v.itertuples() for k in sorted(ho[r.segment, r.nhom])]
    ghi(pd.concat(pb, ignore_index=True), "uplift_phan_bo", ra)
    assert not pd.DataFrame(ds).duplicated(["muc", "household_key"]).any(), "có hộ nhận 2 ưu đãi trong cùng một mức ngân sách"
    print("  Dưới mức ít nhất:", promethee_v(G, thap * 0.99))

    N = do_nhay_hang(G, E, ng, U, lambda b, n: bang_danh_gia(gio, gc, h, b, o, ngay, n)[0], K, L)
    ghi(N, "uplift_do_nhay_hang", ra)
    for ten in ("trong_so", "lay_mau_beta"):
        d = N[N["phep_thu"] == ten]
        print(f"\nHạng 1, {ten}, {d['tong_lan'].iloc[0]} lần\n", d.pivot(index="offer_id", columns="segment", values="so_lan")[SEG].fillna(0).astype(int).to_string())
    d = N[N["phep_thu"] == "cau_hinh"]
    print("\nHạng 1 theo cấu hình\n", d.pivot(index="cau_hinh", columns="segment", values="offer_id")[SEG].join(
        d.groupby("cau_hinh")["giong_ban_chinh"].first().round(2)).reindex(d["cau_hinh"].unique()).to_string())
    print(f"\nXong sau {time.time() - t:.0f} giây.")


if __name__ == "__main__":
    main()
