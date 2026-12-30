"""Incremental load: nạp các file ngày chưa xử lý vào kho Parquet, có ghi log.

Chạy từ thư mục gốc dự án:
    python scripts/incremental.py        (mọi region trong data/daily)
    python scripts/incremental.py US     (chỉ US)
"""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import pandas as pd

from warehouse import load_warehouse

KEY = ["trending_date", "region", "video_id"]
DAILY_DIR = Path("data/daily")
TARGET_DIR = Path("data/incremental")
LOG_DB = "data/etl_log.duckdb"
MAX_FAILS = 3                    # lỗi đủ số lần này thì đưa vào dead_etl
TIMEOUT = timedelta(minutes=10)    # RUNNING lâu hơn thì coi như đã chết


# ---------- Bảng log ----------

def open_log():
    """Mở database log, tạo bảng nếu chưa có."""
    con = duckdb.connect(LOG_DB)
    con.execute("CREATE SEQUENCE IF NOT EXISTS log_seq")
    con.execute("""
        CREATE TABLE IF NOT EXISTS etl_log (
            log_id        INTEGER PRIMARY KEY DEFAULT nextval('log_seq'),
            region        VARCHAR NOT NULL,
            trending_date DATE NOT NULL,
            status        VARCHAR NOT NULL,   -- RUNNING, SUCCESS, FAILED
            started_at    TIMESTAMP NOT NULL,
            finished_at   TIMESTAMP,
            row_count     INTEGER,
            error_message VARCHAR
        )""")
    con.execute("""
        CREATE TABLE IF NOT EXISTS dead_etl (
            region        VARCHAR,
            trending_date DATE,
            added_at      TIMESTAMP NOT NULL,
            addressed     BOOLEAN DEFAULT FALSE,  -- TRUE: đã xử lý, khép lại
            PRIMARY KEY (region, trending_date)
        )""")
    return con


def close_stale_runs(con):
    """RUNNING quá lâu (tắt máy, bị kill) thì chuyển thành FAILED."""
    now = datetime.now()
    con.execute("""
        UPDATE etl_log
        SET status = 'FAILED', finished_at = ?, error_message = 'timeout'
        WHERE status = 'RUNNING' AND started_at < ?""", [now, now - TIMEOUT])


def move_to_dead(con):
    """File lỗi đủ MAX_FAILS lần mà chưa từng thành công thì đưa vào dead_etl."""
    con.execute("""
        INSERT INTO dead_etl (region, trending_date, added_at)
        SELECT region, trending_date, ?
        FROM etl_log
        GROUP BY region, trending_date
        HAVING COUNT(*) FILTER (WHERE status = 'FAILED') >= ?
           AND COUNT(*) FILTER (WHERE status = 'SUCCESS') = 0
        ON CONFLICT DO NOTHING""", [datetime.now(), MAX_FAILS])


def files_to_skip(con, region):
    """Ngày không cần chạy: đã SUCCESS, đang RUNNING, hoặc nằm trong dead_etl."""
    rows = con.execute("""
        WITH latest AS (
            SELECT region, trending_date, status,
                   ROW_NUMBER() OVER (PARTITION BY region, trending_date
                                      ORDER BY log_id DESC) AS rn
            FROM etl_log
        )
        SELECT trending_date FROM latest
        WHERE rn = 1 AND region = ? AND status IN ('SUCCESS', 'RUNNING')
        """,
        [region]).fetchall()
        #UNION
        #SELECT trending_date FROM dead_etl WHERE region = ?
    return {row[0].isoformat() for row in rows}


# ---------- ETL ----------

def read_new(region, day):
    """Đọc và làm sạch file của một ngày."""
    new = pd.read_csv(DAILY_DIR / region.upper() / f"{day}.csv")
    new["trending_date"] = pd.to_datetime(new["trending_date"], format="%y.%d.%m")
    # Nội dung file phải đúng với ngày ghi trên tên file
    if new.empty or not (new["trending_date"] == pd.Timestamp(day)).all():
        raise ValueError("File rỗng hoặc có dòng khác ngày với tên file")
    new["region"] = region
    return new.sort_values("views").drop_duplicates(subset=KEY, keep="last")


def upsert(old, new):
    """Gộp, trùng KEY thì lấy bản trong new."""
    return pd.concat([old, new]).drop_duplicates(subset=KEY, keep="last")


def load(region, day):
    """Upsert vào Parquet rồi vào warehouse. Trả về số dòng của file mới."""
    new = read_new(region, day)
    target = TARGET_DIR / f"region={region}" / f"month={day[:7]}" / "data.parquet"
    old = pd.read_parquet(target) if target.exists() else new.iloc[0:0]
    result = upsert(old, new)

    target.parent.mkdir(parents=True, exist_ok=True)
    # Ghi ra file tạm rồi đổi tên: chết giữa chừng không làm hỏng file cũ
    temp = target.with_suffix(".tmp")
    result.to_parquet(temp, index=False)
    os.replace(temp, target)

    # Chỉ khi warehouse nạp xong thì file mới được ghi SUCCESS
    load_warehouse(new, region)
    return len(new)


def process(con, region, day):
    """Xử lý một file và ghi log. Trả về True nếu thành công."""
    log_id = con.execute("""
        INSERT INTO etl_log (region, trending_date, status, started_at)
        VALUES (?, ?, 'RUNNING', ?) RETURNING log_id""",
        [region, day, datetime.now()]).fetchall()[0][0]
    try:
        rows = load(region, day)
    except Exception as error:
        con.execute("""
            UPDATE etl_log SET status = 'FAILED', finished_at = ?, error_message = ?
            WHERE log_id = ?""",
            [datetime.now(), f"{type(error).__name__}: {error}", log_id])
        print(f"FAILED   {region} {day}: {error}")
        return False
    con.execute("""
        UPDATE etl_log SET status = 'SUCCESS', finished_at = ?, row_count = ?
        WHERE log_id = ?""", [datetime.now(), rows, log_id])
    print(f"SUCCESS  {region} {day}: {rows} dòng")
    return True


def main():
    if len(sys.argv) > 1:
        regions = [sys.argv[1].lower()]
    else:
        regions = sorted(p.name.lower() for p in DAILY_DIR.iterdir() if p.is_dir())

    con = open_log()
    close_stale_runs(con)
    move_to_dead(con)

    done = failed = 0
    for region in regions:
        skip = files_to_skip(con, region)
        for file in sorted((DAILY_DIR / region.upper()).glob("*.csv")):
            if file.stem in skip:
                continue
            if process(con, region, file.stem):
                done += 1
            else:
                failed += 1

    move_to_dead(con)  # file vừa lỗi lần thứ 3 được đưa vào ngay
    waiting = con.execute(
        "SELECT COUNT(*) FROM dead_etl WHERE NOT addressed").fetchall()[0][0]
    con.close()

    print(f"\nThành công: {done}, lỗi: {failed}, chờ xử lý trong dead_etl: {waiting}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()