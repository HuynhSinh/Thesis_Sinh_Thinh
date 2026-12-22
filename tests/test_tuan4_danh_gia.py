"""Test tuần 4, bước 3: độ dốc beta và ba tiêu chí. Dữ liệu giả, không đọc dữ liệu thật."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.model_driven import eligibility as el
from src.model_driven import evaluation as ev
from tests.tuan4_gia import ghi_uu_dai, uu_dai_5


def giao_dich_theo_beta(beta: float, segment="Champions", nhom="Produce", seed=1, so_sp=25, so_tuan=60) -> pd.DataFrame:
    """Mỗi sản phẩm bán hằng tuần, mức giảm x thay đổi, số hộ mua ~ Poisson(exp(alpha_i + beta x))."""
    rng, rows = np.random.default_rng(seed), []
    for i in range(so_sp):
        nen = rng.uniform(15, 40)
        for t in range(so_tuan):
            x = float(rng.choice([0, 0, 0.1, 0.2, 0.3]))
            n = max(int(rng.poisson(nen * np.exp(beta * x))), 1)
            rows.append(pd.DataFrame({"household_key": np.arange(n), "PRODUCT_ID": i, "WEEK_NO": t, "QUANTITY": 1,
                                      "SALES_VALUE": 2 * (1 - x), "RETAIL_DISC": 2 * x, "COUPON_MATCH_DISC": 0.0}))
    return pd.concat(rows, ignore_index=True).assign(segment=segment, nhom=nhom)


def the_gioi_nho():
    """Vài hộ, vài giỏ: đủ để chạy bang_co_so. Không ai mua Beverages."""
    tx = pd.DataFrame([  # hộ, giỏ, ngày, tiền, nhóm
        (1, 1, 200, 30.0, "Produce"), (1, 1, 200, 10.0, "Frozen"), (1, 2, 20, 50.0, "Produce"),
        (2, 3, 195, 12.0, "Produce"), (3, 4, 190, 40.0, "Frozen"), (3, 4, 190, 10.0, "Khac"),
    ], columns=["household_key", "BASKET_ID", "DAY", "SALES_VALUE", "nhom"])
    h = pd.DataFrame({"household_key": [1, 2, 3], "segment": ["Champions", "Champions", "Loyal"]})
    return tx.merge(h, on="household_key"), h


@pytest.fixture
def e5(tmp_path):
    return el.doc_uu_dai(ghi_uu_dai(tmp_path, *uu_dai_5()))


def beta_bang(gia_tri: float) -> pd.DataFrame:
    return pd.DataFrame([dict(segment=s, nhom=c, beta=gia_tri) for s in C.T4_SEG for c in C.T4_NHOM_9])


@pytest.mark.parametrize("beta", [0.0, 1.5, 3.0])
def test_uoc_luong_lai_dung_beta_biet_truoc(beta):
    kq = ev.do_doc_beta(giao_dich_theo_beta(beta)).set_index(["segment", "nhom"])
    assert len(kq) == 6 * 9
    d = kq.loc[("Champions", "Produce")]
    assert abs(d["beta"] - beta) < 0.15
    assert abs(d["beta"] - beta) < 4 * d["se_cum"]
    assert d["so_san_pham"] == 25


def test_khong_du_du_lieu_thi_bao_ro():
    kq = ev.do_doc_beta(giao_dich_theo_beta(1.0, so_sp=5))
    assert kq["beta"].isna().sum() == 53   # chỉ một ô có dữ liệu
    with pytest.raises(ValueError, match="Loyal / Produce"):
        ev.kiem_tra_beta(kq)


def test_beta_bang_0_thi_g1_bang_0(e5):
    tx, h = the_gioi_nho()
    E0, tt, _ = ev.bang_co_so(tx, h, e5)
    assert (ev.them_g1(E0, tt, beta_bang(0.0))["g1_effect"] == 0).all()


def test_ba_tieu_chi_tinh_tay(e5):
    tx, h = the_gioi_nho()
    E0, tt, ho = ev.bang_co_so(tx, h, e5)
    E = ev.them_g1(E0, tt, beta_bang(2.0)).set_index(["segment", "offer_id"])
    # X1: giảm 7% cả đơn từ 15 USD. Champions có 2 hộ, chỉ hộ 1 có giỏ đạt trong 112 ngày cuối
    assert E.loc[("Champions", "X1"), "g3_fit"] == 0.5 and E.loc[("Champions", "X1"), "gio_tb"] == 40
    assert E.loc[("Champions", "X1"), "g1_effect"] == pytest.approx(np.expm1(2 * 0.07))   # Champions chỉ mua 9 nhóm
    # Loyal: 80% giỏ thuộc 9 nhóm, 20% "Khac" coi như không hiệu quả
    assert E.loc[("Loyal", "X1"), "g1_effect"] == pytest.approx(0.8 * np.expm1(2 * 0.07))
    # X2: giảm 25% Produce, chi phí 3% giỏ -> sh = 0,12
    assert E.loc[("Champions", "X2"), "g1_effect"] == pytest.approx(0.03 / 0.25 * np.expm1(2 * 0.25))
    assert ho["Champions", "X2"] == {1} and ho["Loyal", "X2"] == set()
    assert (E["g2_cost"].groupby("offer_id").nunique() == 1).all()


def test_uu_dai_khong_ho_nao_dung_duoc_khong_loi(e5):
    tx, h = the_gioi_nho()
    E0, tt, _ = ev.bang_co_so(tx, h, e5)
    E = ev.them_g1(E0, tt, beta_bang(1.0))
    x3 = E[E["offer_id"] == "X3"]             # đồ uống: không ai mua
    assert (x3["so_ho_dung_duoc"] == 0).all() and (x3["g3_fit"] == 0).all() and (x3["gio_tb"] == 0).all()
    assert len(E) == 30 and not E[["g1_effect", "g2_cost", "g3_fit", "gio_tb"]].isna().any().any()


def test_du_cot_va_nhan(e5):
    tx, h = the_gioi_nho()
    E0, tt, _ = ev.bang_co_so(tx, h, e5)
    E = ev.them_g1(E0, tt, beta_bang(1.0))[ev.COT_RA]
    assert E.loc[E["loai"] == "P", ["nhan_g1", "nhan_g2", "nhan_g3"]].drop_duplicates().to_numpy().tolist() == [["TAM", "TAM", "DATA"]]
    assert set(E.loc[E["loai"] == "D", "nhan_g1"]) == {"DATA+TAM"} and set(E.loc[E["loai"] == "C", "nhan_g1"]) == {"DATA"}
    assert E["uplift_category"].isna().all()


def test_thay_so_cua_thinh(tmp_path, e5):
    p = tmp_path / "danh_gia_thay_the.csv"
    assert ev.doc_thay_the(p, e5) is None
    pd.DataFrame([("Champions", "X1", 0.123, None, None, "Thịnh v1"), ("Inactive", "X4", None, 0.5, 0.05, "Thịnh v2")],
                 columns=ev.COT_THAY_THE).to_csv(p, index=False, encoding="utf-8-sig")
    t = ev.doc_thay_the(p, e5)
    e = ev.thay_chi_phi(e5, t)
    tx, h = the_gioi_nho()
    E0, tt, _ = ev.bang_co_so(tx, h, e)
    goc = ev.them_g1(E0, tt, beta_bang(1.0))
    E = ev.thay_hieu_qua(goc, t).set_index(["segment", "offer_id"])
    assert E.loc[("Champions", "X1"), "g1_effect"] == 0.123 and E.loc[("Champions", "X1"), "source"] == "Thịnh v1"
    d = E.loc[("Inactive", "X4")]
    assert d["g2_cost"] == 0.05 and d["uplift_category"] == 0.5 and d["source"] == "Thịnh v2"
    assert d["eligible_v2"] == 0              # chi phí mới 5% vượt trần 3%
    khac = E.drop(index=[("Champions", "X1"), ("Inactive", "X4")])
    assert (khac["source"] == ev.NGUON_MAC_DINH).all()


def test_thay_so_sai_khoa_thi_bao_dong(tmp_path, e5):
    p = tmp_path / "t.csv"
    pd.DataFrame([("Champions", "KHONG_CO", 0.1, None, None, "x")], columns=ev.COT_THAY_THE).to_csv(p, index=False)
    with pytest.raises(ValueError, match="dòng 2"):
        ev.doc_thay_the(p, e5)


@pytest.mark.parametrize("department, commodity, nhom", [
    ("PRODUCE", "TROPICAL FRUIT", "Produce"), ("MEAT-PCKGD", "BACON", "Meat & Seafood"), ("GROCERY", "FRZN PIZZA", "Frozen"),
    ("GROCERY", "SOFT DRINKS", "Beverages"), ("GROCERY", "PNT BUTTER/JELLY/JAMS", "Other grocery"),
    ("GROCERY", "FLUID MILK PRODUCTS", "Dairy & Eggs"), ("GROCERY", "BAG SNACKS", "Snacks & Sweets"),
    ("KIOSK-GAS", "COUPON/MISC ITEMS", "Khac"),
])
def test_nhom_hang(department, commodity, nhom):
    assert ev.nhom_hang(department, commodity) == nhom
