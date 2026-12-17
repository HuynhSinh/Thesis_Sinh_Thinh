"""Cấu hình chung cho phần B (PROMETHEE) và C (phân bổ) của Sinh.

Các giá trị mặc định ở đây có thể ghi đè bằng tham số dòng lệnh của từng script.
"""

SEED = 42

# Mô hình uplift dùng cho phần B, C: "x" = X-learner (cột uplift_x), "dr" = DR-learner (cột uplift_dr).
# Chốt X-learner theo quy tắc của Bước 4: KTC 95% của Qini(DR) - Qini(X) = [-0.00111; +0.00028]
# chứa 0, nên không có bằng chứng DR tốt hơn -> giữ X-learner (Qini điểm cao hơn).
MODEL = "x"
UPLIFT_COL = {"x": "uplift_x", "dr": "uplift_dr"}

# Bước 5: hệ số hiệu quả của gói ưu đãi k = (chi phí / CHI_PHI_CHUAN) ** GAMMA  (GIẢ ĐỊNH)
CHI_PHI_CHUAN = 10_000  # đồng; gói Chuẩn ứng với treatment thật trong X5 (k = 1)
GAMMA = 0.5
