"""Trang 8 (tuần 4): xếp hạng ưu đãi theo phân khúc bằng PROMETHEE I, II, III và chia ngân sách.

Chỉ đọc bảng tổng hợp trong data/processed/tuan-4/ (không có household_key). Test đổi thư mục bằng biến môi trường
DSS_TUAN4_DATA. Xếp hạng và chia ngân sách gọi hàm trong src/, trang này chỉ nhận tham số và hiển thị.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app import common as cm  # noqa: E402
from src import config as C  # noqa: E402
from src.model_driven import allocate_lp as al  # noqa: E402
from src.model_driven import rank_by_segment as rk  # noqa: E402
from src.paths import DATA_T4  # noqa: E402

LENH = ".venv\\Scripts\\python -m src.run_tuan4"
KHOA_W = [f"t4_w_{c}" for c in C.T4_TIEU_CHI]
TEN_TRAN = {"eligible_v2": "Áp trần cho mọi loại (mặc định)", "eligible": "Theo cột gốc của Thịnh (không áp trần cho F, P)"}
MAU_HANG_1, MAU_TOP_5 = "background-color: #ffe08a; color: #1a1a1a", "background-color: #e8f1fb; color: #1a1a1a"


@st.cache_data(show_spinner=False)
def doc_bang(duong_dan: str, sua_luc: float) -> pd.DataFrame:
    """sua_luc: thời điểm sửa file, để chạy lại run_tuan4 thì trang đọc bảng mới."""
    return pd.read_csv(duong_dan, encoding="utf-8-sig")


def lay_bang(ten: str) -> pd.DataFrame:
    p = Path(os.environ.get("DSS_TUAN4_DATA", DATA_T4)) / ten
    if not p.exists():
        cm.chua_co(f"{ten} của luồng tuần 4", LENH)
    return doc_bang(str(p), p.stat().st_mtime)


def ve_mac_dinh() -> None:
    for k, w in zip(KHOA_W, C.T4_W):
        st.session_state[k] = float(w)


def to_mau(d: pd.DataFrame):
    """Hạng 1 và các ưu đãi ngang hạng 1: vàng. Các hạng còn lại trong 5 hạng đầu: xanh nhạt."""
    def mot_dong(r):
        mau = MAU_HANG_1 if r["Ghi chú"].startswith(("Đề xuất", "Ngang")) else MAU_TOP_5 if r["Hạng"] <= 5 else ""
        return [mau] * len(r)
    dinh_dang = {"Hiệu quả": "{:.1%}", "Chi phí": "{:.2%}", "Phù hợp": "{:.1%}", "φ+": "{:.3f}", "φ−": "{:.3f}",
                 "φ": "{:+.3f}"}
    return d.style.apply(mot_dong, axis=1).format(dinh_dang)


def ghi_chu(r) -> str:
    if r.la_de_xuat:
        return "Đề xuất"
    if r.ngang_hang_1:
        return "Ngang hạng 1"
    return "Không so được" if r.khong_so_sanh_voi_hang_1 else ""


cm.tieu_de("Xếp hạng ưu đãi theo phân khúc", "Tuần 4. Phương án = ưu đãi. PROMETHEE chạy riêng trong từng phân khúc RFM, "
           "rồi quy hoạch tuyến tính chia ngân sách.")
st.info("Thanh bên trái là tham số của luồng tuần 3, **không ảnh hưởng trang này**. Tham số của trang nằm ngay bên dưới.")
E, tom_tat = lay_bang("evaluation_table.csv"), lay_bang("segment_summary.csv")

# ----------------------------------------------------------------------------- tham số
for k, w in zip(KHOA_W, C.T4_W):
    st.session_state.setdefault(k, float(w))
c1, c2 = st.columns([3, 2])
with c1:
    st.subheader("Trọng số tiêu chí")
    for k, c, h in zip(KHOA_W, C.T4_TIEU_CHI, C.T4_HUONG):
        st.slider(f"{C.T4_TEN_TIEU_CHI[c]} ({h})", 0.0, 1.0, step=0.005, format="%.3f", key=k)
    st.button("Về mặc định Rajković", key="t4_mac_dinh", on_click=ve_mac_dinh)
with c2:
    st.subheader("Ưu đãi được xét")
    loai = [m for m, ten in C.T4_TEN_LOAI.items() if st.checkbox(f"{m}: {ten}", value=m in C.T4_LOAI_BAT, key=f"t4_loai_{m}")]
    cot = st.radio("Trần chi phí", list(TEN_TRAN), format_func=TEN_TRAN.get, key="t4_tran")
w = cm.trong_so_chuan_hoa([st.session_state[k] for k in KHOA_W])
if w is None:
    st.error("Tổng trọng số bằng 0. Tăng ít nhất một trọng số.")
    st.stop()
if not loai:
    st.error("Chưa bật loại ưu đãi nào. Chọn ít nhất một loại.")
    st.stop()
c1.caption("Sau khi quy về tổng bằng 1: " + " · ".join(f"{C.T4_TEN_TIEU_CHI[c]} **{v:.3f}**" for c, v in zip(C.T4_TIEU_CHI, w))
           + ". Mặc định theo Rajković và cộng sự (2020) `PAPER`.")
if "F" in loai:
    c2.caption("F: dữ liệu không có thông tin giao hàng, hiệu quả là số quy đổi `TAM`.")

try:
    R, ng = rk.xep_hang_tat_ca(E, tuple(w), cot, loai)
except ValueError as e:
    st.error(str(e))
    st.stop()
top = rk.uu_dai_hang_1(R)

# ----------------------------------------------------------------------------- bảng xếp hạng một phân khúc
st.subheader("Xếp hạng trong từng phân khúc")
s = st.radio("Phân khúc", C.T4_SEG, horizontal=True, key="t4_segment")
tt = tom_tat.set_index("segment").loc[s]
d = R[R["segment"] == s]
st.caption(f"{s}: {int(tt['so_ho']):,} hộ, {tt['ty_le_doanh_thu']:.1%} doanh thu, {len(d)} ưu đãi được xét.")
if d.empty:
    st.warning(f"Không còn ưu đãi hợp lệ nào cho {s} với cấu hình này. Bật thêm loại ưu đãi hoặc đổi cách áp trần.")
else:
    dau = top.set_index("segment").loc[s]
    st.success(f"Ưu đãi đề xuất cho **{s}**: **{dau['offer_id']}, {dau['offer_name']}** (φ = {dau['phi']:+.3f})")
    if "TAM" in f"{dau['nhan_g1']} {dau['nhan_g2']}":
        st.warning(f"Kết quả tạm: hạng 1 có số liệu gắn nhãn `TAM` (hiệu quả: {dau['nhan_g1']}, chi phí: {dau['nhan_g2']}), "
                   "tức là dựa trên giả định, chưa đo được từ dữ liệu.")
    if dau["so_hang_1"] > 1:
        st.warning(f"Có {dau['so_hang_1']} ưu đãi cùng hạng 1, hệ thống lấy mã nhỏ hơn.")
    for c in rk.canh_bao(ng[ng["segment"] == s]):
        st.warning(c)
    d = d.assign(la_de_xuat=d["offer_id"] == dau["offer_id"])
    st.dataframe(to_mau(pd.DataFrame({
        "Hạng": d["hang"], "Mã": d["offer_id"], "Ưu đãi": d["offer_name"], "Hiệu quả": d["g1_effect"],
        "Chi phí": d["g2_cost"], "Phù hợp": d["g3_fit"], "φ+": d["phi_cong"], "φ−": d["phi_tru"], "φ": d["phi"],
        "Nhãn g1": d["nhan_g1"], "Nhãn g2": d["nhan_g2"],
        "Ghi chú": [ghi_chu(r) for r in d.itertuples()]}).reset_index(drop=True)), hide_index=True,
        height=min(600, 40 + 35 * len(d)))
    st.caption("Vàng: ưu đãi đề xuất và các ưu đãi ngang hạng 1 (khoảng PROMETHEE III chồng nhau). Xanh nhạt: 5 hạng đầu. "
               "Không so được: so với hạng 1, một bên hơn ở φ+ còn bên kia hơn ở φ− (PROMETHEE I).")
    st.caption("Nhãn g1, g2: căn cứ của hiệu quả và chi phí. Độ phù hợp luôn là `DATA`. Hiệu quả chỉ dùng để xếp hạng, không đọc "
               "là % doanh thu tăng thật. Không so φ giữa hai phân khúc.")
    cap = rk.cap_khong_so_sanh(d)
    st.markdown("**PROMETHEE I**, các cặp không so sánh được trong 5 hạng đầu: "
                + (", ".join("–".join(x) for x in cap) if cap else "không có") + ".")
    with st.expander("Ngưỡng q, p của phân khúc này"):
        n = ng[ng["segment"] == s]
        st.dataframe(pd.DataFrame({
            "Tiêu chí": n["tieu_chi"].map(C.T4_TEN_TIEU_CHI), "Hướng": n["huong"], "Hàm": n["ham"], "q": n["q"].round(5),
            "p": n["p"].round(5), "Trọng số": n["trong_so"].round(3)}), hide_index=True)
        st.caption("q, p = chênh lệch nhỏ nhất và lớn nhất giữa các ưu đãi đang xét, theo Podvezko & Podviezko (2010) `PAPER`. "
                   "Sẽ thay bằng ý kiến chuyên gia khi có.")

# ----------------------------------------------------------------------------- chia ngân sách
st.subheader("Chia ngân sách")
ty_le = st.slider("Ngân sách, % của chi phí khi gửi cho mọi hộ dùng được ưu đãi", 0, 100, 50, step=5, format="%d%%",
                  key="t4_ngan_sach") / 100
t, B = al.phan_bo(top, ty_le)
o1, o2, o3 = st.columns(3)
o1.metric("Ngân sách B", f"{B:,.2f} USD")
o2.metric("Đã dùng", f"{t['chi_phi'].sum():,.2f} USD")
o3.metric("Số hộ được gửi", f"{int(t['so_ho_gui'].sum()):,}")
st.dataframe(pd.DataFrame({
    "Phân khúc": t["segment"], "Ưu đãi hạng 1": t["offer_id"] + ", " + t["offer_name"],
    "Hộ dùng được": t["so_ho_dung_duoc"], "Số hộ được gửi": t["so_ho_gui"], "Chi phí (USD)": t["chi_phi"].round(2),
    "g1/g2": t["ty_so_e_c"].round(2), "Nhãn hiệu quả": t["nhan_g1"]}), hide_index=True)
st.caption("Toàn bộ bảng này gắn nhãn `TAM`: mức ngân sách là kịch bản, mỗi hộ dùng ưu đãi 1 lần. Tiền được cấp lần lượt theo "
           "tỷ số g1/g2 từ cao xuống. Các phân khúc có tỷ số gần bằng nhau thì thứ tự chưa đáng tin, nên 0 hộ không có nghĩa "
           "là phân khúc đó không cần ưu đãi.")
