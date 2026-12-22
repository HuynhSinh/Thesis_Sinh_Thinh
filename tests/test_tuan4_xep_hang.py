"""Test tuần 4, bước 4: PROMETHEE trong từng phân khúc (kế hoạch, mục 8, điểm 1 đến 5 và 7). Dữ liệu giả."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.model_driven import promethee as pm
from src.model_driven import rank_by_segment as rk
from tests.tuan4_gia import bang_danh_gia


def mot_phan_khuc(g1, g2, g3, ma=None) -> pd.DataFrame:
    ma = ma or [f"A{i}" for i in range(len(g1))]
    return pd.DataFrame({"segment": "Champions", "offer_id": ma, "g1_effect": g1, "g2_cost": g2, "g3_fit": g3})


# ---- điểm 1
@pytest.mark.parametrize("seed", range(5))
def test_tong_phi_bang_0_va_trong_khoang(seed):
    R, _ = rk.xep_hang_tat_ca(bang_danh_gia(12, seed))
    assert (R.groupby("segment")["phi"].sum().abs() < 1e-9).all()
    assert R["phi"].between(-1, 1).all()
    np.testing.assert_allclose(R["phi"], R["phi_cong"] - R["phi_tru"])
    assert (R["can_duoi"] <= R["phi"]).all() and (R["phi"] <= R["can_tren"]).all()


# ---- điểm 2
def test_vi_du_tinh_tay_tuan_2_van_dung():
    v = pm.VI_DU
    kq = pm.chay_promethee(v["X"], v["huong"], v["w"], v["ham"])
    np.testing.assert_allclose(kq["phi"], [0.0333, 0.125, -0.1417, -0.0167], atol=5e-5)
    assert kq["hang_II"].tolist() == [2, 1, 4, 3]


def test_tinh_tay_3_uu_dai():
    """g1 = 0, 1, 3 -> q = 1, p = 3, P = (d - 1) / 2. Dồn hết trọng số vào g1."""
    d, ng = rk.xep_hang(mot_phan_khuc([0, 1, 3], [0.1, 0.2, 0.4], [0.5, 0.6, 0.9]), (1, 0, 0))
    assert ng.loc[0, ["q", "p"]].tolist() == [1, 3]
    phi = d.set_index("offer_id")["phi"]
    # P(A2, A0) = 1, P(A2, A1) = 0,5, P(A1, A0) = 0 -> phi = 0,75; -0,25; -0,5
    np.testing.assert_allclose(phi[["A2", "A1", "A0"]], [0.75, -0.25, -0.5])


# ---- điểm 3
@pytest.mark.parametrize("cot", C.T4_TIEU_CHI)
@pytest.mark.parametrize("he_so", [0.01, 7.0, 1000.0])
def test_nhan_hang_so_duong_khong_doi_hang(cot, he_so):
    E = bang_danh_gia(12, 3)
    a, _ = rk.xep_hang_tat_ca(E)
    b, _ = rk.xep_hang_tat_ca(E.assign(**{cot: E[cot] * he_so}))
    assert a[["segment", "offer_id", "hang"]].equals(b[["segment", "offer_id", "hang"]])
    np.testing.assert_allclose(a["phi"], b["phi"], atol=1e-9)


# ---- điểm 4
@pytest.mark.parametrize("seed", range(10))
def test_uu_dai_kem_hon_khong_xep_tren_uu_dai_troi_hon(seed):
    rng = np.random.default_rng(seed)
    d = mot_phan_khuc(rng.uniform(0, 1, 9), rng.uniform(0, 1, 9), rng.uniform(0, 1, 9))
    kem = d.iloc[:3].assign(offer_id=["B0", "B1", "B2"])   # kém hơn hoặc bằng ở mọi tiêu chí so với A0, A1, A2
    kem["g1_effect"] -= [0.1, 0.0, 0.2]
    kem["g2_cost"] += [0.1, 0.3, 0.0]
    kem["g3_fit"] -= [0.0, 0.0, 0.1]
    phi = rk.xep_hang(pd.concat([d, kem], ignore_index=True))[0].set_index("offer_id")["phi"]
    for i in range(3):
        assert phi[f"B{i}"] <= phi[f"A{i}"] + 1e-9


# ---- điểm 5
@pytest.mark.parametrize("j", range(3))
def test_don_het_trong_so_vao_mot_tieu_chi(j):
    w = np.eye(3)[j]
    R, _ = rk.xep_hang_tat_ca(bang_danh_gia(12, 5), w)
    dau = 1 if C.T4_HUONG[j] == "max" else -1
    for _, d in R.groupby("segment"):
        v = d.sort_values("phi", ascending=False)[C.T4_TIEU_CHI[j]].to_numpy() * dau
        assert (np.diff(v) <= 1e-12).all()


# ---- điểm 7
def test_doi_bo_uu_dai_van_chay():
    E = bang_danh_gia(5).assign(offer_id=lambda d: "Z" + d["offer_id"])
    R, ng = rk.xep_hang_tat_ca(E)
    assert R["offer_id"].str.startswith("Z").all() and set(ng["segment"]) == set(R["segment"])


# ---- các trường hợp biên
def test_tieu_chi_khong_phan_biet_thi_bo_qua_va_canh_bao():
    d, ng = rk.xep_hang(mot_phan_khuc([1, 2, 4], [0.1, 0.1, 0.1], [0.5, 0.6, 0.9]))
    assert ng["bo_qua"].tolist() == [False, True, False]
    assert len(rk.canh_bao(ng)) == 1 and "Chi phí" in rk.canh_bao(ng)[0]
    assert d["offer_id"].iat[0] == "A2" and abs(d["phi"].sum()) < 1e-12


def test_don_het_trong_so_vao_tieu_chi_khong_phan_biet():
    d, _ = rk.xep_hang(mot_phan_khuc([1, 2, 4], [0.1, 0.1, 0.1], [0.5, 0.6, 0.9]), (0, 1, 0))
    assert (d["hang"] == 1).all() and (d["phi"] == 0).all()


def test_cung_hang_1_thi_lay_ma_nho_hon_va_ghi_lai():
    d = mot_phan_khuc([3, 3, 1], [0.1, 0.1, 0.1], [0.5, 0.5, 0.2], ["C10", "C02", "C01"])
    R, _ = rk.xep_hang(d)
    top = rk.uu_dai_hang_1(R)
    assert top["offer_id"].tolist() == ["C02"] and top["so_hang_1"].tolist() == [2]
    assert R.loc[R["offer_id"] == "C10", "ngang_hang_1"].item()


def test_mot_uu_dai_va_khong_con_uu_dai():
    E = bang_danh_gia(8)
    E.loc[(E["segment"] == "Inactive"), "eligible_v2"] = 0
    E.loc[(E["segment"] == "Inactive") & (E["offer_id"] == "C01"), "eligible_v2"] = 1
    E.loc[(E["segment"] == "Loyal"), "eligible_v2"] = 0
    R, _ = rk.xep_hang_tat_ca(E)
    assert R.loc[R["segment"] == "Inactive", ["offer_id", "hang", "phi"]].to_numpy().tolist() == [["C01", 1, 0.0]]
    assert "Loyal" not in set(R["segment"])
    with pytest.raises(ValueError):
        rk.xep_hang_tat_ca(E.assign(eligible_v2=0))


def test_loc_phuong_an():
    E = bang_danh_gia(8)
    E.loc[0, "so_ho_dung_duoc"] = 0
    R, _ = rk.xep_hang_tat_ca(E)
    assert not ((R["segment"] == E.loc[0, "segment"]) & (R["offer_id"] == E.loc[0, "offer_id"])).any()
    assert "F" not in set(R["loai"])                                     # F tắt mặc định
    R, _ = rk.xep_hang_tat_ca(E, cot="eligible", loai=("F",))
    assert set(R["loai"]) == {"F"}


def test_cap_khong_so_sanh_khop_dinh_nghia():
    R, _ = rk.xep_hang_tat_ca(bang_danh_gia(12, 1))
    d = R[R["segment"] == "Champions"]
    t = d.head(5).reset_index(drop=True)
    ky_vong = [(t.offer_id[a], t.offer_id[b]) for a in range(5) for b in range(a + 1, 5)
               if (t.phi_cong[a] - t.phi_cong[b]) * (t.phi_tru[a] - t.phi_tru[b]) > 1e-15]
    assert rk.cap_khong_so_sanh(d) == ky_vong
