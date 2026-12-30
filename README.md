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

Two load paths: a **full rebuild** (below) and an **incremental load** into a DuckDB warehouse.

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
scripts/          ETL code, incremental load, data checks, SQL runner
sql/model/        fact and dimension table definitions
sql/analytics/    analysis queries
data/             raw, cleaned, analytics, daily, incremental, warehouse, run log (not committed)
```

## Pipeline steps

1. **Extract:** read the CSV files and the category lookup JSON.
2. **Transform:** parse `trending_date`, add `category_name` and `region`,
   and remove duplicates on (`video_id`, `trending_date`) within each region.
3. **Load:** write Parquet partitioned by `region`. Re-running does not duplicate data.
4. **Model:** split the data into fact and dimension tables.
5. **Validate:** check duplicate keys, null keys, orphan keys, invalid `views`
   and row count reconciliation.

## Incremental load into a DuckDB warehouse

A second path loads one file per day, without rebuilding everything.

```bash
python scripts/split_daily.py US      # simulate daily files (repeat for CA, GB)
python scripts/incremental.py         # load every file not yet processed
```

```mermaid
flowchart LR
    A[data/daily<br>one CSV per day] --> B[incremental.py<br>read and clean]
    B --> C[upsert Parquet<br>data/incremental]
    C --> D[warehouse.py<br>upsert the same batch]
    D --> W[(warehouse.duckdb<br>fact, dim)]
    B -.-> L[(etl_log<br>dead_etl)]
```

A file is marked `SUCCESS` only after both writes finish.

**Warehouse rules**

- Load order: `dim_category`, `dim_video`, `fact_trending`, in one transaction.
- `dim_video` is SCD Type 1: it is updated only when the incoming `trending_date`
  is the same as or newer than the stored one, so late files do not overwrite newer details.
- All tables are upserted on their primary key, so re-running a file does not duplicate rows.

**Operations**

- **Run log:** each run is recorded as `RUNNING`, then `SUCCESS` or `FAILED`.
  A run still `RUNNING` after 10 minutes is marked `FAILED`.
- **Dead letter table:** a file that fails 3 times without succeeding is skipped.
  Delete its row from `dead_etl` to retry it.
- **Safe writes:** Parquet is written to a temporary file, then renamed over the old one.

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
- [ ] Connect Power BI to the warehouse (it currently reads `data/analytics`)
- [ ] Run data quality checks against the warehouse
- [ ] Investigate corrupted `video_id` values (such as `#NAME?`)
- [ ] Move the pipeline to the cloud
