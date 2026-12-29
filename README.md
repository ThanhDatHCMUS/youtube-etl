# YouTube Trending ETL (chạy local)

## Mục tiêu
Xây pipeline ETL phân tích video YouTube trending theo quốc gia và danh mục.

## Dữ liệu
Kaggle `datasnaek/youtube-new`, dùng 3 region: CA, GB, US.

## Cấu trúc thư mục
    data/raw/        file CSV và JSON gốc (không sửa)
    data/cleaned/    Parquet, phân vùng theo region
    scripts/         code ETL

## Cách chạy (macOS)
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python scripts/clean.py

## Các bước xử lý
1. Extract: đọc CSV và bảng danh mục JSON.
2. Transform: đổi `trending_date` sang kiểu ngày, thêm `category_name` và `region`,
   bỏ dòng trùng theo (`video_id`, `trending_date`) trong từng region.
3. Load: ghi Parquet, phân vùng theo `region`.

## Lưu ý về dữ liệu
`views`, `likes` là số cộng dồn. Một video có thể trending nhiều ngày,
nên không được SUM `views` qua các ngày.

## Kết quả
(Điền số dòng sau khi chạy.)

## Việc tiếp theo
- [ ] Truy vấn phân tích bằng DuckDB
- [ ] Bảng fact/dimension
- [ ] Dashboard bằng Streamlit