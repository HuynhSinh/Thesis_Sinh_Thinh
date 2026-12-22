"""Tuần 4, bước 2 (S3): đọc và kiểm tra bộ ưu đãi, áp trần chi phí cho mọi loại.

Chạy từ gốc repo:  python -m src.model_driven.eligibility

Đầu vào (đang dùng tạm bộ 28 ưu đãi của Thịnh, nhãn TAM): data/interim/dunnhumby_thinh/offer/
  offers.csv              mỗi dòng một ưu đãi
  offer_eligibility.csv   mỗi dòng một cặp (phân khúc, ưu đãi): trần chi phí, chi phí, hợp lệ hay không
Đổi sang bộ khác: thay hai file CSV này, giữ nguyên tên cột. Không cần sửa code.

Đầu ra: data/interim/tuan-4/eligibility_v2.csv (đã ignore vì gần như là file của Thịnh), thêm các cột:
  loai          D, C, F, P lấy từ offer_type (không đoán từ mã ưu đãi)
  min_basket    đơn tối thiểu, để trống thì coi là 0
  vuot_tran     chi phí > trần của phân khúc
  eligible_v2   = eligible và không vượt trần (áp cho MỌI loại; cột gốc chỉ áp cho D và C)
  x             mức giảm quy đổi: D, C = discount_pct; P = (số lần điểm - 1) x 1%; F = cost_pct_of_basket
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src import config as C
from src.paths import DATA_T4_TAM, DATA_THINH, tao_thu_muc

THU_MUC_UU_DAI = DATA_THINH / "offer"
SAI_SO = 1e-9
COT_UU_DAI = ["offer_id", "offer_name", "offer_type", "category", "discount_pct", "min_basket_usd", "points_multiplier"]
COT_HOP_LE = ["segment", "cap_pct", "offer_id", "cost_pct_of_basket", "eligible"]


def _doc(p: Path, cot: list[str], loi: list[str]) -> pd.DataFrame | None:
    if not p.exists():
        raise FileNotFoundError(f"Không thấy file ưu đãi {p}")
    d = pd.read_csv(p, encoding="utf-8-sig")
    thieu = [c for c in cot if c not in d.columns]
    if thieu:
        loi.append(f"{p.name}: thiếu cột {', '.join(thieu)}")
        return None
    return d


def _bao(loi: list[str], ten_file: str, d: pd.DataFrame, sai: pd.Series, cot: str, ly_do: str) -> None:
    """Ghi lỗi kèm số dòng trong file CSV (dòng 1 là tiêu đề)."""
    sai = sai.fillna(True).to_numpy(dtype=bool)
    if sai.any():
        dong = (np.flatnonzero(sai) + 2).tolist()
        gia_tri = d.loc[sai, cot].astype(str).unique().tolist()[:5]
        loi.append(f"{ten_file}: cột {cot} {ly_do}, dòng {', '.join(map(str, dong[:10]))}"
                   f"{'...' if len(dong) > 10 else ''} (giá trị: {', '.join(gia_tri)})")


def _so(d: pd.DataFrame, cot: str) -> pd.Series:
    return pd.to_numeric(d[cot], errors="coerce")


def kiem_tra(o: pd.DataFrame, e: pd.DataFrame, f1="offers.csv", f2="offer_eligibility.csv") -> list[str]:
    """Danh sách lỗi trong hai bảng (rỗng nếu đạt)."""
    loi: list[str] = []
    _bao(loi, f1, o, o["offer_id"].isna(), "offer_id", "bị trống")
    _bao(loi, f1, o, o["offer_id"].duplicated(keep=False), "offer_id", "bị trùng")
    _bao(loi, f1, o, ~o["offer_type"].isin(C.T4_LOAI_UU_DAI), "offer_type",
         f"có loại lạ (chỉ nhận {', '.join(C.T4_LOAI_UU_DAI)})")
    loai = o["offer_type"].map(C.T4_LOAI_UU_DAI)
    _bao(loi, f1, o, (loai == "C") & ~o["category"].isin(C.T4_NHOM_8), "category",
         f"có nhóm hàng lạ (chỉ nhận {', '.join(C.T4_NHOM_8)})")
    _bao(loi, f1, o, loai.isin(["D", "C"]) & ~_so(o, "discount_pct").between(0, 100, inclusive="right"), "discount_pct",
         "phải là số trong khoảng (0, 100]")
    _bao(loi, f1, o, (loai == "P") & ~(_so(o, "points_multiplier") > 1), "points_multiplier", "phải là số lớn hơn 1")
    _bao(loi, f1, o, o["min_basket_usd"].notna() & ~(_so(o, "min_basket_usd") >= 0), "min_basket_usd", "phải là số không âm")

    _bao(loi, f2, e, ~e["segment"].isin(C.T4_SEG), "segment", f"có phân khúc lạ (chỉ nhận {', '.join(C.T4_SEG)})")
    _bao(loi, f2, e, ~e["offer_id"].isin(o["offer_id"]), "offer_id", f"không có trong {f1}")
    _bao(loi, f2, e, e.duplicated(["segment", "offer_id"], keep=False), "offer_id", "bị trùng cặp (segment, offer_id)")
    _bao(loi, f2, e, ~e["eligible"].isin([0, 1]), "eligible", "phải là 0 hoặc 1")
    _bao(loi, f2, e, ~(_so(e, "cost_pct_of_basket") > 0), "cost_pct_of_basket", "phải là số dương (tỷ lệ, 0.05 = 5%)")
    _bao(loi, f2, e, ~(_so(e, "cap_pct") >= 0), "cap_pct", "phải là số không âm (%)")
    co = set(zip(e["segment"], e["offer_id"]))
    thieu = [f"{s} {i}" for s in C.T4_SEG for i in o["offer_id"].dropna().unique() if (s, i) not in co]
    if thieu:
        loi.append(f"{f2}: thiếu {len(thieu)} cặp (segment, offer_id): {', '.join(thieu[:10])}{'...' if len(thieu) > 10 else ''}")
    return loi


def ap_tran(e: pd.DataFrame) -> pd.DataFrame:
    """Thêm vuot_tran và eligible_v2. Chi phí đúng bằng trần thì vẫn được."""
    vuot = e["cost_pct_of_basket"] * 100 > e["cap_pct"] + SAI_SO
    return e.assign(vuot_tran=vuot, eligible_v2=((e["eligible"] == 1) & ~vuot).astype(int))


def doc_uu_dai(thu_muc: Path = THU_MUC_UU_DAI) -> pd.DataFrame:
    """Mỗi dòng một cặp (phân khúc, ưu đãi), đã kiểm tra và thêm các cột ở đầu file. Sai thì ValueError liệt kê mọi lỗi."""
    loi: list[str] = []
    o = _doc(Path(thu_muc) / "offers.csv", COT_UU_DAI, loi)
    e = _doc(Path(thu_muc) / "offer_eligibility.csv", COT_HOP_LE, loi)
    if o is not None and e is not None:
        loi += kiem_tra(o, e)
    if loi:
        raise ValueError("Bộ ưu đãi chưa đúng định dạng:\n- " + "\n- ".join(loi))
    e = e.drop(columns=[c for c in COT_UU_DAI[1:] if c in e.columns])  # tên và loại lấy từ offers.csv
    e = e.merge(o[COT_UU_DAI], on="offer_id", validate="many_to_one")
    e["loai"] = e["offer_type"].map(C.T4_LOAI_UU_DAI)
    e["min_basket"] = e["min_basket_usd"].fillna(0.0)
    e = ap_tran(e)
    e["x"] = np.select([e["loai"].isin(["D", "C"]), e["loai"] == "P"],
                       [e["discount_pct"] / 100, (e["points_multiplier"] - 1) * C.T4_DIEM_PCT], e["cost_pct_of_basket"])
    return e


def o_vuot_tran(e: pd.DataFrame) -> list[str]:
    """Các ô cột gốc ghi hợp lệ nhưng chi phí vượt trần."""
    return [f"{a} {b}" for a, b in e.loc[e["vuot_tran"] & (e["eligible"] == 1), ["segment", "offer_id"]].to_numpy()]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    tao_thu_muc()
    e = doc_uu_dai()
    e.to_csv(DATA_T4_TAM / "eligibility_v2.csv", index=False, encoding="utf-8-sig")
    o = o_vuot_tran(e)
    print(f"{e['offer_id'].nunique()} ưu đãi x {e['segment'].nunique()} phân khúc = {len(e)} dòng")
    print(f"{len(o)} ô vượt trần nhưng cột gốc ghi hợp lệ: {', '.join(o)}")
    bat = e[e["loai"].isin(C.T4_LOAI_BAT)]
    print(f"Số ưu đãi hợp lệ, đang bật loại {', '.join(C.T4_LOAI_BAT)}:")
    print(bat.groupby("segment")[["eligible", "eligible_v2"]].sum().reindex(C.T4_SEG).to_string())
    print("Đã lưu data/interim/tuan-4/eligibility_v2.csv (local)")


if __name__ == "__main__":
    main()
