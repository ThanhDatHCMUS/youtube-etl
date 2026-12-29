"""Chạy toàn bộ pipeline: làm sạch -> dựng model -> kiểm tra dữ liệu.

Chạy từ thư mục gốc dự án:  python scripts/run_pipeline.py
"""
import subprocess
import sys
import time

STEPS = ["scripts/clean.py", "scripts/build_model.py", "scripts/check_data.py"]


def main():
    for script in STEPS:
        print(f"\n>>> {script}", flush=True)
        start = time.time()
        try:
            # sys.executable: dùng đúng Python của .venv
            # check=True: script lỗi thì dừng, không chạy bước sau
            subprocess.run([sys.executable, script], check=True)
        except subprocess.CalledProcessError:
            sys.exit(f"\nPIPELINE THẤT BẠI ở bước {script}")
        print(f"Xong sau {time.time() - start:.1f} giây")
    print("\nPIPELINE THÀNH CÔNG")


if __name__ == "__main__":
    main()