"""Test tuần 4, bước 2: đọc và kiểm tra bộ ưu đãi. Bộ ưu đãi giả, không đọc file của Thịnh."""
import numpy as np
import pytest

from src import config as C
from src.model_driven import eligibility as el
from tests.tuan4_gia import ghi_uu_dai, uu_dai_5


def test_bo_5_uu_dai_khac_van_chay(tmp_path):
    e = el.doc_uu_dai(ghi_uu_dai(tmp_path, *uu_dai_5()))
    assert len(e) == 6 * 5
    d = e[e["segment"] == "Champions"].set_index("offer_id")
    assert d["loai"].to_dict() == {"X1": "D", "X2": "C", "X3": "C", "X4": "P", "X5": "F"}
    np.testing.assert_allclose(d.loc[["X1", "X2", "X3", "X4", "X5"], "x"], [0.07, 0.25, 0.05, 0.03, 0.09])
    assert d.loc["X3", "min_basket"] == 0 and d.loc["X1", "min_basket"] == 15


def test_tran_ap_cho_moi_loai(tmp_path):
    e = el.doc_uu_dai(ghi_uu_dai(tmp_path, *uu_dai_5()))
    # X5 (F, 9%) vượt trần ở ba phân khúc trần 8, 5, 3%; X4 (P, 3%) đúng bằng trần 3% nên vẫn hợp lệ
    assert el.o_vuot_tran(e) == ["Needs Attention X5", "At Risk X5", "Inactive X5"]
    v = e.set_index(["segment", "offer_id"])["eligible_v2"]
    assert v["Inactive", "X4"] == 1 and v["Inactive", "X5"] == 0
    assert (e["eligible_v2"] <= e["eligible"]).all()


def _sua(tmp_path, ham):
    o, e = uu_dai_5()
    o, e = ham(o, e)
    with pytest.raises(ValueError) as loi:
        el.doc_uu_dai(ghi_uu_dai(tmp_path, o, e))
    return str(loi.value)


def test_thieu_cot(tmp_path):
    t = _sua(tmp_path, lambda o, e: (o, e.drop(columns="cap_pct")))
    assert "offer_eligibility.csv" in t and "cap_pct" in t


def test_offer_type_la_bao_dung_dong(tmp_path):
    def f(o, e):
        o.loc[2, "offer_type"] = "voucher"
        return o, e
    t = _sua(tmp_path, f)
    assert "offer_type" in t and "dòng 4" in t and "voucher" in t


def test_khoa_trung_bao_dung_dong(tmp_path):
    def f(o, e):
        e.loc[1, "offer_id"] = e.loc[0, "offer_id"]
        return o, e
    t = _sua(tmp_path, f)
    assert "trùng cặp" in t and "dòng 2, 3" in t and "thiếu 1 cặp" in t


def test_nhom_hang_la_va_nhieu_loi_cung_luc(tmp_path):
    def f(o, e):
        o.loc[1, "category"] = "Đồ chơi"
        o.loc[0, "discount_pct"] = 0
        e.loc[3, "segment"] = "VIP"
        return o, e
    t = _sua(tmp_path, f)
    assert "Đồ chơi" in t and "discount_pct" in t and "VIP" in t


def test_thieu_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        el.doc_uu_dai(tmp_path / "khong_co")


def test_nhan_can_cu_du_cho_moi_loai():
    for nhan in (C.T4_NHAN_G1, C.T4_NHAN_G2, C.T4_NHAN_G3):
        assert set(nhan) == set(C.T4_LOAI_UU_DAI.values())
