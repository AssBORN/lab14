# task_08_duckdb — Аналитические SQL-запросы через DuckDB

## Описание

Скрипт для выполнения аналитических SQL-запросов к Parquet-файлу через `duckdb` и сравнения производительности с `polars`.

- **Прямой SQL-запрос** к `reviews_cleaned.parquet` через DuckDB
- **Сложный запрос:**
  ```sql
  SELECT marketplace, sku,
         AVG(rating), COUNT(*), SUM(likes), MAX(rating), MIN(rating)
  FROM 'reviews_cleaned.parquet'
  WHERE rating < 3 OR rating > 4
  GROUP BY marketplace, sku
  ORDER BY avg_rating DESC
  ```
- Замер времени выполнения **аналогичного запроса** в Polars и DuckDB с помощью `time.perf_counter()`
- Вывод сравнения скорости в консоль

## Запуск

```bash
cd task_08_duckdb
python analyze_duckdb.py
```

**Важно:** предварительно выполнить `task_07_parquet` для генерации Parquet-файла.

## Требования

```bash
pip install polars duckdb
```
