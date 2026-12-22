"""Test trang "Xếp hạng ưu đãi theo phân khúc" (tuần 4) bằng AppTest, trên bảng tổng hợp GIẢ.

Thư mục dữ liệu đổi sang tmp_path qua biến môi trường DSS_TUAN4_DATA (trang tuần 4) và DSS_APP_DATA (thanh bên tuần 3).
"""
from pathlib import Path

import pandas as pd
import pytest

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from src import config as C  # noqa: E402
from src.model_driven import allocate_lp as al  # noqa: E402
from src.model_driven import rank_by_segment as rk  # noqa: E402
from tests.tuan4_gia import bang_danh_gia  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")
TRANG = "trang/8_xep_hang_uu_dai.py"


@pytest.fixture
def E(tmp_path, monkeypatch) -> pd.DataFrame:
    E = bang_danh_gia(12, 2)
    E.to_csv(tmp_path / "evaluation_table.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame({"segment": C.T4_SEG, "so_ho": 100, "ty_le_doanh_thu": 1 / 6}).to_csv(
        tmp_path / "segment_summary.csv", index=False, encoding="utf-8-sig")
    monkeypatch.setenv("DSS_TUAN4_DATA", str(tmp_path))
    monkeypatch.setenv("DSS_APP_DATA", str(tmp_path / "khong_co_tuan_3"))
    st.cache_data.clear()
    yield E
    st.cache_data.clear()


def chay() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    at.switch_page(TRANG).run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def bang(at: AppTest, cot: str) -> pd.DataFrame:
    return next(d.value for d in at.dataframe if cot in d.value.columns)


def test_trang_chay_khong_loi_va_khop_ham_trong_src(E):
    at = chay()
    assert not at.error and "Xếp hạng ưu đãi theo phân khúc" in at.title[0].value
    assert any("không ảnh hưởng trang này" in i.value for i in at.info)
    R, _ = rk.xep_hang_tat_ca(E)
    b = bang(at, "Mã")
    assert b["Mã"].tolist() == R.loc[R["segment"] == C.T4_SEG[0], "offer_id"].tolist()
    assert (b["Ghi chú"] == "Đề xuất").sum() == 1
    t, _ = al.phan_bo(rk.uu_dai_hang_1(R), 0.5)
    assert bang(at, "Số hộ được gửi")["Số hộ được gửi"].tolist() == t["so_ho_gui"].tolist()


def test_moi_khoa_widget_bat_dau_bang_t4(E):
    at = chay()
    ben = {w.key for w in at.sidebar.slider} | {w.key for w in at.sidebar.button}
    khoa = {w.key for loai in (at.slider, at.checkbox, at.radio, at.button) for w in loai} - ben
    khoa = {k for k in khoa if k not in {w.key for w in at.sidebar.radio}}
    assert khoa and all(k and k.startswith("t4_") for k in khoa)


def test_doi_trong_so_thi_hang_doi_va_nut_ve_mac_dinh(E):
    at = chay()
    truoc = bang(at, "Mã")["Mã"].tolist()
    for c, v in zip(C.T4_TIEU_CHI, (0.0, 1.0, 0.0)):
        at.slider(key=f"t4_w_{c}").set_value(v)
    at.run()
    b = bang(at, "Mã")
    assert b["Mã"].tolist() != truoc and b["Chi phí"].is_monotonic_increasing   # chỉ xét chi phí: rẻ nhất đứng đầu
    at.button(key="t4_mac_dinh").click().run()
    assert bang(at, "Mã")["Mã"].tolist() == truoc


def test_doi_phan_khuc_loai_uu_dai_va_tran(E):
    at = chay()
    at.radio(key="t4_segment").set_value("Inactive").run()
    assert set(bang(at, "Mã")["Chi phí"] <= 0.03 + 1e-9) == {True}
    at.checkbox(key="t4_loai_F").check().run()
    at.radio(key="t4_tran").set_value("eligible").run()
    assert not at.exception and "F04" in set(bang(at, "Mã")["Mã"])


def test_canh_bao_khi_hang_1_con_nhan_tam(E):
    at = chay()
    for m in ("C", "D"):
        at.checkbox(key=f"t4_loai_{m}").uncheck()
    at.run()
    assert any("TAM" in w.value and "Kết quả tạm" in w.value for w in at.warning)


def test_tham_so_khong_hop_le_thi_bao_ro(E):
    at = chay()
    for c in C.T4_TIEU_CHI:
        at.slider(key=f"t4_w_{c}").set_value(0.0)
    at.run()
    assert not at.exception and any("trọng số" in e.value for e in at.error)
    at = chay()
    for m in C.T4_LOAI_BAT:
        at.checkbox(key=f"t4_loai_{m}").uncheck()
    at.run()
    assert not at.exception and any("loại ưu đãi" in e.value for e in at.error)


def test_thieu_du_lieu_thi_bao_ro(tmp_path, monkeypatch):
    monkeypatch.setenv("DSS_TUAN4_DATA", str(tmp_path / "trong"))
    monkeypatch.setenv("DSS_APP_DATA", str(tmp_path / "trong"))
    st.cache_data.clear()
    at = chay()
    assert any("Chưa có dữ liệu" in w.value and "evaluation_table.csv" in w.value for w in at.warning)
    assert any("src.run_tuan4" in c.value for c in at.code)
