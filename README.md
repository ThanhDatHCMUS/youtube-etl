# YouTube Trending ETL
 
Pipeline ETL chạy local, phân tích video YouTube trending ở Canada, Anh và Mỹ
theo danh mục và kênh.
 
## Luồng dữ liệu
 
```mermaid
flowchart LR
    A[data/raw<br>CSV, JSON] -->|clean.py| B[data/cleaned<br>Parquet theo region]
    B -->|build_model.py| C[data/analytics<br>fact, dim]
    C --> D[Power BI]
    C -.->|check_data.py| E[Kiểm tra chất lượng]
```
 
**Công nghệ:** Python, pandas, PyArrow, DuckDB, SQL, Power BI.
 
## Dữ liệu
 
Kaggle [`datasnaek/youtube-new`](https://www.kaggle.com/datasets/datasnaek/youtube-new),
dùng 3 region CA, GB, US. Dữ liệu không nằm trong repo.
 
## Cách chạy (macOS)
 
1. Tải dữ liệu, chép 6 file vào `data/raw/`:
   `CAvideos.csv`, `GBvideos.csv`, `USvideos.csv` và 3 file `*_category_id.json` tương ứng.
2. Cài đặt và chạy:
 
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_pipeline.py
```
 
Chạy một câu phân tích:
 
```bash
python scripts/run_sql_analytics.py sql/analytics/top_videos.sql
```
 
## Cấu trúc thư mục
 
```
scripts/          code ETL, kiểm tra dữ liệu, chạy SQL
sql/model/        định nghĩa bảng fact và dimension
sql/analytics/    câu truy vấn phân tích
data/             raw, cleaned, analytics (không đưa lên Git)
```
 
## Các bước xử lý
 
1. **Extract:** đọc CSV và bảng danh mục JSON.
2. **Transform:** đổi `trending_date` sang kiểu ngày, thêm `category_name` và `region`,
   bỏ dòng trùng theo (`video_id`, `trending_date`) trong từng region.
3. **Load:** ghi Parquet, phân vùng theo `region`. Chạy lại không nhân đôi dữ liệu.
4. **Model:** tách thành bảng fact và dimension.
5. **Kiểm tra:** khóa trùng, khóa rỗng, khóa mồ côi, `views` không hợp lệ, đối soát số dòng.
 
## Mô hình dữ liệu
 
```mermaid
erDiagram
    dim_category ||--o{ dim_video : category_id
    dim_video ||--o{ fact_trending : video_id
```
 
| Bảng | Một dòng là | Số dòng |
|---|---|---|
| `fact_trending` | một video, một nước, một ngày trending | 120.522 |
| `dim_video` | một video (thông tin ở lần trending mới nhất) | 30.318 |
| `dim_category` | một danh mục | 17 |
 
## Kết quả làm sạch
 
| Region | Số dòng |
|---|---|
| CA | 40.881 |
| GB | 38.742 |
| US | 40.899 |
| **Tổng** | **120.522** |
 
## Lưu ý về dữ liệu
 
`views`, `likes` là số cộng dồn. Một video có thể trending nhiều ngày,
nên không được SUM `views` qua các ngày.
 
## Việc tiếp theo
 
- [ ] Hoàn thiện dashboard Power BI và thêm ảnh chụp
- [ ] Kiểm tra `video_id` bị hỏng (dạng `#NAME?`)
- [ ] Đưa pipeline lên cloud
 
