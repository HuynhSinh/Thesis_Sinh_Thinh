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
