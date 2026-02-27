# NYC Taxi → DuckDB (dlt REST API)

This project loads paginated NYC taxi trip records from the Zoomcamp REST API into a local DuckDB database using [`dlt`](https://dlthub.com/).

## What it loads

- **API base URL**: `https://us-central1-dlthub-analytics.cloudfunctions.net/data_engineering_zoomcamp_api`
- **Format**: JSON array (one page per request)
- **Page size**: 1,000 records per page
- **Pagination**: `?page=1,2,3,...` and **stops when an empty page is returned**

## Output

- **Destination**: DuckDB
- **Database file**: `taxi_pipeline.duckdb` (ignored by git via `*.duckdb`)
- **Pipeline name**: `taxi_pipeline`
- **Dataset name**: `taxi_data`
- **Main table**: `nyc_taxi`

## Prerequisites

- Python 3.10+ (recommended)

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
python taxi_pipeline.py
```

On success, `dlt` will extract, normalize, and load the data into DuckDB.

## Explore the data (optional)

If you have DuckDB installed:

```bash
duckdb taxi_pipeline.duckdb
```

Then in the DuckDB prompt:

```sql
SHOW TABLES;
SELECT COUNT(*) FROM nyc_taxi;
SELECT * FROM nyc_taxi LIMIT 5;
```

## Notes

- This API payload does **not** include a stable unique id, so the resource uses **`write_disposition="replace"`** to keep runs idempotent.
- Secrets are not required for this API. If you add any credentials later, keep them in `.dlt/secrets.toml` (already git-ignored).

