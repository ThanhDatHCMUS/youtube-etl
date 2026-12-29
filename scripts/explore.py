"""Khám phá dữ liệu thô. Chỉ đọc, không sửa file nào.

Chạy từ thư mục gốc dự án:  python scripts/explore.py        (mặc định US)
                            python scripts/explore.py CA
"""
import json
import sys

import pandas as pd

region = sys.argv[1].upper() if len(sys.argv) > 1 else "US"
df = pd.read_csv(f"data/raw/{region}videos.csv")


def title(text):
    print(f"\n===== {text} =====")


title("1. Kích thước (số dòng, số cột)")
print(df.shape)

title("2. Kiểu dữ liệu từng cột")
print(df.dtypes)

title("3. Một dòng mẫu")
print(df.iloc[0])

title("4. Số ô bị thiếu")
print(df.isna().sum())

title("5. Trùng lặp")
print("Dòng giống hệt nhau:", df.duplicated().sum())
print("Trùng video_id + trending_date:", df.duplicated(["video_id", "trending_date"]).sum())
print("Số video khác nhau:", df["video_id"].nunique())

title("6. Thống kê các cột số")
print(df[["views", "likes", "dislikes", "comment_count"]].describe().round(0).to_string())

title("7. Một video trending nhiều ngày")
top_id = df["video_id"].value_counts().index[0]
print(df.loc[df["video_id"] == top_id, ["video_id", "trending_date", "views"]].head(10).to_string(index=False))

title("8. Danh mục (từ file JSON)")
with open(f"data/raw/{region}_category_id.json", encoding="utf-8") as f:
    names = {int(i["id"]): i["snippet"]["title"] for i in json.load(f)["items"]}
counts = df["category_id"].value_counts()
for category_id, rows in counts.items():
    print(f"{category_id:>3}  {names.get(category_id, 'Unknown'):<25} {rows} dòng")