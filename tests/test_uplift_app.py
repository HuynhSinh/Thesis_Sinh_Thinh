"""Test trang "Uplift và xếp hạng ưu đãi" bằng AppTest, trên bảng tổng hợp GIẢ (biến môi trường DSS_TUAN4_DATA)."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from src import config as C  # noqa: E402
from src import luu_bang as lb  # noqa: E402
from src.model_driven import promethee_chung as pc  # noqa: E402
from tests.uplift_gia import bang_gia, bang_uplift_gia  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")
TRANG = "trang/9_uplift_promethee.py"


@pytest.fixture
def G(tmp_path, monkeypatch) -> pd.DataFrame:
    E = bang_gia(6, 1)
    ng = pc.nguong(E)
    G = pc.xep_hang_chung(E, ng=ng)
    lb.ghi(G, "uplift_xep_hang", tmp_path)
    lb.ghi(pd.DataFrame(ng, index=["q", "p"]).T.rename_axis("tieu_chi"), "uplift_nguong", tmp_path)
    lb.ghi(bang_uplift_gia(list(dict.fromkeys(E["nhom"]))), "uplift_nhom_hang", tmp_path)
    lb.ghi(pd.DataFrame({"thong_so": ["ngay_dot", "cua_so"], "gia_tri": [39, 112]}), "uplift_thong_so", tmp_path)
    monkeypatch.setenv("DSS_TUAN4_DATA", str(tmp_path))
    monkeypatch.setenv("DSS_APP_DATA", str(tmp_path / "khong_co_tuan_3"))
    st.cache_data.clear()
    yield G
    st.cache_data.clear()


def chay() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    at.switch_page(TRANG).run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def bang(at: AppTest, cot: str) -> pd.DataFrame:
    return next(d.value for d in at.dataframe if cot in d.value.columns)


def test_trang_chay_khong_loi_va_khop_ham_trong_src(G):
    at = chay()
    assert not at.error and "Uplift và xếp hạng ưu đãi" in at.title[0].value
    assert any("không ảnh hưởng trang này" in i.value for i in at.info)
    b = bang(at, "φ")
    d = G[G["segment"] == C.T4_SEG[0]]
    assert b["Mã"].tolist() == d["offer_id"].tolist() and b["Hạng"].tolist() == d["hang"].tolist()
    np.testing.assert_allclose(b["φ"], d["phi"], atol=1e-6)
    assert ((b["Ghi chú"] == "Ngang hạng 1") == (d["ngang_hang_1"] & (d["hang"] > 1)).to_numpy()).all()
    assert b["Ưu đãi"].tolist()[0] == pc.ten_uu_dai(d["nhom"].iloc[0], d["x"].iloc[0])
    v = bang(at, "Số hộ")                                                     # mặc định: ngân sách đủ cho mọi phân khúc nhận hạng 1
    assert v["Mã"].tolist() == pc.hang_1(G).tolist() and (v["Hạng trong phân khúc"] == 1).all()


def test_ten_uu_dai_tu_ghep():
    assert pc.ten_uu_dai("Meat & Seafood", 0.2) == "Giảm 20% thịt, hải sản"


def test_nhom_bi_loai_ghi_ly_do(G):
    b = bang(chay(), "Lý do loại").set_index("Nhóm hàng")
    assert b.loc["Đồ uống", "Giữ"] == "Không" and b.loc["Đồ uống", "Lý do loại"] == "trượt giả dược (t = 2.30)"
    assert (b.loc[b["Giữ"] == "Có", "Lý do loại"] == "").all()


def test_moi_khoa_widget_bat_dau_bang_t4u(G):
    at = chay()
    loai = ("slider", "button", "radio", "number_input", "selectbox", "checkbox")
    ben = {w.key for ten in loai for w in getattr(at.sidebar, ten)}
    khoa = {w.key for ten in loai for w in getattr(at, ten)} - ben
    assert khoa == {*(f"t4u_w_{c}" for c in C.T4U_TIEU_CHI), "t4u_mac_dinh", "t4u_segment", "t4u_ngan_sach"}


def test_doi_trong_so_thi_hang_doi_va_nut_ve_mac_dinh(G):
    at = chay()
    truoc = bang(at, "φ")["Mã"].tolist()
    for c, v in zip(C.T4U_TIEU_CHI, (0.0, 1.0, 0.0)):
        at.slider(key=f"t4u_w_{c}").set_value(v)
    at.run()
    b = bang(at, "φ")
    assert b["Mã"].tolist() != truoc and b["Chi phí (% giỏ)"].is_monotonic_increasing   # chỉ xét chi phí: rẻ nhất đứng đầu
    at.button(key="t4u_mac_dinh").click().run()
    assert bang(at, "φ")["Mã"].tolist() == truoc


def test_doi_phan_khuc(G):
    at = chay()
    at.radio(key="t4u_segment").set_value("Inactive").run()
    assert not at.exception and bang(at, "φ")["Mã"].tolist() == G.loc[G["segment"] == "Inactive", "offer_id"].tolist()


def test_ngan_sach_thieu_thi_bao_can_bao_nhieu(G):
    thap, cao = (np.ceil(v) for v in pc.khoang_ngan_sach(G))
    at = chay()
    at.number_input(key="t4u_ngan_sach").set_value(float(thap - 2)).run()
    assert not at.exception and any(f"Cần ít nhất {thap:,.0f} USD" in e.value for e in at.error)
    assert all("Số hộ" not in d.value.columns for d in at.dataframe)
    at.number_input(key="t4u_ngan_sach").set_value(float(thap)).run()         # đúng mức thấp nhất đang hiện thì phải đủ
    assert not at.error and bang(at, "Số hộ")["Chi phí (USD)"].sum() <= thap + 3
    assert {m.value for m in at.metric} >= {f"{thap:,.0f} USD", f"{cao:,.0f} USD"}


def test_trong_so_bang_0_thi_bao_ro(G):
    at = chay()
    for c in C.T4U_TIEU_CHI:
        at.slider(key=f"t4u_w_{c}").set_value(0.0)
    at.run()
    assert not at.exception and any("trọng số" in e.value for e in at.error)


def test_thieu_du_lieu_thi_bao_ro(tmp_path, monkeypatch):
    monkeypatch.setenv("DSS_TUAN4_DATA", str(tmp_path / "trong"))
    monkeypatch.setenv("DSS_APP_DATA", str(tmp_path / "trong"))
    st.cache_data.clear()
    at = chay()
    assert any("Chưa có dữ liệu" in w.value and "uplift_nhom_hang.csv" in w.value for w in at.warning)
    assert any("src.run_uplift" in c.value for c in at.code)
