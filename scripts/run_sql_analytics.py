"""Chạy một file SQL trên dữ liệu đã làm sạch.

Cách dùng (từ thư mục gốc dự án):  python scripts/run_sql_analytics.py sql/top_videos.sql
"""
import sys

from pathlib import Path

import duckdb

if len(sys.argv) != 2:
    sys.exit("Cách dùng: python scripts/run_sql_analytics.py <đường dẫn file .sql>")

duckdb.sql("""
    CREATE VIEW videos AS
    SELECT * FROM read_parquet('data/cleaned/videos/*/*.parquet', hive_partitioning=true)
""")

# Mỗi file trong data/analytics thành một bảng cùng tên
for file in Path("data/analytics").glob("*.parquet"):
    duckdb.sql(f"CREATE VIEW {file.stem} AS SELECT * FROM '{file.as_posix()}'")

with open(sys.argv[1], encoding="utf-8") as f:
    query = f.read()

duckdb.sql(query).show(max_rows=50, max_width=200)