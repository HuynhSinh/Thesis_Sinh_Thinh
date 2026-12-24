"""Test ba tiêu chí từ uplift, PROMETHEE chạy chung, PROMETHEE V và độ nhạy, trên bảng nhỏ biết trước đáp án."""
import itertools

import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import luu_bang as lb
from src.model_driven import do_nhay_uplift as dn
from src.model_driven import evaluation_uplift as eu
from src.model_driven import promethee as pm
from src.model_driven import promethee_chung as pc
from tests.tuan4_gia import ghi_uu_dai, uu_dai_5
from tests.uplift_gia import bang_gia

NGUONG = {"uplift": (0.0, 0.1), "chi_phi": (0.0, 0.05), "phu_hop": (0.0, 0.8)}


# ---------------------------------------------------------------------------- ba tiêu chí
@pytest.fixture
def giao_dich():
    """2 phân khúc x 2 nhóm hàng. Ngày cuối là 200, cửa sổ 112 ngày: chỉ giỏ từ ngày 89 trở đi là gần đây."""
    dong = [  # giỏ, hộ, ngày, nhóm hàng, tiền, phân khúc
        (1, 1, 200, "Produce", 30.0, "Champions"), (1, 1, 200, "Frozen", 10.0, "Champions"),
        (2, 2, 100, "Produce", 20.0, "Champions"), (2, 2, 100, "Khac", 40.0, "Champions"),
        (3, 3, 50, "Frozen", 60.0, "Champions"),                                              # giỏ cũ: không tính vào 112 ngày
        (4, 4, 150, "Frozen", 25.0, "Loyal"), (4, 4, 150, "Produce", 75.0, "Loyal"),
        (5, 5, 88, "Produce", 50.0, "Loyal")]                                                 # ngày 88: vừa ra khỏi cửa sổ
    tx = pd.DataFrame(dong, columns=["BASKET_ID", "household_key", "DAY", "nhom", "SALES_VALUE", "segment"])
    h = pd.DataFrame({"household_key": [1, 2, 3, 4, 5], "segment": ["Champions"] * 3 + ["Loyal"] * 2})
    return tx, h


def test_ba_tieu_chi_va_chi_phi_dot_tinh_tay(giao_dich, monkeypatch):
    monkeypatch.setattr(C, "T4_SEG", ["Champions", "Loyal"])
    tx, h = giao_dich
    o = pd.DataFrame({"offer_id": ["C01", "C14"], "nhom": ["Produce", "Frozen"], "x": [0.2, 0.5]})
    beta = pd.Series({"Produce": -1.0, "Frozen": -2.0})                     # k = 0,8^-1 = 1,25 và 0,5^-2 = 4
    E, ho = eu.bang_danh_gia(*eu.gio_theo_nhom(tx), h, beta, o, ngay_dot=56, cua_so=112)
    E = E.set_index(["segment", "offer_id"])
    # Champions, rau quả: giỏ 1 và 2, tỷ trọng (30 + 20) / (40 + 60) = 0,5; hộ 1, 2 trong 3 hộ; chi tiêu 50 x 56/112 = 25
    r = E.loc[("Champions", "C01")]
    np.testing.assert_allclose(r[["ty_trong", "uplift", "chi_phi", "phu_hop", "chi_tieu_dot", "chi_phi_dot", "mua_them_dot"]].astype(float),
                               [0.5, 0.5 * 0.25, 0.5 * 0.2 * 1.25, 2 / 3, 25, 25 * 0.2 * 1.25, 25 * 0.25])
    # Champions, đông lạnh: giỏ 1 và 3, tỷ trọng 70 / 100; giỏ 3 cũ nên chỉ còn hộ 1 và 10 USD
    r = E.loc[("Champions", "C14")]
    np.testing.assert_allclose(r[["ty_trong", "uplift", "chi_phi", "phu_hop", "chi_phi_dot"]].astype(float),
                               [0.7, 0.7 * 3, 0.7 * 0.5 * 4, 1 / 3, 5 * 0.5 * 4])
    # Loyal, rau quả: tỷ trọng 125 / 150, hộ 5 mua ngày 88 nên không tính
    r = E.loc[("Loyal", "C01")]
    np.testing.assert_allclose(r[["ty_trong", "phu_hop", "chi_phi_dot"]].astype(float), [125 / 150, 0.5, 37.5 * 0.2 * 1.25])
    r = E.loc[("Loyal", "C14")]
    np.testing.assert_allclose(r[["ty_trong", "phu_hop", "chi_phi_dot"]].astype(float), [0.25, 0.5, 12.5 * 0.5 * 4])
    assert ho["Champions", "Produce"] == {1, 2} and ho["Champions", "Frozen"] == {1} and ho["Loyal", "Produce"] == {4}


def test_beta_rieng_tung_phan_khuc(giao_dich, monkeypatch):
    monkeypatch.setattr(C, "T4_SEG", ["Champions", "Loyal"])
    tx, h = giao_dich
    o = pd.DataFrame({"offer_id": ["C01"], "nhom": ["Produce"], "x": [0.5]})
    E, _ = eu.bang_danh_gia(*eu.gio_theo_nhom(tx), h, pd.DataFrame({"Champions": [-1.0], "Loyal": [-2.0]}, index=["Produce"]), o, 39)
    np.testing.assert_allclose(E["uplift"] / E["ty_trong"], [1.0, 3.0])


def test_do_dai_dot_la_trung_vi_lam_tron_len():
    assert eu.do_dai_dot(pd.DataFrame({"START_DAY": [1, 1, 1, 1], "END_DAY": [10, 38, 39, 60]})) == 39   # trung vị 38,5


def test_thay_bo_uu_dai_khong_sua_code(tmp_path):
    """Bộ 5 ưu đãi khác hẳn: chỉ X2 (rau quả 25%) là giảm giá theo nhóm hàng được giữ."""
    from src.model_driven import eligibility as el
    e = el.doc_uu_dai(ghi_uu_dai(tmp_path, *uu_dai_5()))
    o = eu.chon_uu_dai(e, pd.Series({"Produce": True, "Beverages": False}))
    assert o[["offer_id", "nhom", "x"]].to_numpy().tolist() == [["X2", "Produce", 0.25]]
    with pytest.raises(ValueError, match="không có ưu đãi"):
        eu.chon_uu_dai(e, pd.Series({"Frozen": True}))


# ---------------------------------------------------------------------------- PROMETHEE chạy chung
def test_xep_hang_chung_goi_dung_promethee_va_hang_theo_phan_khuc():
    E = bang_gia()
    G = pc.xep_hang_chung(E, ng=NGUONG)
    assert abs(G["phi"].sum()) < 1e-9 and len(G) == len(E)
    kq = pm.chay_promethee(E[C.T4U_TIEU_CHI].to_numpy(), C.T4U_HUONG, C.T4_W, [dict(loai="linear", q=q, p=p) for q, p in NGUONG.values()],
                           C.ALPHA, C.KIEU_SIGMA)
    dung = E.assign(phi=kq["phi"]).set_index(["segment", "offer_id"])["phi"]
    np.testing.assert_allclose(G.set_index(["segment", "offer_id"])["phi"].reindex(dung.index), dung)
    for _, d in G.groupby("segment"):
        assert d["hang"].tolist() == [1, 2, 3, 4] and d["phi"].is_monotonic_decreasing and d["ngang_hang_1"].iloc[0]
    assert list(dict.fromkeys(G["segment"])) == C.T4_SEG and pc.hang_1(G).index.tolist() == C.T4_SEG


def test_them_phuong_an_cuc_lon_khong_lam_doi_nguong_da_truyen(monkeypatch):
    E = bang_gia()
    them = pd.concat([E, E.iloc[[0]].assign(offer_id="C99", uplift=100.0, chi_phi=100.0)], ignore_index=True)
    da_dung, goc = [], pm.chay_promethee
    monkeypatch.setattr(pc.pm, "chay_promethee", lambda X, huong, w, ham, *a: da_dung.append(ham) or goc(X, huong, w, ham, *a))
    pc.xep_hang_chung(E, ng=NGUONG)
    pc.xep_hang_chung(them, ng=NGUONG)
    assert da_dung[0] == da_dung[1] == [dict(loai="linear", q=q, p=p) for q, p in NGUONG.values()]
    assert pc.nguong(them)["uplift"][1] > 50 * pc.nguong(E)["uplift"][1]       # tính lại ngưỡng thì p đổi hẳn


def test_nguong_chuyen_gia_thay_cho_podvezko(monkeypatch):
    E = bang_gia()
    q, p = pc.nguong(E)["uplift"]
    v = np.sort(E["uplift"])
    np.testing.assert_allclose([q, p], [np.diff(v).min(), v[-1] - v[0]])
    monkeypatch.setattr(C, "T4U_NGUONG_CHUYEN_GIA", {"uplift": (0.01, 0.05), "chi_phi": (0.0, 0.02), "phu_hop": (0.1, 0.3)})
    assert pc.nguong(E) == {"uplift": (0.01, 0.05), "chi_phi": (0.0, 0.02), "phu_hop": (0.1, 0.3)}
    monkeypatch.setattr(C, "T4U_NGUONG_CHUYEN_GIA", {"uplift": (0.01, 0.05)})
    with pytest.raises(ValueError, match="thiếu tiêu chí"):
        pc.nguong(E)


def test_tieu_chi_khong_phan_biet_duoc_thi_bo_qua():
    G = pc.xep_hang_chung(bang_gia().assign(phu_hop=0.5))
    assert np.isfinite(G["phi"]).all() and abs(G["phi"].sum()) < 1e-9


# ---------------------------------------------------------------------------- PROMETHEE V
@pytest.fixture(scope="module")
def G():
    return pc.xep_hang_chung(bang_gia(), ng=NGUONG)


def test_promethee_v_bang_cach_thu_het_moi_to_hop(G):
    thap, cao = pc.khoang_ngan_sach(G)
    theo_pk = [G[G["segment"] == s] for s in C.T4_SEG]
    c = np.array([sum(t) for t in itertools.product(*(d["chi_phi_dot"] for d in theo_pk))])
    phi = np.array([sum(t) for t in itertools.product(*(d["phi"] for d in theo_pk))])       # 4^6 = 4.096 tổ hợp
    np.testing.assert_allclose([thap, c.min()], thap)
    for B in np.linspace(thap + 1, cao + 1, 6):
        v = pc.promethee_v(G, B)
        assert v["segment"].tolist() == C.T4_SEG and v["chi_phi_dot"].sum() <= B + 1e-6
        np.testing.assert_allclose(v["phi"].sum(), phi[c <= B].max())
    assert pc.promethee_v(G, cao + 1)["offer_id"].tolist() == pc.hang_1(G).tolist()


def test_ngan_sach_qua_nho_thi_tra_ve_none(G):
    assert pc.promethee_v(G, pc.khoang_ngan_sach(G)[0] * 0.99) is None


def test_moi_ho_toi_da_mot_uu_dai_trong_mot_muc_ngan_sach(G):
    ho, dau = {}, 0
    for s in C.T4_SEG:                                                        # mỗi phân khúc 50 hộ riêng, các nhóm hàng chồng nhau
        for j, c in enumerate(dict.fromkeys(G["nhom"])):
            ho[s, c] = set(range(dau + 5 * j, dau + 50))
        dau += 50
    muc = pc.cac_muc_ngan_sach(G)
    pb, ds = pc.phan_bo_cac_muc(G, ho, muc)
    assert len(muc) == C.T4U_SO_MUC_B and len(pb) == C.T4U_SO_MUC_B * len(C.T4_SEG)
    assert not ds.duplicated(["muc", "household_key"]).any() and set(ds["muc"]) == set(range(1, C.T4U_SO_MUC_B + 1))
    ho["Loyal", "Produce"] = ho["Loyal", "Meat & Seafood"] = ho["Champions", "Produce"] | ho["Champions", "Meat & Seafood"]
    with pytest.raises(ValueError, match="2 ưu đãi"):                          # hộ nằm ở hai phân khúc: phải báo lỗi
        pc.phan_bo_cac_muc(G, ho, muc)
    with pytest.raises(ValueError, match="không đủ"):
        pc.phan_bo_cac_muc(G, ho, [1.0])


# ---------------------------------------------------------------------------- độ nhạy
def test_dem_va_tuong_quan_hang(G):
    a = pd.Series("C01", index=C.T4_SEG)
    b = a.replace({"C01": "C02"})
    d = dn.dem_dai([a, a, b], "trong_so")
    assert d.columns.tolist() == dn.COT_NHAY and (d["tong_lan"] == 3).all()
    assert d.groupby("offer_id")["so_lan"].unique().map(list).to_dict() == {"C01": [2], "C02": [1]}
    assert dn.giong(G, G) == pytest.approx(1)
    assert dn.giong(G, G.assign(hang=5 - G["hang"])) == pytest.approx(-1)


def test_do_nhay_giu_nguyen_nguong_tru_dong_ghi_ro(monkeypatch):
    """Đếm số lần tính lại ngưỡng: chỉ ở các dòng ghi rõ là đổi ngưỡng."""
    E = bang_gia()
    G, U = pc.xep_hang_chung(E, ng=NGUONG), pd.DataFrame({"beta": -1.0, "se": 0.1}, index=pd.Index(dict.fromkeys(E["nhom"]), name="nhom"))
    K = pd.DataFrame({ten: U["beta"] for ten in C.T4U_BETA_THU})
    L = pd.DataFrame({f"lech_{s}": 0.0 for s in C.T4_SEG}, index=U.index)
    goi, goc = [], pc.nguong
    monkeypatch.setattr(pc, "nguong", lambda e: goi.append(len(e)) or goc(e))
    N = dn.do_nhay_hang(G, E, NGUONG, U, lambda b, n: E, K, L, so_lan=5)
    assert goi == [len(E) // len(C.T4_SEG)] * len(C.T4_SEG) + [len(E)]        # ngưỡng riêng từng phân khúc, rồi dòng tính lại q và p
    d = N[N["phep_thu"] == "cau_hinh"]
    assert d["cau_hinh"].nunique() == 1 + 2 + 2 + 2 + len(C.T4U_BETA_THU) + 2 and not d["offer_id"].isna().any()
    assert (N[N["phep_thu"] == "trong_so"].groupby("segment")["so_lan"].sum() == 66).all()
    ban_chinh = d[d["cau_hinh"] == "bản chính"]
    assert ban_chinh["offer_id"].tolist() == pc.hang_1(G).tolist() and np.allclose(ban_chinh["giong_ban_chinh"], 1)


# ---------------------------------------------------------------------------- ghi, đọc bảng
def test_ghi_10_chu_so_va_doc_lai(tmp_path):
    d = pd.DataFrame({"q": [1 / 3], "p": [2.5]}, index=pd.Index(["uplift"], name="tieu_chi"))
    lb.ghi(d, "uplift_nguong", tmp_path)
    assert (tmp_path / "uplift_nguong.csv").read_text(encoding="utf-8-sig").split() == ["tieu_chi,q,p", "uplift,0.3333333333,2.5"]
    pd.testing.assert_frame_equal(lb.doc("uplift_nguong", tmp_path, "x", "tieu_chi"), d, atol=1e-9)
    with pytest.raises(FileNotFoundError, match="python -m abc"):
        lb.doc("khong_co", tmp_path, "python -m abc")
