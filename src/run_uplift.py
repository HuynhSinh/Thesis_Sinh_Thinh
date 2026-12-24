"""Chạy cả luồng uplift: dữ liệu gốc Dunnhumby -> Double ML -> PROMETHEE I, II, III -> PROMETHEE V -> độ nhạy.

Chạy từ gốc repo:  python -m src.run_uplift              (bản đủ, nhiều phút: 3 mô hình học, 11 lần chia mẫu, mọi phép kiểm)
                   python -m src.run_uplift --nhanh      (1 mô hình học, 1 lần chia, ghi vào data/interim/tuan-4/nhanh/: chỉ để thử luồng)
                   python -m src.run_uplift --tu 3       (bắt đầu từ bước 3, khi đã có kết quả các bước trước)

Cần sẵn: data/raw/dunnhumby/ (có causal_data.csv), data/interim/dunnhumby_thinh/offer/ (bộ ưu đãi) và
data/processed/ho/household_segment.csv (6 phân khúc, tạo bằng python -m src.run_tuan4).
Mỗi bước chạy trong một tiến trình Python riêng, dừng ngay nếu một bước lỗi. Bước 3 gồm hai module.
"""
import argparse
import subprocess
import sys
import time

from src.paths import ROOT

BUOC = [
    (["src.data_driven.bang_tuan"], "Bảng nhóm hàng nhỏ x tuần"),
    (["src.data_driven.uplift_giam_gia"], "Double ML: uplift theo nhóm hàng"),
    (["src.model_driven.evaluation_uplift", "src.model_driven.promethee_chung"], "Ba tiêu chí, PROMETHEE I, II, III và V"),
    (["src.model_driven.do_nhay_uplift"], "Độ nhạy của ưu đãi hạng 1"),
]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tu", type=int, default=1, help=f"bắt đầu từ bước thứ mấy (1..{len(BUOC)})")
    ap.add_argument("--nhanh", action="store_true", help="bản nhanh, chỉ để thử luồng")
    a = ap.parse_args()
    t0 = time.time()
    for i, (cac_mod, mo_ta) in enumerate(BUOC, 1):
        if i < a.tu:
            continue
        for mod in cac_mod:
            lenh = [sys.executable, "-m", mod, *(["--nhanh"] if a.nhanh else [])]
            print(f"\n{'=' * 100}\n[{i}/{len(BUOC)}] {mo_ta}\n    python {' '.join(lenh[1:])}\n{'=' * 100}", flush=True)
            t = time.time()
            kq = subprocess.run(lenh, cwd=ROOT)
            if kq.returncode != 0:
                print(f"\nDỪNG: bước {i} ({mod}) lỗi, mã {kq.returncode}")
                sys.exit(kq.returncode)
            print(f"--> xong sau {time.time() - t:.0f} giây", flush=True)
    print(f"\nHoàn tất luồng uplift{' (bản nhanh)' if a.nhanh else ''} sau {time.time() - t0:.0f} giây.")


if __name__ == "__main__":
    main()
