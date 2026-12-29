"""Chạy một file SQL trên dữ liệu đã làm sạch.

Cách dùng (từ thư mục gốc dự án):  python scripts/run_sql_cleaned.py sql/top_videos.sql
"""
import sys

import duckdb

if len(sys.argv) != 2:
    sys.exit("Cách dùng: python scripts/run_sql_cleaned.py <đường dẫn file .sql>")

duckdb.sql("""
    CREATE VIEW videos AS
    SELECT * FROM read_parquet('data/cleaned/videos/*/*.parquet', hive_partitioning=true)
""")

with open(sys.argv[1], encoding="utf-8") as f:
    query = f.read()

duckdb.sql(query).show(max_rows=50, max_width=200)