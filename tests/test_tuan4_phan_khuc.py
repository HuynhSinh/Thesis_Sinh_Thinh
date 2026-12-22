"""Test tuần 4, bước 1: 6 phân khúc RFM. Dữ liệu giả, không đọc dữ liệu thật."""
import itertools

import numpy as np
import pandas as pd

from src import config as C
from src.model_driven import segments_rfm6 as sg


def giao_dich_gia(n_ho=60, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows, gio = [], 0
    for h in range(1, n_ho + 1):
        for d in rng.integers(1, 300, rng.integers(1, 25)):
            gio += 1
            rows.append((h, gio, int(d), float(rng.uniform(5, 80))))
    return pd.DataFrame(rows, columns=["household_key", "BASKET_ID", "DAY", "SALES_VALUE"])


def test_bang_tra_du_27_to_hop_khong_trung():
    ma = [m for ds in C.T4_SEGMENTS.values() for m in ds.split()]
    assert len(ma) == 27 and len(set(ma)) == 27
    assert set(ma) == {"".join(t) for t in itertools.product("123", repeat=3)}
    assert len(C.T4_SEG) == 6


def test_moi_ho_dung_mot_phan_khuc():
    tx = giao_dich_gia()
    h, _ = sg.phan_khuc(tx)
    assert len(h) == tx["household_key"].nunique()
    assert not h["household_key"].duplicated().any()
    assert h["segment"].isin(C.T4_SEG).all()
    t = sg.tom_tat(h)
    assert t["segment"].tolist() == C.T4_SEG and t["so_ho"].sum() == len(h)
    assert abs(t["ty_le_doanh_thu"].sum() - 1) < 1e-9


def test_gia_tri_bang_nhau_thi_cung_diem():
    h = pd.DataFrame({"household_key": range(9), "recency_days": [5, 5, 5, 20, 20, 20, 90, 90, 90],
                      "frequency": [1, 1, 1, 1, 7, 7, 7, 9, 9], "monetary": [10.0, 10, 10, 50, 50, 50, 50, 99, 99]})
    d, _ = sg.diem_rfm6(h, pd.Series([10.0, 20, 30]))
    for tho, diem in [("recency_days", "r"), ("frequency", "f"), ("monetary", "m")]:
        assert (d.groupby(tho)[diem].nunique() == 1).all()
    # đúng chiều: R nhỏ, F lớn, M lớn thì điểm cao
    assert d["r"].is_monotonic_decreasing and d["f"].is_monotonic_increasing and d["m"].is_monotonic_increasing


def test_moc_F_theo_max_a_cong_1():
    """Đa số hộ mua 1 lần: a = b = 1 nên 2 lần được 2 điểm, từ 3 lần được 3 điểm (Hartmann 2023)."""
    h = pd.DataFrame({"household_key": range(10), "recency_days": 1, "frequency": [1] * 8 + [2, 3], "monetary": 1.0})
    d, _ = sg.diem_rfm6(h, pd.Series([10.0]))
    assert d["f"].tolist() == [1] * 8 + [2, 3]


def test_ho_chi_mua_mot_lan_khong_gay_loi():
    tx = giao_dich_gia()
    them = pd.DataFrame({"household_key": [901, 902], "BASKET_ID": [90001, 90002], "DAY": [10, 299], "SALES_VALUE": [3.0, 4.0]})
    h, cat = sg.phan_khuc(pd.concat([tx, them], ignore_index=True))
    assert h.loc[h["household_key"].isin([901, 902]), "segment"].notna().all()
    assert all(np.isfinite(v) for v in cat.values())


def test_moi_ho_deu_mua_mot_lan_van_chay():
    tx = pd.DataFrame({"household_key": [1, 2, 3], "BASKET_ID": [1, 2, 3], "DAY": [1, 5, 9], "SALES_VALUE": [1.0, 2.0, 3.0]})
    h, _ = sg.phan_khuc(tx)
    assert len(h) == 3 and h["segment"].notna().all()
