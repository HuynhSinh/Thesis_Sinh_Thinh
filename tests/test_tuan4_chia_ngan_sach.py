"""Test tuần 4, bước 5: quy hoạch tuyến tính chia ngân sách. Dữ liệu giả."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.model_driven import allocate_lp as al
from src.model_driven import rank_by_segment as rk
from tests.tuan4_gia import bang_danh_gia


def top_gia(seed=0) -> pd.DataFrame:
    return rk.uu_dai_hang_1(rk.xep_hang_tat_ca(bang_danh_gia(12, seed))[0])


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("ty_le", [0, 0.1, 0.25, 0.5, 0.75, 1, 1.5])
def test_chi_phi_khong_vuot_B(seed, ty_le):
    t, B = al.phan_bo(top_gia(seed), ty_le)
    assert t["chi_phi"].sum() <= B + 1e-6
    assert t["so_ho_gui"].between(0, t["so_ho_dung_duoc"]).all()
    if ty_le >= 1:
        assert (t["so_ho_gui"] == t["so_ho_dung_duoc"]).all()


@pytest.mark.parametrize("seed", range(5))
def test_tang_B_thi_muc_tieu_khong_giam(seed):
    top = top_gia(seed)
    muc = [al.phan_bo(top, f)[0]["muc_tieu_lp"].sum() for f in np.linspace(0, 1.2, 13)]
    assert (np.diff(muc) >= -1e-9).all()


@pytest.mark.parametrize("seed", range(5))
def test_nghiem_giong_cap_tien_theo_ty_so(seed):
    """K = 1 và một ràng buộc: nghiệm LP = cấp tiền lần lượt theo e/c từ cao xuống (kế hoạch, mục 5.4)."""
    t, B = al.phan_bo(top_gia(seed), 0.4)
    con, muc = B, 0.0
    for r in t.sort_values("ty_so_e_c", ascending=False).itertuples():
        y = min(r.so_ho_dung_duoc, con / r.c)
        con, muc = con - y * r.c, muc + y * r.e
    assert t["muc_tieu_lp"].sum() == pytest.approx(muc)


def test_khong_ho_nao_xuat_hien_2_lan():
    top = top_gia()
    A = al.phan_bo_cac_muc(top)
    ho = {(r.segment, r.offer_id): set(range(1000 * i, 1000 * i + r.so_ho_dung_duoc)) for i, r in enumerate(top.itertuples())}
    u = pd.Series({k: np.sin(k) for ds in ho.values() for k in ds})
    for f, t in A.groupby("ngan_sach"):
        chon = al.chon_ho(t, ho, u)
        assert len(chon) == t["so_ho_gui"].sum() and not chon["household_key"].duplicated().any()
        for r in t.itertuples():   # đúng là các hộ uplift cao nhất của phân khúc
            d = chon[chon["segment"] == r.segment]
            con_lai = ho[r.segment, r.offer_id] - set(d["household_key"])
            if len(d) and con_lai:
                assert d["uplift_x"].min() >= max(u[k] for k in con_lai)


def test_ho_khong_co_uplift_xep_cuoi():
    t = pd.DataFrame({"segment": ["Loyal"], "offer_id": ["C01"], "so_ho_gui": [2]})
    chon = al.chon_ho(t, {("Loyal", "C01"): {1, 2, 3}}, pd.Series({2: -5.0, 3: -9.0}))
    assert chon["household_key"].tolist() == [2, 3]


def test_ba_muc_ngan_sach_va_cot():
    A = al.phan_bo_cac_muc(top_gia())
    assert list(A.columns) == al.COT_RA and "household_key" not in A
    assert sorted(A["ngan_sach"].unique()) == sorted(C.T4_NGAN_SACH)
    assert (A["nhan"] == "TAM").all()


def test_hai_uu_dai_mot_phan_khuc_thi_bao_loi():
    top = top_gia()
    with pytest.raises(ValueError, match="K = 1"):
        al.phan_bo(pd.concat([top, top]), 0.5)
