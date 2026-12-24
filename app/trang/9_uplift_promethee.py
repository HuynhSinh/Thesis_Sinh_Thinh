"""Trang 9 (tuần 4, luồng uplift): uplift theo nhóm hàng, PROMETHEE I, II, III xếp hạng ưu đãi, PROMETHEE V chia ngân sách.

Chỉ đọc bảng tổng hợp trong data/processed/tuan-4/ (không có household_key). Test đổi thư mục bằng biến môi trường
DSS_TUAN4_DATA. Xếp hạng và chia ngân sách gọi hàm trong src/, trang này chỉ nhận tham số và hiển thị.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from app import common as cm  # noqa: E402
from src import config as C  # noqa: E402
from src.model_driven import promethee_chung as pc  # noqa: E402
from src.paths import DATA_T4  # noqa: E402

LENH = ".venv\\Scripts\\python -m src.run_uplift"
KHOA_W = [f"t4u_w_{c}" for c in C.T4U_TIEU_CHI]
MAU_GIU, MAU_LOAI = "#257de0", "#8c8c8c"
MAU_HANG_1, MAU_NGANG = "background-color: #ffe08a; color: #1a1a1a", "background-color: #fff3cd; color: #1a1a1a"
NGUON = [
    ("Uplift theo nhóm hàng", "Double ML: phần dư theo phần dư, 5 phần, 11 lần chia lấy trung vị", "PAPER", "Chernozhukov và cộng sự (2018); Clarke & Polselli (2026)"),
    ("Dạng (1 − x)^β − 1", "Lũy thừa theo chỉ số giá", "PAPER", "van Heerde, Leeflang & Wittink (2002)"),
    ("β, khoảng tin cậy", "Ước lượng từ transaction_data và causal_data", "DATA", "uplift_nhom_hang.csv"),
    ("Giữ hay loại nhóm hàng", "|t| > 1,96 và qua giả dược (mức giảm tuần sau)", "PAPER", "Athey & Imbens (2017)"),
    ("Mức giảm 10% và 20%", "Dải thường dùng, có trong dữ liệu", "PAPER + DATA", "van Heerde và cộng sự (2002); Baek và cộng sự (2025)"),
    ("Chi phí, độ phù hợp", "Tính từ giỏ hàng của từng phân khúc", "DATA", "uplift_xep_hang.csv"),
    ("Cửa sổ 112 ngày", "Lấy theo file ưu đãi", "TAM", "Chưa có tài liệu"),
    ("Trọng số mặc định", "0,330 / 0,295 / 0,135", "PAPER", "Rajković và cộng sự (2020)"),
    ("q, p", "Chênh lệch nhỏ nhất, lớn nhất; thay bằng ý kiến chuyên gia khi có", "PAPER", "Podvezko & Podviezko (2010)"),
    ("Chia ngân sách", "PROMETHEE V, mỗi phân khúc đúng 1 ưu đãi", "PAPER", "Brans & Mareschal (2005), công thức 5.25–5.27"),
    ("Ngân sách", "Người dùng nhập", "—", "Albert & Goldenberg (2021)"),
    ("Áp uplift của giảm giá thẻ cho ưu đãi gửi riêng", "Coi hai loại có cùng tác động", "TAM", "Chưa kiểm chứng được bằng dữ liệu này"),
]


@st.cache_data(show_spinner=False)
def doc_bang(duong_dan: str, sua_luc: float) -> pd.DataFrame:
    """sua_luc: thời điểm sửa file, để chạy lại run_uplift thì trang đọc bảng mới."""
    return pd.read_csv(duong_dan, encoding="utf-8-sig")


def lay_bang(ten: str) -> pd.DataFrame:
    p = Path(os.environ.get("DSS_TUAN4_DATA", DATA_T4)) / ten
    if not p.exists():
        cm.chua_co(f"{ten} của luồng uplift", LENH)
    return doc_bang(str(p), p.stat().st_mtime)


def ve_mac_dinh() -> None:
    for k, w in zip(KHOA_W, C.T4_W):
        st.session_state[k] = float(w)


def ly_do(r) -> str:
    """Vì sao nhóm hàng bị loại."""
    if r.giu:
        return ""
    if not r.qua_gia_duoc:
        return f"trượt giả dược (t = {r.gia_duoc_t:.2f})"
    return "giảm giá không làm tăng mua" if r.beta >= 0 else f"uplift chưa khác 0 (t = {r.t:.2f})"


def bieu_do(U: pd.DataFrame, muc: int) -> go.Figure:
    """Uplift và khoảng tin cậy 95%. Nhóm được giữ ở trên, nhóm bị loại tô xám ở dưới."""
    d = U.sort_values(["giu", f"uplift_{muc}"], ascending=True)
    fig = go.Figure()
    for giu, ten, mau in ((True, "Được giữ", MAU_GIU), (False, "Bị loại", MAU_LOAI)):
        k = d[d["giu"] == giu]
        u, thap, cao = (100 * k[f"uplift_{muc}{hau_to}"] for hau_to in ("", "_thap", "_cao"))
        fig.add_scatter(x=u, y=k["nhan"], mode="markers", name=ten, marker=dict(size=10, color=mau),
                        error_x=dict(type="data", symmetric=False, array=cao - u, arrayminus=u - thap, color=mau, thickness=2, width=0),
                        customdata=np.column_stack([thap, cao, k["beta"], k["gia_duoc_t"]]),
                        hovertemplate="%{y}<br>Uplift %{x:.1f}% (95%: %{customdata[0]:.1f}% đến %{customdata[1]:.1f}%)"
                                      "<br>β = %{customdata[2]:.2f}, giả dược t = %{customdata[3]:.2f}<extra></extra>")
    fig.update_yaxes(categoryorder="array", categoryarray=d["nhan"].tolist(), showgrid=False)
    fig.update_xaxes(title=f"Lượng mua tăng thêm khi giảm giá {muc}%", ticksuffix="%", rangemode="tozero")
    fig.update_layout(height=60 + 42 * len(d), margin=dict(t=30, b=10), legend=dict(orientation="h", y=1.1))
    return fig


def to_mau(d: pd.DataFrame):
    """Hạng 1: vàng đậm. Ngang hạng 1 theo PROMETHEE III: vàng nhạt."""
    def mot_dong(r):
        mau = MAU_HANG_1 if r["Hạng"] == 1 else MAU_NGANG if r["Ghi chú"].startswith("Ngang") else ""
        return [mau] * len(r)
    return d.style.apply(mot_dong, axis=1).format({"Uplift (% giỏ)": "{:.2%}", "Chi phí (% giỏ)": "{:.2%}", "Phù hợp": "{:.1%}",
                                                    "φ+": "{:.3f}", "φ−": "{:.3f}", "φ": "{:+.3f}"})


def ghi_chu(r) -> str:
    if r.hang == 1:
        return "Hạng 1"
    return "Ngang hạng 1" if r.ngang_hang_1 else "Không so được" if r.khong_so_sanh_voi_hang_1 else ""


cm.tieu_de("Uplift và xếp hạng ưu đãi", "Tuần 4. Uplift đo bằng Double ML, PROMETHEE xếp hạng ưu đãi cho từng phân khúc RFM, PROMETHEE V "
           "chọn mỗi phân khúc một ưu đãi trong ngân sách.")
st.info("Thanh bên trái là tham số của luồng tuần 3, **không ảnh hưởng trang này**. Tham số của trang nằm ngay bên dưới.")
U, E = lay_bang("uplift_nhom_hang.csv").set_index("nhom"), lay_bang("uplift_xep_hang.csv")
bang_q_p = lay_bang("uplift_nguong.csv").set_index("tieu_chi")
ts = lay_bang("uplift_thong_so.csv").set_index("thong_so")["gia_tri"]

# ----------------------------------------------------------------------------- 1. uplift theo nhóm hàng
st.subheader("Giảm giá làm khách mua thêm bao nhiêu")
U["ly_do"] = [ly_do(r) for r in U.itertuples()]
U["nhan"] = [C.T4U_TEN_NHOM[c] + (f", {ld}" if ld else "") for c, ld in zip(U.index, U["ly_do"])]
st.plotly_chart(bieu_do(U, 20))
st.caption("Chấm: uplift ước lượng khi giảm giá 20%, vạch: khoảng tin cậy 95%. Uplift là phần mua thêm do giảm giá gây ra, đã tách tác động "
           "của trưng bày và tờ rơi. Giả dược: thử mức giảm của tuần sau, nó không thể làm tăng lượng mua tuần này, nên nhóm nào vẫn ra "
           "\"tác động\" thì số đo không đáng tin và bị loại.")
with st.expander("Xem dạng bảng"):
    st.dataframe(pd.DataFrame({
        "Nhóm hàng": [C.T4U_TEN_NHOM[c] for c in U.index], "β": U["beta"].round(3), "Sai số": U["se"].round(3), "t": U["t"].round(2),
        "Giả dược t": U["gia_duoc_t"].round(2), "Uplift 10%": U["uplift_10"].map("{:.1%}".format),
        "Uplift 20%": U["uplift_20"].map("{:.1%}".format),
        "Khoảng tin cậy 95% (20%)": [f"{a:.1%} đến {b:.1%}" for a, b in zip(U["uplift_20_thap"], U["uplift_20_cao"])],
        "Giữ": np.where(U["giu"], "Có", "Không"), "Lý do loại": U["ly_do"]}), hide_index=True)

# ----------------------------------------------------------------------------- 2. trọng số
st.subheader("Trọng số tiêu chí")
for k, w in zip(KHOA_W, C.T4_W):
    st.session_state.setdefault(k, float(w))
for cot, k, c, h in zip(st.columns(3), KHOA_W, C.T4U_TIEU_CHI, C.T4U_HUONG):
    cot.slider(f"{C.T4U_TEN_TIEU_CHI[c]} ({h})", 0.0, 1.0, step=0.005, format="%.3f", key=k)
st.button("Về mặc định Rajković", key="t4u_mac_dinh", on_click=ve_mac_dinh)
w = cm.trong_so_chuan_hoa([st.session_state[k] for k in KHOA_W])
if w is None:
    st.error("Tổng trọng số bằng 0. Tăng ít nhất một trọng số.")
    st.stop()
ng = {c: (float(bang_q_p.loc[c, "q"]), float(bang_q_p.loc[c, "p"])) for c in C.T4U_TIEU_CHI}
st.caption("Sau khi quy về tổng bằng 1: " + " · ".join(f"{C.T4U_TEN_TIEU_CHI[c]} **{v:.3f}**" for c, v in zip(C.T4U_TIEU_CHI, w))
           + ". Mặc định theo Rajković và cộng sự (2020) `PAPER`.")
st.caption("Ngưỡng đang dùng (hàm linear): " + " · ".join(f"{C.T4U_TEN_TIEU_CHI[c]} q = {q:.2g}, p = {p:.4f}" for c, (q, p) in ng.items())
           + (". Theo ý kiến chuyên gia." if C.T4U_NGUONG_CHUYEN_GIA else ". Theo Podvezko & Podviezko (2010) `PAPER`, thay bằng ý kiến "
              "chuyên gia khi có.") + " Đổi trọng số không làm đổi q, p.")
G = pc.xep_hang_chung(E, tuple(w), ng)

# ----------------------------------------------------------------------------- 3. xếp hạng
st.subheader("Xếp hạng trong từng phân khúc")
s = st.radio("Phân khúc", C.T4_SEG, horizontal=True, key="t4u_segment")
d = G[G["segment"] == s]
dau = d.iloc[0]
st.success(f"**{s}** ({int(dau['so_ho']):,} hộ): **{dau['offer_id']}, {pc.ten_uu_dai(dau['nhom'], dau['x']).lower()}** đứng hạng 1 theo "
           f"PROMETHEE II với bộ trọng số đang chọn (φ = {dau['phi']:+.3f})")
st.dataframe(to_mau(pd.DataFrame({
    "Hạng": d["hang"], "Mã": d["offer_id"], "Ưu đãi": [pc.ten_uu_dai(c, x) for c, x in zip(d["nhom"], d["x"])],
    "Uplift (% giỏ)": d["uplift"], "Chi phí (% giỏ)": d["chi_phi"], "Phù hợp": d["phu_hop"], "φ+": d["phi_cong"], "φ−": d["phi_tru"],
    "φ": d["phi"], "Ghi chú": [ghi_chu(r) for r in d.itertuples()]}).reset_index(drop=True)), hide_index=True,
    height=min(600, 40 + 35 * len(d)))
st.caption("Vàng đậm: hạng 1. Vàng nhạt: ngang hạng 1 (khoảng PROMETHEE III chồng nhau), nên coi như chưa phân được hơn kém. Không so được: so "
           "với hạng 1, một bên hơn ở φ+ còn bên kia hơn ở φ− (PROMETHEE I). PROMETHEE chạy chung mọi phân khúc nên φ cùng một thang.")

# ----------------------------------------------------------------------------- 4. chia ngân sách
st.subheader("Chia ngân sách")
thap, cao = (float(np.ceil(v)) for v in pc.khoang_ngan_sach(G))
st.session_state.setdefault("t4u_ngan_sach", cao)
B = st.number_input(f"Ngân sách cho một đợt {int(ts['ngay_dot'])} ngày (USD)", min_value=0.0, step=500.0, format="%.0f", key="t4u_ngan_sach")
o1, o2 = st.columns(2)
o1.metric("Ít nhất để phân khúc nào cũng có ưu đãi", f"{thap:,.0f} USD")
o2.metric("Đủ để mọi phân khúc nhận hạng 1", f"{cao:,.0f} USD")
v = pc.promethee_v(G, B)
if v is None:
    st.error(f"Ngân sách {B:,.0f} USD không đủ cho mỗi phân khúc một ưu đãi. Cần ít nhất {thap:,.0f} USD.")
else:
    st.dataframe(pd.DataFrame({
        "Phân khúc": v["segment"], "Mã": v["offer_id"], "Ưu đãi": [pc.ten_uu_dai(c, x) for c, x in zip(v["nhom"], v["x"])],
        "Hạng trong phân khúc": v["hang"], "Số hộ": v["so_ho_nhan"], "Chi phí (USD)": v["chi_phi_dot"].round(0),
        "Mua thêm (USD)": v["mua_them_dot"].round(0)}), hide_index=True)
    st.caption(f"Tổng: {int(v['so_ho_nhan'].sum()):,} hộ, chi phí {v['chi_phi_dot'].sum():,.0f} USD, mua thêm {v['mua_them_dot'].sum():,.0f} USD "
               "tính theo giá trước ưu đãi, **chưa trừ giá vốn** nên không phải lợi nhuận. Hộ được gửi là hộ đã mua nhóm hàng đó trong "
               f"{int(ts['cua_so'])} ngày cuối.")

# ----------------------------------------------------------------------------- 5. nguồn của các con số
with st.expander("Các con số từ đâu ra"):
    st.table(pd.DataFrame(NGUON, columns=["Con số", "Cách tính", "Nhãn", "Nguồn"]).set_index("Con số"))   # st.table tự xuống dòng
    st.caption("`PAPER`: có bài báo hoặc sách. `DATA`: tính từ Dunnhumby. `TAM`: chưa có căn cứ. Uplift đo từ giảm giá thẻ công khai tại cửa "
               "hàng, còn hệ thống gửi ưu đãi riêng cho phân khúc: coi hai loại có cùng tác động là `TAM`.")
