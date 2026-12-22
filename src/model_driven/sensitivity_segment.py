"""Tuần 4, bước 6 (S6): ưu đãi hạng 1 của từng phân khúc đổi khi nào.

Chạy từ gốc repo:  python -m src.model_driven.sensitivity_segment     (sau evaluation)

Bốn phần:
  1. 66 bộ trọng số (lưới bước 0,1).
  2. Đổi cấu hình: bật F, tắt P, dùng trần theo cột gốc của Thịnh.
  3. Đổi mốc "sản phẩm bán ở ít nhất 85% số tuần" thành 70% và 50%, ước lượng lại beta.
  4. Lấy mẫu beta 200 lần từ phân phối chuẩn quanh ước lượng, độ lệch = sai số chuẩn gom cụm (cách của Krinsky & Robb,
     1986), seed 42. Chỉ tính sai số của beta, KHÔNG tính việc beta có thể bị đẩy lên do trưng bày và tờ rơi.

Đầu ra (data/processed/tuan-4/):
  sensitivity_weights.csv   mỗi dòng: bộ trọng số, phân khúc, ưu đãi hạng 1 (cùng hạng 1 thì mỗi ưu đãi một dòng)
  sensitivity_config.csv    phần 2 và 3
  sensitivity_beta.csv      phần 4, dạng dài: chi_so, segment, offer_id, gia_tri
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from src import config as C
from src.model_driven import eligibility as el
from src.model_driven import evaluation as ev
from src.model_driven import rank_by_segment as rk
from src.model_driven import segments_rfm6 as sg
from src.paths import DATA_T4, tao_thu_muc

CAU_HINH = {
    "mặc định": {},
    "bật F": dict(loai=("C", "D", "P", "F")),
    "tắt P": dict(loai=("C", "D")),
    "trần theo cột gốc": dict(cot="eligible"),
    "trần theo cột gốc, bật F": dict(cot="eligible", loai=("C", "D", "P", "F")),
}


def luoi_trong_so(m: int = C.T4_BUOC_TRONG_SO) -> list[tuple[float, float, float]]:
    """Mọi bộ (a, b, c) là bội của 1/m, tổng bằng 1. m = 10 cho 66 bộ."""
    return [(a / m, b / m, (m - a - b) / m) for a in range(m + 1) for b in range(m + 1 - a)]


def _hang_1(R: pd.DataFrame) -> pd.DataFrame:
    return R.loc[R["hang"] == 1, ["segment", "offer_id", "phi"]]


def theo_trong_so(E: pd.DataFrame, luoi=None) -> pd.DataFrame:
    rows = []
    for w in luoi or luoi_trong_so():
        d = _hang_1(rk.xep_hang_tat_ca(E, w)[0])
        rows.append(d.assign(**{f"w_{c}": v for c, v in zip(C.T4_TIEU_CHI, w)}))
    return pd.concat(rows, ignore_index=True)[[*(f"w_{c}" for c in C.T4_TIEU_CHI), "segment", "offer_id", "phi"]]


def theo_cau_hinh(E: pd.DataFrame, them: dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    """Hạng 1 theo từng cấu hình. them: {tên: bảng đánh giá khác} (phần 3, beta ước lượng lại)."""
    kq = {ten: rk.uu_dai_hang_1(rk.xep_hang_tat_ca(E, **kw)[0]) for ten, kw in CAU_HINH.items()}
    kq |= {ten: rk.uu_dai_hang_1(rk.xep_hang_tat_ca(E1)[0]) for ten, E1 in (them or {}).items()}
    goc = kq["mặc định"].set_index("segment")["offer_id"]
    rows = [d[["segment", "offer_id", "phi", "so_hang_1"]].assign(cau_hinh=ten) for ten, d in kq.items()]
    out = pd.concat(rows, ignore_index=True)
    out["doi_so_voi_mac_dinh"] = out["offer_id"] != out["segment"].map(goc)
    return out[["cau_hinh", "segment", "offer_id", "phi", "so_hang_1", "doi_so_voi_mac_dinh"]]


def theo_beta(tinh_E, beta: pd.DataFrame, so_lan: int = C.T4_SO_LAN_LAY_MAU, seed: int = C.SEED) -> pd.DataFrame:
    """tinh_E: hàm beta -> bảng đánh giá. Trả về bảng dài gồm các chỉ số:
      so_lan_hang_1            số lần ưu đãi đứng hạng 1 của phân khúc
      so_lan_duoc_cap_tien_dau số lần phân khúc có g1/g2 của hạng 1 cao nhất, tức được quy hoạch tuyến tính cấp tiền trước
      sai_so_tuong_doi_g1      độ lệch chuẩn của g1 qua các lần lấy mẫu / g1, của ưu đãi hạng 1 mặc định
    """
    goc = rk.uu_dai_hang_1(rk.xep_hang_tat_ca(tinh_E(beta))[0])[["segment", "offer_id", "g1_effect"]]
    khoa = pd.MultiIndex.from_frame(goc[["segment", "offer_id"]])
    rng, dau, nhat, g1 = np.random.default_rng(seed), [], [], []
    for _ in range(so_lan):
        E1 = tinh_E(beta.assign(beta=beta["beta"] + rng.normal(size=len(beta)) * beta["se_cum"]))
        d = rk.uu_dai_hang_1(rk.xep_hang_tat_ca(E1)[0])
        dau.append(d[["segment", "offer_id"]])
        nhat.append(d.loc[(d["g1_effect"] / d["g2_cost"]).idxmax(), "segment"])
        g1.append(E1.set_index(["segment", "offer_id"])["g1_effect"].reindex(khoa).to_numpy())
    a = pd.concat(dau).value_counts().rename("gia_tri").reset_index().assign(chi_so="so_lan_hang_1")
    b = pd.Series(nhat).value_counts().rename_axis("segment").rename("gia_tri").reset_index()
    b = b.assign(chi_so="so_lan_duoc_cap_tien_dau")
    c = goc.assign(gia_tri=np.std(g1, axis=0, ddof=1) / goc["g1_effect"].to_numpy(), chi_so="sai_so_tuong_doi_g1")
    out = pd.concat([a, b, c], ignore_index=True)
    out["thu_tu"] = out["segment"].map({s: i for i, s in enumerate(C.T4_SEG)})
    out = out.sort_values(["chi_so", "thu_tu", "gia_tri"], ascending=[True, True, False], kind="stable")
    return out.assign(so_lan_lay_mau=so_lan)[["chi_so", "segment", "offer_id", "gia_tri", "so_lan_lay_mau"]].reset_index(drop=True)


def dem_hang_1(d: pd.DataFrame) -> pd.DataFrame:
    """Từ sensitivity_weights: số bộ trọng số mà mỗi ưu đãi đứng hạng 1."""
    t = d.groupby(["segment", "offer_id"]).size().rename("so_bo").reset_index()
    t["thu_tu"] = t["segment"].map({s: i for i, s in enumerate(C.T4_SEG)})
    return t.sort_values(["thu_tu", "so_bo"], ascending=[True, False], kind="stable").drop(columns="thu_tu").reset_index(drop=True)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    tao_thu_muc()
    h, e = sg.doc_phan_khuc(), el.doc_uu_dai()
    tt = ev.doc_thay_the(ev.FILE_THAY_THE, e)
    e = ev.thay_chi_phi(e, tt)
    tx = ev.doc_giao_dich_du(h)
    E0, ty_trong, _ = ev.bang_co_so(tx, h, e)
    beta = pd.read_csv(DATA_T4 / "beta.csv", encoding="utf-8-sig")

    def tinh_E(b: pd.DataFrame) -> pd.DataFrame:
        return ev.thay_hieu_qua(ev.them_g1(E0, ty_trong, b), tt)

    E = tinh_E(beta)
    W = theo_trong_so(E)
    W.to_csv(DATA_T4 / "sensitivity_weights.csv", index=False, encoding="utf-8-sig")
    print(f"1. Số lần đứng hạng 1 trong {len(luoi_trong_so())} bộ trọng số:")
    for s, d in dem_hang_1(W).groupby("segment", sort=False):
        print(f"   {s}: " + ", ".join(f"{o} {n}" for o, n in d[["offer_id", "so_bo"]].to_numpy()))

    them = {f"sản phẩm bán ở ít nhất {t:.0%} số tuần": tinh_E(ev.do_doc_beta(tx, t)) for t in C.T4_TY_LE_TUAN_THU}
    K = theo_cau_hinh(E, them)
    K.to_csv(DATA_T4 / "sensitivity_config.csv", index=False, encoding="utf-8-sig")
    print("\n2 và 3. Hạng 1 khi đổi cấu hình:")
    print(K.pivot(index="cau_hinh", columns="segment", values="offer_id").reindex([*CAU_HINH, *them])[C.T4_SEG].to_string())

    B = theo_beta(tinh_E, beta)
    B.to_csv(DATA_T4 / "sensitivity_beta.csv", index=False, encoding="utf-8-sig")
    print(f"\n4. Lấy mẫu beta {C.T4_SO_LAN_LAY_MAU} lần (seed {C.SEED}):")
    print(B.drop(columns="so_lan_lay_mau").round(3).fillna("").to_string(index=False))
    print("Đã lưu sensitivity_weights.csv, sensitivity_config.csv, sensitivity_beta.csv")


if __name__ == "__main__":
    main()
