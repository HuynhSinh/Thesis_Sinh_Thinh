"""Uplift, bước 2 [Thịnh]: uplift của giảm giá theo nhóm hàng, bằng Double Machine Learning. Nhãn: PAPER (cách làm), DATA (số).

Chạy từ gốc repo:  python -m src.data_driven.uplift_giam_gia     (sau bang_tuan; bản đủ mất nhiều phút)

Mô hình (mục 3 của notes/tuan-4/ke-hoach-data-driven.md):
  ln(S_it) = beta_c * ln(P_it) + g(W_it) + alpha_i + u_it          uplift_c(x) = (1 - x) ** beta_c - 1
  i = nhóm hàng nhỏ, t = tuần, c = nhóm hàng lớn, S = lượng mua tính bằng tiền theo giá gốc, P = 1 - mức giảm,
  W = tỷ lệ cửa hàng có trưng bày, có tờ rơi, tuần, nhóm hàng
Dạng lũy thừa theo chỉ số giá: SCAN*PRO, van Heerde, Leeflang & Wittink (2002). Khử alpha_i bằng sai phân, chia mẫu theo i: Clarke &
Polselli (2026). Phần dư hồi quy theo phần dư, 5 phần, 11 cách chia rồi lấy trung vị: Chernozhukov và cộng sự (2018).
Giữ nhóm hàng khi |t| > 1,96, giả dược (mức giảm TUẦN SAU) có |t| < 1,96 và beta < 0: Athey & Imbens (2017).

Đầu ra (data/processed/tuan-4/, mỗi file 9 dòng, một dòng một nhóm hàng):
  uplift_nhom_hang.csv        beta, sai số, giả dược, giữ hay loại, uplift 10% và 20% kèm khoảng tin cậy 95%
  uplift_do_nhay_beta.csv     beta theo từng cách làm khác (--nhanh thì bỏ)
  uplift_khac_phan_khuc.csv   uplift có khác nhau giữa các phân khúc không (--nhanh thì bỏ)
và data/interim/tuan-4/uplift_nhom_hang.parquet (chỉ local): cùng bảng đầu, đủ chữ số, cho bước 3.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd
from joblib import Parallel, cpu_count, delayed, parallel_config
from scipy.stats import chi2, spearmanr
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor
from sklearn.linear_model import Lasso
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from src import config as C
from src import luu_bang as lb
from src.data_driven.bang_tuan import loc_tuan

LENH = "python -m src.data_driven.uplift_giam_gia"
NHOM_9, SEG = C.T4_NHOM_9, C.T4_SEG


# ---------------------------------------------------------------------------- Double ML
def _hoc(ten: str):
    ts = C.T4U_THAM_SO_HOC[ten]
    if ten == "GB":
        return HistGradientBoostingRegressor(**ts, random_state=C.SEED)
    if ten == "ET":
        return ExtraTreesRegressor(**ts, random_state=C.SEED)
    return Lasso(**ts, precompute=True)   # precompute: cùng kết quả, nhanh hơn khoảng 25 lần


def _hoc_va_doan(ten: str, Z: np.ndarray, y: np.ndarray, w: np.ndarray, co: np.ndarray, thu: np.ndarray) -> np.ndarray:
    """Học trên các dòng `co`, dự đoán các dòng `thu`. Tách riêng để chạy song song."""
    return _hoc(ten).fit(Z[co], y[co], sample_weight=w[co]).predict(Z[thu])


def cac_nhom(e: pd.DataFrame) -> list[str]:
    """Các nhóm hàng lớn có trong bảng, theo thứ tự T4_NHOM_9."""
    return [c for c in NHOM_9 if (e["nhom"] == c).any()]


def phan_du(g: pd.DataFrame, bien=("d",), kieu: str = "FD", mo_hinh=C.T4U_MO_HINH, seed: int = C.SEED) -> tuple[pd.DataFrame, np.ndarray]:
    """Double ML, bước 1: phần dư của y và của từng biến tác động. Dự đoán ngoài mẫu, chia T4U_SO_PHAN phần theo nhóm hàng nhỏ.

    kieu = "FD": sai phân, bản exact (đưa cả W_t và W_{t-1} vào hàm g). kieu = "WG": trừ trung bình của chính nhóm hàng nhỏ.
    Trả về (các dòng dùng được, ma trận phần dư: cột 0 là y, các cột sau theo thứ tự của bien). Ô thiếu dữ liệu là NaN."""
    g = g.sort_values(["i", "WEEK_NO"]).reset_index(drop=True)
    nh, W = g.groupby("i"), ["tb", "tr"]
    if kieu == "FD":
        giu = (g["WEEK_NO"] - nh["WEEK_NO"].shift(1) == 1).to_numpy()
        V = np.column_stack([(g[c] - nh[c].shift(1)).to_numpy() for c in ("y", *bien)])
        X = np.column_stack([g[W].to_numpy(float), nh[W].shift(1).to_numpy(float)])
    elif kieu == "WG":
        giu = np.ones(len(g), bool)
        V = np.column_stack([(g[c] - nh[c].transform("mean")).to_numpy() for c in ("y", *bien)])
        X = np.column_stack([g[W].to_numpy(float), g[W].to_numpy(float) - nh[W].transform("mean").to_numpy(float)])
    else:
        raise ValueError(f"kieu phải là 'FD' hoặc 'WG', nhận '{kieu}'")
    e, V, X = g[giu].reset_index(drop=True), V[giu], X[giu]
    c, w = pd.Categorical(e["nhom"], NHOM_9).codes, e["trong_so"].to_numpy()
    dau_vao = {"cay": np.column_stack([X, e["WEEK_NO"], c])}
    if "LA" in mo_hinh:   # Lasso: đa thức bậc 3 của trưng bày, tờ rơi, cộng biến giả nhóm hàng và tuần
        P = PolynomialFeatures(3, include_bias=False).fit_transform(StandardScaler().fit_transform(X))
        dau_vao["LA"] = np.column_stack([StandardScaler().fit_transform(P), np.eye(len(NHOM_9))[c],
                                         np.eye(int(e["WEEK_NO"].max()) + 1)[e["WEEK_NO"]]])
    # Mỗi (lượt, biến, mô hình học) là một việc độc lập. main() mở song_song() để chạy nhiều việc cùng lúc, không thì chạy lần lượt.
    viec = [(hoc[~np.isnan(V[hoc, j])], thu, j) for hoc, thu in chia_mau(e["i"], seed) for j in range(V.shape[1])]
    du = Parallel()(delayed(_hoc_va_doan)(m, dau_vao["LA" if m == "LA" else "cay"], V[:, j], w, co, thu)
                    for co, thu, j in viec for m in mo_hinh)
    R, k = np.full_like(V, np.nan), len(mo_hinh)
    for v, (_, thu, j) in enumerate(viec):
        R[thu, j] = V[thu, j] - np.mean(du[v * k:(v + 1) * k], axis=0)
    return e, R


def song_song():
    """Mở nhiều tiến trình, mỗi tiến trình một nhân thật. Chỉ để nhanh hơn: kết quả không đổi (sai khác ở mức làm tròn của máy)."""
    return parallel_config(backend="loky", n_jobs=max(1, cpu_count(only_physical_cores=True)), inner_max_num_threads=1)


def chia_mau(i: pd.Series, seed: int = C.SEED):
    """(phần học, phần thử) của từng lượt. Cả một nhóm hàng nhỏ luôn nằm trọn ở một phía."""
    return GroupKFold(C.T4U_SO_PHAN, shuffle=True, random_state=seed).split(np.zeros(len(i)), groups=i)


def uoc_luong(e: pd.DataFrame, R: np.ndarray, to_hop=None) -> pd.DataFrame:
    """Double ML, bước 2: phần dư y hồi quy theo phần dư tác động, riêng từng nhóm hàng, trọng số = số hộ mua trung bình.

    to_hop: tổ hợp các hệ số cần lấy, ví dụ (0, 1) = hệ số thứ hai, (1, 1, 1) = tổng ba hệ số. Mặc định hệ số đầu.
    Sai số chuẩn gom cụm theo nhóm hàng nhỏ."""
    v, ra, du = np.eye(R.shape[1] - 1)[0] if to_hop is None else np.asarray(to_hop, float), [], ~np.isnan(R).any(axis=1)
    for c in cac_nhom(e):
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


def uplift(x, beta):
    """Lượng mua tăng thêm khi giảm giá x (0,2 = 20%), tính theo tỷ lệ: (1 - x) ** beta - 1."""
    return (1 - x) ** beta - 1


def bang_uplift(g: pd.DataFrame, muc=C.T4U_MUC_GIAM, mo_hinh=C.T4U_MO_HINH, so_lan: int = C.T4U_SO_LAN_CHIA) -> tuple[pd.DataFrame, tuple]:
    """Bảng chính: beta, giả dược, quyết định giữ hay loại, uplift kèm khoảng tin cậy 95%.

    Giả dược: thêm mức giảm TUẦN SAU vào mô hình. Nó không thể làm tăng lượng mua tuần này nên hệ số phải gần 0.
    Trả về thêm phần dư của lần chia đầu, để kiểm ảnh hưởng của từng nhóm hàng nhỏ."""
    cac_lan = [phan_du(g, ("d", "d_sau"), mo_hinh=mo_hinh, seed=C.SEED + s) for s in range(so_lan)]
    U = gop_trung_vi([uoc_luong(e, R[:, :2]) for e, R in cac_lan])
    gd = gop_trung_vi([uoc_luong(e, R, (0, 1)) for e, R in cac_lan])
    U["gia_duoc_beta"], U["gia_duoc_t"] = gd["beta"], gd["t"]
    U["khac_0"], U["qua_gia_duoc"] = U["t"].abs() > C.T4U_T_NGUONG, U["gia_duoc_t"].abs() < C.T4U_T_NGUONG
    U["giu"] = U["khac_0"] & U["qua_gia_duoc"] & (U["beta"] < 0)
    U["so_lan_giu"] = sum(((a["t"] < -C.T4U_T_NGUONG) & (b["t"].abs() < C.T4U_T_NGUONG)).astype(int) for a, b in   # xét riêng từng lần chia
                          ((uoc_luong(e, R[:, :2]), uoc_luong(e, R, (0, 1))) for e, R in cac_lan))
    for x in muc:
        for ten, b in (("", U["beta"]), ("_thap", U["beta"] + C.T4U_T_NGUONG * U["se"]), ("_cao", U["beta"] - C.T4U_T_NGUONG * U["se"])):
            U[f"uplift_{round(100 * x)}{ten}"] = uplift(x, b)
        U[f"ty_le_dong_giam_tu_{round(100 * x)}"] = (g["x"] >= x).groupby(g["nhom"]).mean()   # mức x có nằm trong vùng dữ liệu không
    return U, (cac_lan[0][0], cac_lan[0][1][:, :2])


# ---------------------------------------------------------------------------- uplift có khác nhau giữa các phân khúc không
def khac_giua_phan_khuc(g: pd.DataFrame, mo_hinh=("GB",)) -> pd.DataFrame:
    """Nếu phân khúc s nhạy hơn mức chung thì khi giảm giá, tỷ lệ của s trong lượng mua phải tăng. Hồi quy phần dư của tỷ lệ đó theo
    phần dư của ln(P) (cùng cách làm Double ML), chia cho tỷ lệ trung bình thì ra độ lệch beta_s - beta. Cột p: kiểm định Wald chung
    cho mọi phân khúc, giả thuyết là không phân khúc nào lệch."""
    e, R = phan_du(g, ("d", *C.T4U_COT_PK), mo_hinh=mo_hinh)
    ra = []
    for c in cac_nhom(e):
        m = (e["nhom"] == c).to_numpy()
        x, S, w, cum = R[m, 1], R[m, 2:], e["trong_so"].to_numpy()[m], pd.factorize(e["i"][m])[0]
        A, tb = (w * x * x).sum(), np.average(e.loc[m, C.T4U_COT_PK], axis=0, weights=w)
        b = (w * x) @ S / A
        psi = np.column_stack([np.bincount(cum, w * x * (S[:, k] - x * b[k])) for k in range(len(SEG))]) / A
        V, k = psi.T @ psi, len(SEG) - 1                                     # các tỷ lệ cộng lại bằng 1 nên chỉ còn k chiều tự do
        ra.append(dict(nhom=c, p=chi2.sf(b[:k] @ np.linalg.solve(V[:k, :k], b[:k]), k),
                       **{f"lech_{s}": b[j] / tb[j] for j, s in enumerate(SEG)},
                       **{f"t_{s}": b[j] / np.sqrt(V[j, j]) for j, s in enumerate(SEG)}))
    return pd.DataFrame(ra).set_index("nhom")


# ---------------------------------------------------------------------------- các cách làm khác, để so với bản chính
def hoi_quy_thang(g: pd.DataFrame, kiem_soat: bool) -> pd.Series:
    """Đối chứng không dùng học máy: hồi quy sai phân có trọng số, biến giả tuần, có hoặc không có trưng bày và tờ rơi."""
    g = g.sort_values(["i", "WEEK_NO"]).reset_index(drop=True)
    nh = g.groupby("i")
    cot, giu = ["d", *(["tb", "tr"] if kiem_soat else [])], (g["WEEK_NO"] - nh["WEEK_NO"].shift(1) == 1).to_numpy()
    D, e, ra = np.column_stack([(g[c] - nh[c].shift(1)).to_numpy() for c in ("y", *cot)])[giu], g[giu], {}
    for c in cac_nhom(e):
        m = (e["nhom"] == c).to_numpy()
        X = np.column_stack([D[m, 1:], pd.get_dummies(e.loc[m, "WEEK_NO"]).to_numpy(float)])
        s = np.sqrt(e.loc[m, "trong_so"].to_numpy())
        ra[c] = np.linalg.lstsq(X * s[:, None], D[m, 0] * s, rcond=None)[0][0]
    return pd.Series(ra)


def anh_huong(e: pd.DataFrame, R: np.ndarray) -> pd.DataFrame:
    """Bỏ lần lượt từng nhóm hàng nhỏ: beta thấp nhất, cao nhất, và nhóm hàng nhỏ làm beta đổi nhiều nhất."""
    ra = []
    for c in cac_nhom(e):
        m = (e["nhom"] == c).to_numpy()
        w = e["trong_so"].to_numpy()[m]
        d = pd.DataFrame({"i": e["i"][m].to_numpy(), "xx": w * R[m, 1] ** 2, "xy": w * R[m, 1] * R[m, 0]}).groupby("i").sum()
        b, bo = d["xy"].sum() / d["xx"].sum(), (d["xy"].sum() - d["xy"]) / (d["xx"].sum() - d["xx"])
        k = (bo - b).abs().idxmax()
        ra.append(dict(nhom=c, bo_1_thap_nhat=bo.min(), bo_1_cao_nhat=bo.max(), nhom_nho_anh_huong_nhat=k.split("|", 1)[1],
                       beta_khi_bo_nhom_do=bo[k], ty_trong_nhom_do=d["xx"][k] / d["xx"].sum()))
    return pd.DataFrame(ra).set_index("nhom")


def trung_binh_theo_doanh_so(e: pd.DataFrame, R: np.ndarray, se_toi_da: float = C.T4U_SE_TOI_DA) -> pd.Series:
    """Ước lượng beta riêng cho từng nhóm hàng nhỏ rồi lấy trung bình theo doanh số (bỏ nhóm có sai số chuẩn quá lớn, TAM).

    Bản chính là một hồi quy chung nên nhóm hàng nhỏ hay đổi giá có tiếng nói lớn hơn. Bản này bỏ ảnh hưởng đó để so sánh."""
    d = pd.DataFrame({"i": e["i"], "x": R[:, 1], "y": R[:, 0]}).assign(xx=lambda t: t["x"] ** 2, xy=lambda t: t["x"] * t["y"])
    k = d.groupby("i").agg(xx=("xx", "sum"), xy=("xy", "sum"), so=("x", "size"))
    k["b"] = k["xy"] / k["xx"]
    du = ((d["y"] - d["i"].map(k["b"]) * d["x"]) ** 2).groupby(d["i"]).sum()
    k = k.assign(se=np.sqrt(du / (k["so"] - 1) / k["xx"]), w=e.groupby("i")["ds"].mean(), nhom=e.groupby("i")["nhom"].first())
    k = k[k["se"] < se_toi_da]
    return (k["w"] * k["b"]).groupby(k["nhom"]).sum() / k.groupby("nhom")["w"].sum()


def trong_so_theo_phuong_sai(g: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """Kiểm tra có cần trọng số không, theo cách Solon, Haider & Wooldridge (2015) gợi ý: hồi quy bình phương phần dư của bản KHÔNG
    trọng số theo 1/(số hộ mua trung bình). Ra phương sai = a + b/n. Trả về (trọng số 1/(a + b/n), bảng a, b theo nhóm hàng)."""
    e, R = phan_du(g.assign(trong_so=1.0), mo_hinh=("GB",))
    u = R[:, 0] - e["nhom"].map(uoc_luong(e, R)["beta"]).to_numpy() * R[:, 1]
    n = e["i"].map(g.groupby("i")["n"].mean()).to_numpy()
    ab = {c: np.linalg.lstsq(np.column_stack([np.ones(m.sum()), 1 / n[m]]), u[m] ** 2, rcond=None)[0].clip(min=1e-6)
          for c in cac_nhom(e) if (m := (e["nhom"] == c).to_numpy()).any()}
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
    m = LinearDML(model_y=_hoc("GB"), model_t=_hoc("GB"), fit_cate_intercept=False, cv=GroupKFold(C.T4U_SO_PHAN), random_state=C.SEED)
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
    ten = cac_nhom(z)
    X = np.column_stack([*((z["nhom"] == c) * z[v] for v in ("d", "tb", "tr") for c in ten), pd.get_dummies(z["WEEK_NO"])]).astype(float)
    A = np.linalg.pinv(X.T @ X)
    b = A @ X.T @ z["y"].to_numpy()
    S = np.zeros((z["WEEK_NO"].nunique(), X.shape[1]))
    np.add.at(S, pd.factorize(z["WEEK_NO"])[0], X * (z["y"].to_numpy() - X @ b)[:, None])
    return pd.DataFrame({"ca_nhom_hang": b[:len(ten)], "ca_nhom_hang_se": np.sqrt(np.diag(A @ (S.T @ S) @ A))[:len(ten)]}, index=ten)


def do_nhay_beta(g0: pd.DataFrame, chinh: pd.Series, er: tuple) -> pd.DataFrame:
    """beta theo từng cách làm khác. g0: bảng CHƯA lọc ty_le_tuan. Trừ cột 'chinh', các cột khác dùng 1 mô hình học, 1 lần chia."""
    g, b = loc_tuan(g0), lambda d, **k: uoc_luong(*phan_du(d, **{"mo_hinh": ("GB",), **k}))["beta"]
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
          **{f"tong_{k}_tuan": cong_don(k) for k in C.T4U_SO_TUAN_CONG_DON},
          "do_bang_so_ho_mua": b(g.assign(y=np.log(g["n"]))), "do_bang_so_luong": b(g.assign(y=np.log(g["sl"]))),
          "cat_1pct_chi_tieu_lon": b(g.assign(y=np.log(g["ds_cat"]))),
          "trong_so_deu": b(g.assign(trong_so=1.0)), "trong_so_phuong_sai": b(g.assign(trong_so=w_ps)),
          "trung_binh_theo_doanh_so": trung_binh_theo_doanh_so(*er),
          **{f"tuan_{round(100 * m)}": b(loc_tuan(g0, m)) for m in C.T4U_TY_LE_TUAN_THU},
          "nua_dau": b(g[g["WEEK_NO"] <= giua]), "nua_sau": b(g[g["WEEK_NO"] > giua]),
          # dạng hàm: thêm d bình phương, |t| < 1,96 thì dạng lũy thừa đủ dùng
          "bac_hai_t": uoc_luong(*phan_du(g.assign(d2=g["d"] ** 2), ("d", "d2"), mo_hinh=("GB",)), to_hop=(0, 1))["t"]}
    return pd.DataFrame(ra).reindex(chinh.index).join(do_ca_nhom_hang(g)).join(ab).join(anh_huong(*er))


# ---------------------------------------------------------------------------- chạy
def kiem_tra_giu(U: pd.DataFrame) -> None:
    """Báo lỗi rõ ràng khi không nhóm hàng nào được giữ, để các bước sau không sập."""
    if not U["giu"].any():
        raise ValueError("Không nhóm hàng nào vừa có uplift khác 0 vừa qua giả dược, nên không có ưu đãi để xếp hạng. "
                         "Xem cột t và gia_duoc_t trong uplift_nhom_hang.csv.")


def main() -> None:
    nhanh, t = lb.tham_so_dong_lenh(__doc__), time.time()
    ra = lb.thu_muc_bang(nhanh)
    pd.set_option("display.width", 220)
    g0 = lb.doc_tam("bang_tuan", lb.thu_muc_tam(nhanh), "python -m src.data_driven.bang_tuan")
    g = loc_tuan(g0)
    with song_song():
        U, er = bang_uplift(g, mo_hinh=("GB",), so_lan=1) if nhanh else bang_uplift(g)
        lb.ghi(U, "uplift_nhom_hang", ra)
        U.to_parquet(lb.thu_muc_tam(nhanh) / "uplift_nhom_hang.parquet")   # đủ chữ số, cho bước 3: q là hiệu của hai số gần bằng nhau
        print(f"[{time.time() - t:.0f} s] Uplift theo nhóm hàng\n", U.round(3).to_string(), flush=True)
        print(f"Giữ {int(U['giu'].sum())}/{len(U)} nhóm hàng. Loại: {', '.join(U.index[~U['giu']]) or 'không có'}")
        if not nhanh:
            K, L = do_nhay_beta(g0, U["beta"], er), khac_giua_phan_khuc(g)
            lb.ghi(K, "uplift_do_nhay_beta", ra)
            lb.ghi(L, "uplift_khac_phan_khuc", ra)
            print(f"\n[{time.time() - t:.0f} s] Độ nhạy của beta\n", K.T.map(lambda v: round(v, 2) if isinstance(v, float) else v).to_string())
            print("Hai nửa thời gian, tương quan hạng:", round(spearmanr(K["nua_dau"], K["nua_sau"])[0], 2))
            print("\nUplift có khác nhau giữa các phân khúc không, giá trị p\n", L["p"].round(4).to_string())
    kiem_tra_giu(U)
    print("Đã lưu uplift_nhom_hang.csv" + ("" if nhanh else ", uplift_do_nhay_beta.csv, uplift_khac_phan_khuc.csv"))


if __name__ == "__main__":
    main()
