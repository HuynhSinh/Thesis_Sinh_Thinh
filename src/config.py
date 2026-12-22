"""Cấu hình chung cho toàn luồng (tuần 3: Dunnhumby + RFM).

Mọi tham số của luồng chính đặt ở đây; script có thể ghi đè một số giá trị bằng tham số dòng lệnh.
Lý do chọn từng giá trị: archive/tuan-3/gia-dinh-va-cau-hoi.md.
"""

SEED = 42

# ---------------------------------------------------------------- RFM (mục 3.1, Miglautsch 2000)
WEIGHTS = (1, 1, 3)          # trọng số R : F : M; S = R + F + 3M (đã kiểm chứng, xem docs/rfm_ket_qua.md)
QUINTILES = (0.2, 0.4, 0.6, 0.8)
TIER_NAMES = {5: "Kim cương", 4: "Vàng", 3: "Bạc", 2: "Đồng", 1: "Ngủ đông"}

# ---------------------------------------------------------------- Mức ưu đãi (mục 3.2 - 3.3)
OFFER_QUANTILES = {"low": 0.10, "mid": 0.50, "high": 0.95}  # P10 / P50 / P95 mệnh giá coupon thật đã đổi
ANCHOR_TIER = 3              # hạng neo nhận mức P50
ZERO_BELOW_LOW_RATIO = 0.5   # mục tiêu < P10 * 0.5 -> gói 0 (không gửi)
MIN_PAIRS = 50               # hạng có ít hơn số cặp (hộ, chiến dịch) này mượn p_redeem của hạng liền trên

# ---------------------------------------------------------------- Kiểm chứng (mục 4)
VALIDATION_CUTS = (0.25, 0.50, 0.67)  # mốc cắt theo tỷ lệ khoảng DAY
ACTIVE_DAYS = 30                       # "còn hoạt động" = có mua trong 30 ngày cuối dữ liệu
WEIGHT_GRID = (1, 2, 3)                # lưới trọng số (1..3)^3, bỏ bộ là bội số -> 25 bộ
N_TIERS_RANGE = range(3, 11)           # số hạng k = 3..10

# ---------------------------------------------------------------- Phần A: uplift (Thịnh)
# Mô hình uplift dùng cho phần B, C: "x" = X-learner (cột uplift_x), "dr" = DR-learner (cột uplift_dr).
# Chốt X-learner ở tuần 2 (X5). Trên Dunnhumby giữ nguyên, kết quả so sánh ở data/processed/results.csv.
MODEL = "x"
UPLIFT_COL = {"x": "uplift_x", "dr": "uplift_dr"}
OUTCOME = "SPEND_PER_WEEK"   # kết quả Y: chi tiêu USD/tuần trong cửa sổ chiến dịch (REDEEMED của nhóm chứng luôn = 0)
PRE_WINDOW_DAYS = 56         # cửa sổ PRE_* của Thịnh (hh_campaign.csv)
# Chiến dịch GIẢ ĐỊNH dùng để chấm uplift cho từng hộ tại ngày ref = DAY lớn nhất + 1
SCORING_CAMPAIGN_TYPE = "TypeA"
SCORING_OTHER_ACTIVE = 0

# ---------------------------------------------------------------- Phần B: PROMETHEE trên từng hộ
PROMETHEE_CRITERIA = ["uplift", "S", "chi_phi"]
PROMETHEE_HUONG = ["max", "max", "min"]
PROMETHEE_W = [0.5, 0.25, 0.25]
# Hàm ưu tiên. Ngưỡng ghi dạng "x_std" = x lần độ lệch chuẩn của tiêu chí (tính lúc chạy), hoặc số tuyệt đối.
PROMETHEE_HAM = [
    {"loai": "linear", "q": "0.1_std", "p": "1_std"},  # uplift (USD/tuần)
    {"loai": "linear", "q": 1, "p": 5},                # S: lệch 1 điểm coi như ngang, 5 điểm (một hạng) = hơn hẳn
    {"loai": "v_shape", "p": "1_std"},                 # chi phí kỳ vọng c_i (USD)
]
ALPHA = 0.15                 # PROMETHEE III
KIEU_SIGMA = "n-1"

# ---------------------------------------------------------------- Phần C: quy hoạch tuyến tính
B_TY_LE = 0.5   # B mặc định = 50% tổng chi phí kỳ vọng nếu gửi mọi hộ có uplift > 0 (tính lúc chạy)
SENS_B_TY_LE = (0.1, 0.25, 0.5, 0.75, 1.0)
SENS_WEIGHTS = {  # kịch bản trọng số (uplift, S, chi_phi)
    "mặc định 0.5/0.25/0.25": (0.5, 0.25, 0.25),
    "bằng nhau": (1, 1, 1),
    "uplift 0.7": (0.7, 0.15, 0.15),
    "S 0.5": (0.25, 0.5, 0.25),
    "chi phí 0.5": (0.25, 0.25, 0.5),
    "chỉ uplift": (1, 0, 0),
}


# ====================================================================================================================
# TUẦN 4: RFM 6 phân khúc -> PROMETHEE II xếp hạng ưu đãi trong từng phân khúc -> quy hoạch tuyến tính
# Công thức và căn cứ: notes/tuan-4/ke-hoach-tuan-4.md. Nhãn: PAPER (có tài liệu đỡ), DATA (tính từ Dunnhumby),
# TAM (chưa đủ căn cứ, phải hiện rõ trên giao diện và trong báo cáo).
# ====================================================================================================================

# ---------------------------------------------------------------- Phân khúc
T4_SEGMENTS = {  # PAPER: Hartmann (2023), bảng 27 tổ hợp RFM -> 6 nhóm
    "Champions": "333 332 323",
    "Loyal": "331 322 321 233 232",
    "Recent": "313 312 311 223 222",
    "Needs Attention": "221 213 133 132 123",
    "At Risk": "231 212 211 131 122",
    "Inactive": "121 113 112 111",
}
T4_SEG = list(T4_SEGMENTS)
T4_MA_SANG_NHOM = {ma: ten for ten, ds in T4_SEGMENTS.items() for ma in ds.split()}
T4_PHAN_VI_R = (0.50, 0.95)  # PAPER: Hartmann (2023), phân vị của số ngày trung bình giữa hai lần mua
T4_PHAN_VI_FM = (0.33, 0.66)  # PAPER: Hartmann (2023)

# ---------------------------------------------------------------- Bộ ưu đãi (đang dùng tạm bộ 28 ưu đãi của Thịnh: TAM)
T4_LOAI_UU_DAI = {"discount": "D", "category": "C", "freeship": "F", "points": "P"}
T4_TEN_LOAI = {"D": "Giảm cả đơn", "C": "Giảm theo nhóm hàng", "P": "Nhân điểm", "F": "Miễn phí giao hàng"}
T4_LOAI_BAT = ("C", "D", "P")  # TAM: F đang tắt vì dữ liệu không có thông tin giao hàng
T4_COT_HOP_LE = "eligible_v2"  # TAM: áp trần chi phí cho mọi loại; "eligible" = cột gốc của Thịnh
T4_DIEM_PCT = 0.01             # TAM: 1 USD = 1 điểm, 1 điểm = 0,01 USD

# ---------------------------------------------------------------- Đo hiệu quả (beta) và ba tiêu chí
T4_CUA_SO = 112                # TAM: cửa sổ "gần đây" (ngày), lấy theo điều kiện trong file ưu đãi của Thịnh
T4_TY_LE_TUAN = 0.85           # TAM: sản phẩm phải bán ở ít nhất 85% số tuần
T4_X_MAX = 0.45                # TAM: bỏ các tuần giảm sâu hơn 45%
T4_NHOM_8 = ["Produce", "Meat & Seafood", "Deli & Bakery", "Drug GM & Beauty", "Beverages", "Dairy & Eggs", "Frozen",
             "Snacks & Sweets"]
T4_NHOM_9 = T4_NHOM_8 + ["Other grocery"]  # nhóm thứ 9 chỉ dùng cho ưu đãi cả đơn (D, P, F)
T4_NHOM_KHAC = "Khac"          # TAM: xăng, hoa, rượu mạnh, phí: không ước lượng, coi hiệu quả = 0
# Nhãn căn cứ của từng tiêu chí theo loại ưu đãi
T4_NHAN_G1 = {"C": "DATA", "D": "DATA+TAM", "P": "TAM", "F": "TAM"}
T4_NHAN_G2 = {"C": "DATA", "D": "DATA", "P": "TAM", "F": "TAM"}
T4_NHAN_G3 = {"C": "DATA", "D": "DATA", "P": "DATA", "F": "DATA"}

# ---------------------------------------------------------------- PROMETHEE trong từng phân khúc
T4_TIEU_CHI = ["g1_effect", "g2_cost", "g3_fit"]   # PAPER: Rajković và cộng sự (2020), f1, f2, f3
T4_HUONG = ["max", "min", "max"]
T4_TEN_TIEU_CHI = {"g1_effect": "Hiệu quả", "g2_cost": "Chi phí", "g3_fit": "Độ phù hợp"}
# PAPER: trọng số 0,330 / 0,295 / 0,135 của Rajković và cộng sự (2020). chay_promethee tự chuẩn hóa -> 0,434 / 0,388 / 0,178
T4_W = (0.330, 0.295, 0.135)
# Hàm ưu tiên: Type V (linear) cho cả 3 tiêu chí, q và p tính theo dữ liệu. PAPER: Podvezko & Podviezko (2010)
# PROMETHEE III dùng chung ALPHA và KIEU_SIGMA ở trên (TAM: chưa đối chiếu bài gốc, notes/cau-hoi-mo.md Q10)

# ---------------------------------------------------------------- Chia ngân sách
T4_NGAN_SACH = (0.25, 0.50, 0.75)  # TAM: kịch bản, tỷ lệ của chi phí khi gửi cho mọi hộ dùng được

# ---------------------------------------------------------------- Độ nhạy
T4_BUOC_TRONG_SO = 10              # lưới trọng số bước 1/10 -> 66 bộ
T4_TY_LE_TUAN_THU = (0.70, 0.50)   # đổi mốc 85% số tuần
T4_SO_LAN_LAY_MAU = 200            # lấy mẫu beta theo sai số chuẩn. PAPER: Krinsky & Robb (1986). Số lần: TAM
