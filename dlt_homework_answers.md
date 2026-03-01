# Workshop 1: Ingestion with dlt — Homework Answers

## Data Source
- **API**: NYC Yellow Taxi trip data
- **Base URL**: `https://us-central1-dlthub-analytics.cloudfunctions.net/data_engineering_zoomcamp_api`
- **Records loaded**: 10,000 (paginated, 1,000 records per page)
- **Destination**: DuckDB

## Question 1: What is the start date and end date of the dataset?

**Answer: 2009-06-01 to 2009-07-01**

```sql
SELECT MIN(trip_pickup_date_time), MAX(trip_pickup_date_time) 
FROM taxi_data.nyc_taxi
```

Result:
```
min(trip_pickup_date_time)     max(trip_pickup_date_time)
2009-06-01 14:33:00+03:00      2009-07-01 02:58:00+03:00
```

## Question 2: What proportion of trips are paid with credit card?

**Answer: 26.66%**

```sql
SELECT ROUND(COUNT(*) FILTER (WHERE payment_type='Credit') * 100.0 / COUNT(*), 2) AS credit_card_pct 
FROM taxi_data.nyc_taxi
```

Result:
```
credit_card_pct
26.66
```

## Question 3: What is the total amount of money generated in tips?

**Answer: $6,063.41**

```sql
SELECT ROUND(SUM(tip_amt), 2) AS total_tips 
FROM taxi_data.nyc_taxi
```

Result:
```
total_tips
6063.41
```
