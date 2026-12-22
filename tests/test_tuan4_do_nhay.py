"""Test tuần 4, bước 6: độ nhạy của ưu đãi hạng 1. Dữ liệu giả."""
import numpy as np
import pandas as pd

from src import config as C
from src.model_driven import rank_by_segment as rk
from src.model_driven import sensitivity_segment as ss
from tests.tuan4_gia import bang_danh_gia


def test_luoi_66_bo():
    luoi = ss.luoi_trong_so()
    assert len(luoi) == 66 and len(set(luoi)) == 66
    assert all(abs(sum(w) - 1) < 1e-12 and min(w) >= 0 for w in luoi)


def test_theo_trong_so():
    E = bang_danh_gia(12, 2)
    W = ss.theo_trong_so(E)
    assert W.groupby("segment").size().min() >= 66     # cùng hạng 1 thì có thêm dòng
    # dồn hết trọng số vào chi phí: ưu đãi rẻ nhất đứng đầu
    d = W[(W["w_g2_cost"] == 1) & (W["segment"] == "Champions")]
    P = rk.loc_phuong_an(E)
    P = P[P["segment"] == "Champions"]
    assert d["offer_id"].tolist() == [P.loc[P["g2_cost"].idxmin(), "offer_id"]]
    assert ss.dem_hang_1(W)["so_bo"].sum() == len(W)


def test_theo_cau_hinh():
    E = bang_danh_gia(12, 2)
    K = ss.theo_cau_hinh(E, {"thử": E})
    assert not K.loc[K["cau_hinh"].isin(["mặc định", "thử"]), "doi_so_voi_mac_dinh"].any()
    assert K["cau_hinh"].nunique() == len(ss.CAU_HINH) + 1
    assert not K.loc[K["cau_hinh"] == "tắt P", "offer_id"].str.startswith("P").any()


def _tinh_E(b: pd.DataFrame) -> pd.DataFrame:
    """Hiệu quả tỷ lệ với beta của phân khúc."""
    E = bang_danh_gia(12, 2)
    return E.assign(g1_effect=E["g1_effect"] * E["segment"].map(b.set_index("segment")["beta"]))


def test_theo_beta_lap_lai_duoc_va_dem_du():
    beta = pd.DataFrame({"segment": C.T4_SEG, "beta": 2.0, "se_cum": 0.2})
    a, b = ss.theo_beta(_tinh_E, beta, 30), ss.theo_beta(_tinh_E, beta, 30)
    pd.testing.assert_frame_equal(a, b)
    dem = a[a["chi_so"] == "so_lan_hang_1"]
    assert (dem.groupby("segment")["gia_tri"].sum() == 30).all()
    assert a.loc[a["chi_so"] == "so_lan_duoc_cap_tien_dau", "gia_tri"].sum() == 30
    sai_so = a.loc[a["chi_so"] == "sai_so_tuong_doi_g1", "gia_tri"]
    assert len(sai_so) == 6 and np.allclose(sai_so, 0.1, atol=0.05)   # se / beta = 0,1


def test_beta_khong_co_sai_so_thi_hang_1_khong_doi():
    beta = pd.DataFrame({"segment": C.T4_SEG, "beta": 2.0, "se_cum": 0.0})
    a = ss.theo_beta(_tinh_E, beta, 5)
    assert (a.loc[a["chi_so"] == "so_lan_hang_1", "gia_tri"] == 5).all()
