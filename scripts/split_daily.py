"""Giả lập dữ liệu đến hằng ngày: tách CSV gốc thành mỗi ngày một file.

Chạy:  python scripts/split_daily.py US
Kết quả: data/daily/US/2018-05-16.csv, ...
"""
import sys
from pathlib import Path
import csv

import pandas as pd

region = sys.argv[1].upper()
output = Path("data/daily") / region
output.mkdir(parents=True, exist_ok=True)

videos = pd.read_csv(f"data/raw/{region}videos.csv")
dates = pd.to_datetime(videos["trending_date"], format="%y.%d.%m")

for day, rows in videos.groupby(dates):
    rows.to_csv(output / f"{day:%Y-%m-%d}.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)

print(f"{region}: đã tạo {dates.nunique()} file trong {output}")
