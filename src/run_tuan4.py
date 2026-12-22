"""Chạy lại toàn bộ luồng tuần 4 từ dữ liệu gốc Dunnhumby đến bảng chia ngân sách và độ nhạy, theo thứ tự.

Chạy từ gốc repo:  python -m src.run_tuan4            (khoảng 1 phút)
                   python -m src.run_tuan4 --tu 4     (bắt đầu từ bước 4, khi đã có kết quả các bước trước)

Cần sẵn: data/raw/dunnhumby/ (8 CSV gốc), data/interim/dunnhumby_thinh/offer/ (bộ ưu đãi) và, để chọn từng hộ,
data/processed/ho/hh_uplift.csv (uplift tuần 3, tạo bằng python -m src.run_all).
Mỗi bước chạy trong một tiến trình Python riêng, dừng ngay nếu một bước lỗi.
"""
import argparse
import subprocess
import sys
import time

from src.paths import ROOT

BUOC = [
    ("src.model_driven.segments_rfm6", "6 phân khúc RFM"),
    ("src.model_driven.eligibility", "Đọc, kiểm tra bộ ưu đãi và áp trần"),
    ("src.model_driven.evaluation", "Ba tiêu chí cho từng cặp phân khúc x ưu đãi"),
    ("src.model_driven.rank_by_segment", "PROMETHEE I, II, III trong từng phân khúc"),
    ("src.model_driven.allocate_lp", "Quy hoạch tuyến tính chia ngân sách"),
    ("src.model_driven.sensitivity_segment", "Độ nhạy của ưu đãi hạng 1"),
]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tu", type=int, default=1, help=f"bắt đầu từ bước thứ mấy (1..{len(BUOC)})")
    a = ap.parse_args()
    t0 = time.time()
    for i, (mod, mo_ta) in enumerate(BUOC, 1):
        if i < a.tu:
            continue
        print(f"\n{'=' * 100}\n[{i}/{len(BUOC)}] {mo_ta}\n    python -m {mod}\n{'=' * 100}", flush=True)
        t = time.time()
        kq = subprocess.run([sys.executable, "-m", mod], cwd=ROOT)
        if kq.returncode != 0:
            print(f"\nDỪNG: bước {i} ({mod}) lỗi, mã {kq.returncode}")
            sys.exit(kq.returncode)
        print(f"--> xong sau {time.time() - t:.0f} giây", flush=True)
    print(f"\nHoàn tất luồng tuần 4 sau {time.time() - t0:.0f} giây.")


if __name__ == "__main__":
    main()
