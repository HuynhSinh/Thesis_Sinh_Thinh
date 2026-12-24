"""Dữ liệu giả dùng chung cho các test uplift (không phải file test, pytest không tự chạy)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config as C
from src.data_driven.bang_tuan import them_cot


def du_lieu_gia(beta: dict, lech: dict | None = None, so_nhom_nho: int = 60, so_tuan: int = 93, seed: int = 0) -> pd.DataFrame:
    """Bảng tuần giả có đáp án biết trước. Trưng bày và tờ rơi VỪA đi kèm giảm giá VỪA tự làm tăng lượng mua (gây nhiễu).

    lech: {(nhóm hàng, số thứ tự phân khúc): beta của phân khúc đó lệch bao nhiêu}, để thử khac_giua_phan_khuc."""
    rng, ra, ty = np.random.default_rng(seed), [], np.array([0.33, 0.19, 0.18, 0.04, 0.16, 0.10])
    for c, b in beta.items():
        bs = b + np.array([(lech or {}).get((c, j), 0.0) for j in range(len(C.T4_SEG))])
        for k in range(so_nhom_nho):
            t = np.arange(so_tuan)
            bat = rng.random(so_tuan) < 0.35                                  # tuần có chương trình giảm giá
            x = np.where(bat, rng.uniform(0.05, 0.35, so_tuan), 0.0)
            tb = np.clip(np.where(bat, rng.uniform(0.1, 0.9, so_tuan), 0.0) + (rng.random(so_tuan) < 0.1) * 0.4, 0, 1)
            tr = np.clip(np.where(bat, rng.uniform(0.0, 0.8, so_tuan), 0.0) + (rng.random(so_tuan) < 0.1) * 0.3, 0, 1)
            nen = np.exp(rng.normal(4.5, 0.4) + 0.5 * np.sqrt(tb) + 0.3 * tr + 0.15 * np.sin(2 * np.pi * t / 52))
            pk = rng.poisson(nen[:, None] * ty * (1 - x)[:, None] ** (0.6 * bs))      # số hộ mua của từng phân khúc: 60% của phản ứng
            tien = pk * (1 - x)[:, None] ** (0.4 * bs) * rng.lognormal(1.0, 0.1, pk.shape)   # mỗi hộ mua nhiều hơn: 40% còn lại
            ds = np.maximum(tien.sum(axis=1), 1.0)
            ra.append(pd.DataFrame(dict(i=f"{c}|{k}", nhom=c, WEEK_NO=t + 9, n=np.maximum(pk.sum(axis=1), 1), ds=ds, x=x, tb=tb, tr=tr,
                                        **{ten: tien[:, j] / ds for j, ten in enumerate(C.T4U_COT_PK)})))
    return them_cot(pd.concat(ra, ignore_index=True).assign(ty_le_tuan=1.0))


def bang_gia(so_uu_dai: int = 4, seed: int = 0) -> pd.DataFrame:
    """Bảng đánh giá giả: 6 phân khúc x so_uu_dai, chi phí đợt tăng theo mức giảm."""
    rng, rows = np.random.default_rng(seed), []
    nhom = list(C.T4_NHOM_8)
    for s in C.T4_SEG:
        for j in range(so_uu_dai):
            x, c = C.T4U_MUC_GIAM[j % 2], nhom[j // 2]
            sh, k, S = rng.uniform(0.1, 0.3), rng.uniform(1.1, 1.5), rng.uniform(500, 5000)
            rows.append(dict(segment=s, offer_id=f"C{j + 1:02d}", nhom=c, x=x, ty_trong=sh, uplift=sh * (k - 1), chi_phi=sh * x * k,
                             phu_hop=rng.uniform(0.3, 1), so_ho=100, so_ho_nhan=int(rng.integers(20, 100)), chi_tieu_dot=S,
                             chi_phi_dot=S * x * k, mua_them_dot=S * (k - 1)))
    return pd.DataFrame(rows)


def bang_uplift_gia(nhom_giu, nhom_loai=("Beverages",)) -> pd.DataFrame:
    """uplift_nhom_hang giả: nhom_giu được giữ, nhom_loai trượt giả dược."""
    nhom = [*nhom_giu, *nhom_loai]
    U = pd.DataFrame({"beta": np.linspace(-1.5, -0.8, len(nhom)), "se": 0.1}, index=pd.Index(nhom, name="nhom"))
    U["t"], U["gia_duoc_t"] = U["beta"] / U["se"], [0.5 if c in nhom_giu else 2.3 for c in nhom]
    U["khac_0"], U["qua_gia_duoc"], U["giu"] = True, U.index.isin(nhom_giu), U.index.isin(nhom_giu)
    for m in (10, 20):
        for ten, b in (("", U["beta"]), ("_thap", U["beta"] + 0.196), ("_cao", U["beta"] - 0.196)):
            U[f"uplift_{m}{ten}"] = (1 - m / 100) ** b - 1
    return U
