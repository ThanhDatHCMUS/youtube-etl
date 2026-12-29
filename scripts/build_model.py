"""Tạo lớp analytics: mỗi file trong sql/model/ thành một file Parquet cùng tên.

Chạy từ thư mục gốc dự án:  python scripts/build_model.py
"""
from pathlib import Path

import duckdb

OUTPUT_DIR = Path("data/analytics")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

duckdb.sql("""
    CREATE VIEW videos AS
    SELECT * FROM read_parquet('data/cleaned/videos/*/*.parquet', hive_partitioning=true)
""")

for sql_file in sorted(Path("scripts/sql/model").glob("*.sql")):
    lines = sql_file.read_text(encoding="utf-8").splitlines()
    query = "\n".join(l for l in lines if not l.strip().startswith("--")).strip().rstrip(";")
    if not query:
        print(f"{sql_file.stem}: chưa có SQL, bỏ qua")
        continue
    target = OUTPUT_DIR / f"{sql_file.stem}.parquet"
    duckdb.sql(f"COPY (\n{query}\n) TO '{target.as_posix()}' (FORMAT parquet)")
    rows = duckdb.sql(f"SELECT COUNT(*) FROM '{target.as_posix()}'").fetchall()[0][0]
    print(f"{sql_file.stem}: {rows} dòng")
