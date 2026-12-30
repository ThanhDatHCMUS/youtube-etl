# YouTube Trending ETL

A local ETL pipeline that analyzes trending YouTube videos in Canada, Great Britain
and the United States by category and channel.

## Data flow

```mermaid
flowchart LR
    A[data/raw<br>CSV, JSON] -->|clean.py| B[data/cleaned<br>Parquet by region]
    B -->|build_model.py| C[data/analytics<br>fact, dim]
    C --> D[Power BI]
    C -.->|check_data.py| E[Data quality checks]
```

**Tech stack:** Python, pandas, PyArrow, DuckDB, SQL, Power BI.

## Dataset

[`datasnaek/youtube-new`](https://www.kaggle.com/datasets/datasnaek/youtube-new) on Kaggle,
using three regions: CA, GB, US. The data is not included in this repository.

## How to run (macOS)

1. Download the dataset and copy these six files into `data/raw/`:
   `CAvideos.csv`, `GBvideos.csv`, `USvideos.csv` and the matching `*_category_id.json` files.
2. Install and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_pipeline.py
```

To run an analysis query:

```bash
python scripts/run_sql_analytics.py sql/analytics/top_videos.sql
```

## Project structure

```
scripts/          ETL code, data checks, SQL runner
sql/model/        fact and dimension table definitions
sql/analytics/    analysis queries
data/             raw, cleaned, analytics (not committed)
```

## Pipeline steps

1. **Extract:** read the CSV files and the category lookup JSON.
2. **Transform:** parse `trending_date`, add `category_name` and `region`,
   and remove duplicates on (`video_id`, `trending_date`) within each region.
3. **Load:** write Parquet partitioned by `region`. Re-running does not duplicate data.
4. **Model:** split the data into fact and dimension tables.
5. **Validate:** check duplicate keys, null keys, orphan keys, invalid `views`
   and row count reconciliation.

## Data model

```mermaid
erDiagram
    dim_category ||--o{ dim_video : category_id
    dim_video ||--o{ fact_trending : video_id
```

| Table | Grain | Rows |
|---|---|---|
| `fact_trending` | one video, per region, per trending date | 120,522 |
| `dim_video` | one video (details from its latest trending date) | 30,318 |
| `dim_category` | one category | 17 |

## Cleaning results

| Region | Rows |
|---|---|
| CA | 40,881 |
| GB | 38,742 |
| US | 40,899 |
| **Total** | **120,522** |

## Data notes

`views` and `likes` are cumulative. A video can trend for several days,
so `views` must not be summed across dates.

## Next steps

- [ ] Finish the Power BI dashboard and add a screenshot
- [ ] Investigate corrupted `video_id` values (such as `#NAME?`)
- [ ] Move the pipeline to the cloud
