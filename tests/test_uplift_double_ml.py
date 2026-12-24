"""Test uplift bằng Double ML (bang_tuan, uplift_giam_gia) trên dữ liệu giả biết trước đáp án."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.data_driven import bang_tuan as bt
from src.data_driven import uplift_giam_gia as ug
from tests.uplift_gia import du_lieu_gia

DAP_AN = {"Produce": -1.2, "Beverages": -0.6}
GB = dict(mo_hinh=("GB",))


@pytest.fixture(scope="module", autouse=True)
def song_song():
    """Chạy song song như main() của uplift_giam_gia để test nhanh hơn."""
    with ug.song_song():
        yield


# ---------------------------------------------------------------------------- bảng tuần
@pytest.fixture
def causal(tmp_path):
    """causal_data giả: xếp theo sản phẩm, có dòng lặp nằm cạnh nhau, có sản phẩm và cửa hàng không được xét."""
    rng, dong = np.random.default_rng(0), []
    for p in (1, 2, 3, 4):
        for ch in (10, 20, 30):
            for t in (9, 10, 11):
                r = (p, ch, t, rng.choice(["0", "5", "A"]), rng.choice(["0", "D"]))
                dong += [r] * int(rng.choice([1, 1, 2, 3]))     # lặp tối đa 3 lần
    d = pd.DataFrame(dong, columns=["PRODUCT_ID", "STORE_ID", "WEEK_NO", "display", "mailer"])
    d.to_csv(tmp_path / "causal_data.csv", index=False)
    return tmp_path / "causal_data.csv", d


@pytest.mark.parametrize("khoi", [1, 2, 3, 5, 7, 1000])
def test_doc_tung_khoi_giong_doc_ca_file_roi_bo_dong_trung(causal, khoi):
    p, d = causal
    ty_trong, san_pham = pd.Series({10: 0.5, 20: 0.3}), {1, 2, 4}   # cửa hàng 30 không có giỏ nào: trọng số 0
    khoa = ["PRODUCT_ID", "STORE_ID", "WEEK_NO"]
    assert d.duplicated(khoa).any()
    m = d.drop_duplicates(khoa).query("PRODUCT_ID in @san_pham").copy()
    w = m["STORE_ID"].map(ty_trong).fillna(0.0)
    m["tb"], m["tr"] = w * (m["display"] != "0"), w * (m["mailer"] != "0")
    dung = m.groupby(["PRODUCT_ID", "WEEK_NO"])[["tb", "tr"]].sum()
    pd.testing.assert_frame_equal(bt.doc_trung_bay(ty_trong, san_pham, khoi, p), dung, check_dtype=False, check_index_type=False)


def test_cua_hang_va_tuan(causal):
    assert bt.cua_hang_va_tuan(causal[0]) == ({10, 20, 30}, 9, 11)


def test_thieu_causal_thi_bao_ro(tmp_path):
    with pytest.raises(FileNotFoundError, match="causal_data.csv"):
        bt.cua_hang_va_tuan(tmp_path / "causal_data.csv")


def test_tuan_khong_lien_nhau_thi_la_nan():
    g = pd.DataFrame(dict(i="Produce|A", nhom="Produce", WEEK_NO=[9, 10, 12, 13], n=[4, 6, 5, 5], ds=10.0, x=[0.0, 0.1, 0.2, 0.0], tb=0.0,
                          tr=0.0)).sample(frac=1, random_state=0)
    h = bt.them_cot(g)
    assert h["WEEK_NO"].tolist() == [9, 10, 12, 13] and (h["trong_so"] == 5).all()
    d = np.log(1 - np.array([0.0, 0.1, 0.2, 0.0]))
    np.testing.assert_allclose(h["d_sau"], [d[1], np.nan, d[3], np.nan])
    np.testing.assert_allclose(h["d_truoc_1"], [np.nan, d[0], np.nan, d[2]])
    np.testing.assert_allclose(h["d_truoc_2"], [np.nan, np.nan, d[1], np.nan])
    np.testing.assert_allclose(h["d_truoc_3"], [np.nan, np.nan, d[0], d[1]])


def test_bang_tuan_tren_du_lieu_nho(causal):
    """Một nhóm hàng nhỏ, 2 sản phẩm: đúng doanh số theo giá gốc, mức giảm có trọng số cố định, tỷ lệ phân khúc."""
    sp = pd.DataFrame({"PRODUCT_ID": [1, 2], "SUB_COMMODITY_DESC": ["TAO ", "TAO"]})
    dong = [(1, 100, 1, 10, 9, 1, 8.0, 2.0, "Champions"), (2, 101, 2, 10, 9, 2, 30.0, 0.0, "Loyal"),
            (1, 102, 1, 20, 10, 1, 10.0, 0.0, "Champions"), (1, 103, 2, 99, 10, 1, 10.0, 0.0, "Champions")]   # cửa hàng 99 bị bỏ
    tx = pd.DataFrame(dong, columns=["household_key", "BASKET_ID", "PRODUCT_ID", "STORE_ID", "WEEK_NO", "QUANTITY", "SALES_VALUE",
                                     "RETAIL_DISC", "segment"]).assign(COUPON_MATCH_DISC=0.0, nhom="Produce")
    g = bt.bang_tuan(tx, sp, 3, causal[0]).set_index("WEEK_NO")
    assert g["i"].unique().tolist() == ["Produce|TAO"] and g["ds"].tolist() == [40.0, 10.0] and g["n"].tolist() == [2, 1]
    # tuần 9: sản phẩm 1 giảm 2/10, sản phẩm 2 không giảm; trọng số cả kỳ là 20 và 30
    np.testing.assert_allclose(g["x"], [0.2 * 20 / 50, 0.0])
    np.testing.assert_allclose(g.loc[9, C.T4U_COT_PK].astype(float), [0.25, 0.75, 0, 0, 0, 0])
    np.testing.assert_allclose(g["ty_le_tuan"], 2 / 3)


# ---------------------------------------------------------------------------- Double ML
@pytest.fixture(scope="module", params=[0, 1, 2])
def ket_qua(request):
    g = du_lieu_gia(DAP_AN, seed=request.param)
    return g, ug.bang_uplift(g, **GB, so_lan=1)[0]


def test_ra_dung_dap_an_con_hoi_quy_thang_thi_lech(ket_qua):
    g, U = ket_qua
    thang, dung = ug.hoi_quy_thang(g, False), pd.Series(DAP_AN)
    assert ((U["beta"] - dung).abs() < 0.10).all()
    assert ((thang - dung).abs() > 0.5).all()


def test_gia_duoc_gan_0_va_nhom_hang_duoc_giu(ket_qua):
    _, U = ket_qua
    assert (U["gia_duoc_beta"].abs() < 0.05).all() and (U["khac_0"]).all()


def test_dem_so_ho_mua_thi_do_thieu(ket_qua):
    g, U = ket_qua
    b = ug.uoc_luong(*ug.phan_du(g.assign(y=np.log(g["n"])), **GB))["beta"]
    assert (b.abs() < 0.75 * U["beta"].abs()).all()


def test_phat_hien_phan_khuc_nhay_hon():
    L = ug.khac_giua_phan_khuc(du_lieu_gia(DAP_AN, {("Produce", C.T4_SEG.index("At Risk")): -0.6}, seed=0))
    assert L.loc["Produce", "p"] < 0.01 and -0.75 < L.loc["Produce", "lech_At Risk"] < -0.3


def test_khong_nhom_hang_nho_nao_o_ca_phan_hoc_va_phan_thu():
    i = du_lieu_gia({"Produce": -1.0}, so_nhom_nho=23, so_tuan=6)["i"]
    da_thu = []
    for hoc, thu in ug.chia_mau(i):
        assert not set(i[hoc]) & set(i[thu])
        da_thu += thu.tolist()
    assert sorted(da_thu) == list(range(len(i)))   # mỗi dòng được dự đoán đúng một lần


def test_gop_trung_vi_tinh_tay():
    """beta: 1, 2, 4 -> trung vị 2. se² + (beta - 2)²: 0,01 + 1; 0,04 + 0; 0,09 + 4 -> trung vị 1,01."""
    cac_lan = [pd.DataFrame({"beta": [b], "se": [s], "t": [b / s], "so_dong": [5]}, index=pd.Index(["Produce"], name="nhom"))
               for b, s in ((1.0, 0.1), (2.0, 0.2), (4.0, 0.3))]
    r = ug.gop_trung_vi(cac_lan).loc["Produce"]
    np.testing.assert_allclose([r["beta"], r["se"], r["t"]], [2.0, np.sqrt(1.01), 2 / np.sqrt(1.01)])
    assert not ug.gop_trung_vi(cac_lan).isna().any().any()


def test_uplift_bang_0_khi_khong_giam_va_tang_theo_muc_giam():
    x = np.linspace(0, 0.5, 11)
    assert ug.uplift(0, -1.5) == 0
    assert (np.diff(ug.uplift(x, -1.5)) > 0).all()
    np.testing.assert_allclose(ug.uplift(0.2, -1.0), 0.25)


def test_khong_nhom_nao_duoc_giu_thi_bao_ro():
    with pytest.raises(ValueError, match="Không nhóm hàng nào"):
        ug.kiem_tra_giu(pd.DataFrame({"giu": [False, False]}))
    ug.kiem_tra_giu(pd.DataFrame({"giu": [False, True]}))
