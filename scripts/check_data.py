"""Kiểm tra chất lượng dữ liệu. Mỗi câu SQL đếm số lỗi, 0 là đạt.

Chạy từ thư mục gốc dự án:  python scripts/check_data.py
"""
import sys

import duckdb

CLEANED = "read_parquet('data/cleaned/videos/*/*.parquet', hive_partitioning=true)"
FACT = "'data/analytics/fact_trending.parquet'"
VIDEO = "'data/analytics/dim_video.parquet'"
CATEGORY = "'data/analytics/dim_category.parquet'"

CHECKS = {
    "fact không trùng khóa": f"""
        SELECT COUNT(*) FROM (
            SELECT video_id, region, trending_date FROM {FACT}
            GROUP BY ALL HAVING COUNT(*) > 1)""",
    "dim_video không trùng khóa": f"""
        SELECT COUNT(*) - COUNT(DISTINCT video_id) FROM {VIDEO}""",
    "dim_category không trùng khóa": f"""
        SELECT COUNT(*) - COUNT(DISTINCT category_id) FROM {CATEGORY}""",
    "khóa của fact không rỗng": f"""
        SELECT COUNT(*) FROM {FACT}
        WHERE video_id IS NULL OR region IS NULL OR trending_date IS NULL""",
    "mọi video trong fact có ở dim_video": f"""
        SELECT COUNT(*) FROM {FACT} f
        WHERE NOT EXISTS (SELECT 1 FROM {VIDEO} v WHERE v.video_id = f.video_id)""",
    "mọi category trong dim_video có ở dim_category": f"""
        SELECT COUNT(*) FROM {VIDEO} v
        WHERE NOT EXISTS (
            SELECT 1 FROM {CATEGORY} c WHERE c.category_id = v.category_id)""",
    "số dòng fact khớp dữ liệu sạch": f"""
        SELECT ABS((SELECT COUNT(*) FROM {FACT}) - (SELECT COUNT(*) FROM {CLEANED}))""",
    "views không âm, không rỗng": f"""
        SELECT COUNT(*) FROM {FACT} WHERE views IS NULL OR views < 0""",
}


def main():
    failed = 0
    for name, sql in CHECKS.items():
        errors = duckdb.sql(sql).fetchall()[0][0]
        if errors == 0:
            print(f"ĐẠT   {name}")
        else:
            print(f"LỖI   {name}: {errors}")
            failed += 1
    if failed:
        sys.exit(f"{failed} kiểm tra không đạt")


if __name__ == "__main__":
    main()