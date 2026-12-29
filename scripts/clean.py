"""ETL bước 1: đọc dữ liệu YouTube trending, làm sạch, lưu Parquet theo region.

Chạy từ thư mục gốc của dự án:  python scripts/clean.py
"""
import json

import pandas as pd

REGIONS = ["CA", "GB", "US"]
RAW_DIR = "data/raw"
OUTPUT_DIR = "data/cleaned/videos"


def extract(region):
    """Đọc file CSV và bảng tên danh mục (JSON) của một region."""
    videos = pd.read_csv(f"{RAW_DIR}/{region}videos.csv")
    with open(f"{RAW_DIR}/{region}_category_id.json", encoding="utf-8") as f:
        items = json.load(f)["items"]
    names = {int(i["id"]): i["snippet"]["title"] for i in items}
    return videos, names


def transform(videos, names, region):
    """Chuẩn hóa ngày, thêm tên danh mục và region, bỏ dòng trùng."""
    # Ngày gốc có dạng năm.ngày.tháng, ví dụ 17.14.11
    videos["trending_date"] = pd.to_datetime(videos["trending_date"], format="%y.%d.%m")
    videos["category_name"] = videos["category_id"].map(names).fillna("Unknown")
    videos["region"] = region.lower()
    return videos.sort_values("views", ascending=False).drop_duplicates(subset=["video_id", "trending_date"])

def load(frames):
    """Ghi Parquet, phân vùng theo region. Chạy lại không bị nhân đôi dữ liệu."""
    result = pd.concat(frames, ignore_index=True)
    result.to_parquet(OUTPUT_DIR, partition_cols=["region"], index=False,
                      existing_data_behavior="delete_matching")
    return len(result)


def main():
    frames = []
    for region in REGIONS:
        videos, names = extract(region)
        videos = transform(videos, names, region)
        frames.append(videos)
        print(region, len(videos), "rows")
    print("Total:", load(frames))


if __name__ == "__main__":
    main()
