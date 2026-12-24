"""Uplift, bước 3b [Sinh]: PROMETHEE I, II, III chạy MỘT lần trên mọi cặp phân khúc x ưu đãi, rồi PROMETHEE V chia ngân sách.

Chạy từ gốc repo:  python -m src.model_driven.promethee_chung     (sau evaluation_uplift)

Chạy chung một lần để phi của mọi phân khúc cùng một thang, dùng được cho PROMETHEE V (luồng tuần 4 cũ chạy riêng từng phân khúc nên phi
khác thang). Hạng của ưu đãi trong phân khúc lấy theo phi. Công thức PROMETHEE nằm trong promethee.py, file này chỉ gọi.
  Trọng số mặc định: PAPER, Rajković và cộng sự (2020). Hàm ưu tiên Type V, q và p: PAPER, Podvezko & Podviezko (2010), hoặc ý kiến
  chuyên gia khi điền T4U_NGUONG_CHUYEN_GIA trong src/config.py.
  PROMETHEE V: max sum(phi z), sum(chi_phi_dot z) <= B, mỗi phân khúc đúng 1 ưu đãi, z nhị phân. PAPER: Brans & Mareschal (2005),
  công thức 5.25-5.27. B do người dùng nhập; 5 mức trong uplift_phan_bo.csv chỉ để minh họa.
  Hộ được gửi = hộ của phân khúc đã mua nhóm hàng đó trong 112 ngày cuối, nên mỗi hộ nhận tối đa 1 ưu đãi.

Đầu ra:
  data/processed/tuan-4/uplift_xep_hang.csv   mỗi dòng một cặp phân khúc x ưu đãi: ba tiêu chí, chi phí, phi, hạng
  data/processed/tuan-4/uplift_nguong.csv     q, p của ba tiêu chí
  data/processed/tuan-4/uplift_phan_bo.csv    5 mức ngân sách cách đều
  data/processed/ho/phan_bo_uplift.csv        TỪNG HỘ (household_key): muc, household_key, segment, offer_id - chỉ local
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

from src import config as C
from src import luu_bang as lb
from src.model_driven import evaluation_uplift as eu
from src.model_driven import promethee as pm
from src.model_driven import rank_by_segment as rk

LENH = "python -m src.model_driven.promethee_chung"
TIEU_CHI, HUONG, SEG = C.T4U_TIEU_CHI, C.T4U_HUONG, C.T4_SEG
COT_PHAN_BO = ["muc", "ngan_sach", "segment", "offer_id", "nhom", "x", "phi", "hang", "so_ho_nhan", "chi_phi_dot", "mua_them_dot"]


# ---------------------------------------------------------------------------- xếp hạng
def nguong(E: pd.DataFrame) -> dict:
    """{tiêu chí: (q, p)}. q = chênh lệch nhỏ nhất, p = chênh lệch lớn nhất. PAPER: Podvezko & Podviezko (2010).
    Có ý kiến chuyên gia (C.T4U_NGUONG_CHUYEN_GIA) thì dùng số đó.

    Tính MỘT lần trên bảng chính rồi giữ nguyên cho mọi phép thử độ nhạy: q, p là sở thích của người quyết định, không phải của dữ liệu.
    Tính lại ngưỡng theo từng bảng thì chỉ một ô thay đổi cũng làm đảo cả bảng hạng."""
    cg = C.T4U_NGUONG_CHUYEN_GIA
    if cg is not None:
        thieu = [c for c in TIEU_CHI if c not in cg]
        if thieu:
            raise ValueError(f"T4U_NGUONG_CHUYEN_GIA thiếu tiêu chí {', '.join(thieu)}")
        return {c: (float(cg[c][0]), float(cg[c][1])) for c in TIEU_CHI}
    return {c: rk.nguong(E[c]) for c in TIEU_CHI}


def _ham(ng: dict) -> list:
    """Hàm ưu tiên Type V. p = q (tiêu chí không phân biệt được các phương án) thì bỏ qua tiêu chí đó, như luồng tuần 4 cũ."""
    return [dict(loai="linear", q=ng[c][0], p=ng[c][1]) if ng[c][1] - ng[c][0] > pm.SAI_SO else rk._khong_phan_biet for c in TIEU_CHI]


def _sap_xep(d: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    thu_tu = {s: i for i, s in enumerate(SEG)}
    return d.assign(_s=d["segment"].map(thu_tu)).sort_values(["_s", *theo]).drop(columns="_s").reset_index(drop=True)


def xep_hang_chung(E: pd.DataFrame, w=C.T4_W, ng: dict | None = None) -> pd.DataFrame:
    """PROMETHEE I, II, III chạy MỘT lần trên mọi cặp phân khúc x ưu đãi, để phi cùng thang và dùng được cho PROMETHEE V."""
    E = _sap_xep(E, ["offer_id"])
    ng = ng or nguong(E)
    kq = pm.chay_promethee(E[TIEU_CHI].to_numpy(float), HUONG, w, _ham(ng), C.ALPHA, C.KIEU_SIGMA)
    G = E.assign(phi_cong=kq["phi_cong"], phi_tru=kq["phi_tru"], phi=kq["phi"])
    G["hang"] = G.groupby("segment")["phi"].rank(ascending=False, method="min").astype(int)
    dau = {s: d["hang"].idxmin() for s, d in G.groupby("segment")}            # trùng hạng 1 thì lấy mã nhỏ hơn
    G["ngang_hang_1"] = [i == dau[s] or kq["quan_he_III"][dau[s], i] == "I" for i, s in enumerate(G["segment"])]
    G["khong_so_sanh_voi_hang_1"] = [i != dau[s] and kq["quan_he_I"][dau[s], i] == "R" for i, s in enumerate(G["segment"])]
    return _sap_xep(G, ["hang", "offer_id"])


def dong_hang_1(G: pd.DataFrame) -> pd.DataFrame:
    """Dòng của ưu đãi hạng 1, một dòng mỗi phân khúc. Trùng hạng 1 thì lấy mã nhỏ hơn."""
    return G[G["hang"] == 1].drop_duplicates("segment")


def hang_1(G: pd.DataFrame) -> pd.Series:
    """Mã ưu đãi hạng 1 của từng phân khúc, theo thứ tự T4_SEG."""
    return dong_hang_1(G).set_index("segment")["offer_id"].reindex(SEG)


def ten_uu_dai(nhom: str, x: float) -> str:
    """Tên ghép từ nhóm hàng và mức giảm, ví dụ "Giảm 20% thịt, hải sản". Không lấy tên trong file của Thịnh."""
    return f"Giảm {x:.0%} {C.T4U_TEN_NHOM[nhom].lower()}"


# ---------------------------------------------------------------------------- PROMETHEE V
def khoang_ngan_sach(G: pd.DataFrame) -> tuple[float, float]:
    """(ít nhất để mỗi phân khúc có 1 ưu đãi, chi phí khi mọi phân khúc nhận ưu đãi hạng 1)."""
    return float(G.groupby("segment")["chi_phi_dot"].min().sum()), float(dong_hang_1(G)["chi_phi_dot"].sum())


def promethee_v(G: pd.DataFrame, B: float) -> pd.DataFrame | None:
    """max sum(phi z) với sum(chi_phi_dot z) <= B, mỗi phân khúc đúng 1 ưu đãi, z nhị phân. B không đủ thì trả về None.

    PAPER: Brans & Mareschal (2005), công thức 5.25-5.27. phi âm vẫn được chọn khi cần, vì mỗi phân khúc phải có đúng 1 ưu đãi."""
    co = [s for s in SEG if (G["segment"] == s).any()]
    A = np.array([(G["segment"] == s).to_numpy(float) for s in co])
    r = milp(-G["phi"].to_numpy(), integrality=np.ones(len(G)), bounds=Bounds(0, 1),
             constraints=[LinearConstraint(A, 1, 1), LinearConstraint(G["chi_phi_dot"].to_numpy()[None, :], -np.inf, B)])
    return None if r.x is None else G[r.x > 0.5].set_index("segment").loc[co].reset_index()


def cac_muc_ngan_sach(G: pd.DataFrame, so_muc: int = C.T4U_SO_MUC_B) -> np.ndarray:
    """Các mức cách đều từ mức thấp nhất đến mức mọi phân khúc nhận hạng 1, làm tròn lên. Chỉ để minh họa."""
    return np.ceil(np.linspace(*khoang_ngan_sach(G), so_muc))


def danh_sach_ho(v: pd.DataFrame, ho: dict) -> pd.DataFrame:
    """Từng hộ được gửi ưu đãi nào, từ kết quả của promethee_v. ho: {(phân khúc, nhóm hàng): tập hộ}."""
    return pd.DataFrame([(k, r.segment, r.offer_id) for r in v.itertuples() for k in sorted(ho[r.segment, r.nhom])],
                        columns=["household_key", "segment", "offer_id"])


def phan_bo_cac_muc(G: pd.DataFrame, ho: dict, cac_B) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(bảng phân bổ theo mức ngân sách và phân khúc, danh sách hộ theo mức ngân sách)."""
    pb, ds = [], []
    for muc, B in enumerate(cac_B, 1):
        v = promethee_v(G, B)
        if v is None:
            raise ValueError(f"Ngân sách {B:,.0f} USD không đủ, cần ít nhất {khoang_ngan_sach(G)[0]:,.0f} USD")
        pb.append(v.assign(muc=muc, ngan_sach=B)[COT_PHAN_BO])
        ds.append(danh_sach_ho(v, ho).assign(muc=muc)[["muc", "household_key", "segment", "offer_id"]])
    pb, ds = pd.concat(pb, ignore_index=True), pd.concat(ds, ignore_index=True)
    if ds.duplicated(["muc", "household_key"]).any():
        raise ValueError("Có hộ nhận 2 ưu đãi trong cùng một mức ngân sách")
    return pb, ds


# ---------------------------------------------------------------------------- chạy
def doc_nguong(nhanh: bool = False) -> dict:
    """{tiêu chí: (q, p)} đã lưu của bảng chính."""
    d = lb.doc("uplift_nguong", lb.thu_muc_bang(nhanh), LENH, "tieu_chi")
    return {c: (float(d.loc[c, "q"]), float(d.loc[c, "p"])) for c in TIEU_CHI}


def main() -> None:
    nhanh = lb.tham_so_dong_lenh(__doc__)
    ra, tam = lb.thu_muc_bang(nhanh), lb.thu_muc_tam(nhanh)
    pd.set_option("display.width", 220)
    E = lb.doc_tam("uplift_danh_gia", tam, eu.LENH)
    ho = {k: set(d) for k, d in lb.doc_tam("uplift_ho_mua", tam, eu.LENH).groupby(["segment", "nhom"])["household_key"]}
    ng = nguong(E)
    G = xep_hang_chung(E, ng=ng)
    lb.ghi(G, "uplift_xep_hang", ra)
    lb.ghi(pd.DataFrame(ng, index=["q", "p"]).T.rename_axis("tieu_chi"), "uplift_nguong", ra)
    print(f"{len(G)} cặp phân khúc x ưu đãi, tổng phi = {G['phi'].sum():.1e}. q, p:", {c: (round(q, 6), round(p, 4)) for c, (q, p) in ng.items()})
    print("\nHạng trong từng phân khúc\n", G.pivot(index="offer_id", columns="segment", values="hang")[SEG].to_string())
    print("\nphi\n", G.pivot(index="offer_id", columns="segment", values="phi")[SEG].round(3).to_string())
    print("\nNgang hạng 1 (PROMETHEE III):", {s: G.loc[(G["segment"] == s) & G["ngang_hang_1"], "offer_id"].tolist() for s in SEG})

    thap, cao = khoang_ngan_sach(G)
    print(f"\nPROMETHEE V: ít nhất {thap:,.0f} USD, mọi phân khúc nhận hạng 1 {cao:,.0f} USD")
    pb, ds = phan_bo_cac_muc(G, ho, cac_muc_ngan_sach(G))
    for (muc, B), v in pb.groupby(["muc", "ngan_sach"]):
        print(f"  B = {B:,.0f}:", dict(zip(v["segment"], v["offer_id"])), f"hộ {v['so_ho_nhan'].sum():,}, chi phí {v['chi_phi_dot'].sum():,.0f}, "
              f"mua thêm {v['mua_them_dot'].sum():,.0f}, tổng phi {v['phi'].sum():.3f}")
    lb.ghi(pb, "uplift_phan_bo", ra)
    lb.ghi(ds, "phan_bo_uplift", lb.thu_muc_ho(nhanh))
    print("Đã lưu uplift_xep_hang.csv, uplift_nguong.csv, uplift_phan_bo.csv, phan_bo_uplift.csv (local)")


if __name__ == "__main__":
    main()
