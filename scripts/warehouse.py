"""Nạp dữ liệu của một file ngày vào warehouse (DuckDB): dim trước, fact sau."""
import json

import duckdb

WAREHOUSE_DB = "data/warehouse.duckdb"


def create_tables(con):
    # Không khai báo FOREIGN KEY: DuckDB còn hạn chế khi update bảng được tham chiếu
    con.execute("""
        CREATE TABLE IF NOT EXISTS dim_category (
            category_id   INTEGER PRIMARY KEY,
            category_name VARCHAR
        )""")
    con.execute("""
        CREATE TABLE IF NOT EXISTS dim_video (
            video_id           VARCHAR PRIMARY KEY,
            title              VARCHAR,
            channel_title      VARCHAR,
            category_id        INTEGER,
            publish_time       TIMESTAMP,
            last_trending_date DATE
        )""")
    con.execute("""
        CREATE TABLE IF NOT EXISTS fact_trending (
            video_id      VARCHAR,
            region        VARCHAR,
            trending_date DATE,
            views         BIGINT,
            likes         BIGINT,
            dislikes      BIGINT,
            comment_count BIGINT,
            PRIMARY KEY (video_id, region, trending_date)
        )""")


def category_names(region):
    with open(f"data/raw/{region.upper()}_category_id.json", encoding="utf-8") as f:
        return {int(i["id"]): i["snippet"]["title"] for i in json.load(f)["items"]}


def load_warehouse(new, region):
    """Upsert ba bảng trong MỘT transaction: được cả, hoặc không gì cả."""
    batch = new.copy()
    batch["category_name"] = batch["category_id"].map(category_names(region)).fillna("Unknown")

    con = duckdb.connect(WAREHOUSE_DB)
    try:
        create_tables(con)
        con.register("batch", batch)
        con.execute("BEGIN TRANSACTION")

        con.execute("""
            INSERT INTO dim_category
            SELECT category_id, MAX(category_name) FROM batch GROUP BY category_id
            ON CONFLICT (category_id) DO UPDATE SET
                category_name = excluded.category_name""")

        con.execute("""
            INSERT INTO dim_video
            SELECT video_id, title, channel_title, category_id,
                   CAST(publish_time AS TIMESTAMP), CAST(trending_date AS DATE)
            FROM batch
            ON CONFLICT (video_id) DO UPDATE SET
                title = excluded.title,
                channel_title = excluded.channel_title,
                category_id = excluded.category_id,
                publish_time = excluded.publish_time,
                last_trending_date = excluded.last_trending_date
            WHERE excluded.last_trending_date >= dim_video.last_trending_date""")

        con.execute("""
            INSERT INTO fact_trending
            SELECT video_id, region, CAST(trending_date AS DATE),
                   views, likes, dislikes, comment_count
            FROM batch
            ON CONFLICT (video_id, region, trending_date) DO UPDATE SET
                views = excluded.views,
                likes = excluded.likes,
                dislikes = excluded.dislikes,
                comment_count = excluded.comment_count""")

        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    finally:
        con.close()