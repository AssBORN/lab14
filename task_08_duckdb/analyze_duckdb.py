import polars as pl
import duckdb
import time
import sys
import os
import logging

sys.stdout.reconfigure(encoding='utf-8')

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


def main():
    parquet_path = os.path.join("..", "task_07_parquet", "reviews_cleaned.parquet")
    if not os.path.exists(parquet_path):
        log.error("Parquet-файл не найден: %s", parquet_path)
        log.info("Сначала запустите task_07_parquet")
        sys.exit(1)

    print("=" * 80)
    print("АНАЛИТИЧЕСКИЕ SQL-ЗАПРОСЫ ЧЕРЕЗ DuckDB")
    print("=" * 80)

    complex_sql = """
    SELECT
        marketplace,
        sku,
        AVG(rating) AS avg_rating,
        COUNT(*) AS review_count,
        SUM(likes) AS total_likes,
        MAX(rating) AS max_rating,
        MIN(rating) AS min_rating
    FROM '{}'
    WHERE rating < 3 OR rating > 4
    GROUP BY marketplace, sku
    ORDER BY avg_rating DESC
    """.format(parquet_path)

    print("\n--- СЛОЖНЫЙ SQL-ЗАПРОС ---")
    print(complex_sql)

    log.info("Выполнение запроса через DuckDB...")
    duckdb_start = time.perf_counter()
    duckdb_result = duckdb.sql(complex_sql).df()
    duckdb_end = time.perf_counter()
    duckdb_time = duckdb_end - duckdb_start
    log.info("DuckDB выполнил запрос за {:.6f} секунд".format(duckdb_time))

    print("\n" + "=" * 80)
    print("РЕЗУЛЬТАТ ЗАПРОСА (DuckDB):")
    print("=" * 80)
    print(duckdb_result.to_string(index=False))

    log.info("Выполнение того же запроса через Polars...")
    polars_start = time.perf_counter()

    df = pl.read_parquet(parquet_path)
    polars_result = df.filter(
        (pl.col("rating") < 3) | (pl.col("rating") > 4)
    ).group_by(["marketplace", "sku"]).agg([
        pl.mean("rating").alias("avg_rating"),
        pl.count("rating").alias("review_count"),
        pl.sum("likes").alias("total_likes"),
        pl.max("rating").alias("max_rating"),
        pl.min("rating").alias("min_rating"),
    ]).sort("avg_rating", descending=True)

    polars_end = time.perf_counter()
    polars_time = polars_end - polars_start
    log.info("Polars выполнил запрос за {:.6f} секунд".format(polars_time))

    print("\n" + "=" * 80)
    print("РЕЗУЛЬТАТ ЗАПРОСА (Polars):")
    print("=" * 80)
    print(polars_result)

    print("\n" + "=" * 80)
    print("СРАВНЕНИЕ ПРОИЗВОДИТЕЛЬНОСТИ")
    print("=" * 80)
    print(f"  DuckDB  : {duckdb_time:.6f} сек.")
    print(f"  Polars  : {polars_time:.6f} сек.")

    if duckdb_time < polars_time:
        ratio = polars_time / duckdb_time
        print(f"  DuckDB быстрее Polars в {ratio:.2f} раз(а)")
    elif polars_time < duckdb_time:
        ratio = duckdb_time / polars_time
        print(f"  Polars быстрее DuckDB в {ratio:.2f} раз(а)")
    else:
        print("  Производительность одинаковая")

    duckdb.sql("EXPORT DATABASE 'duckdb_export' (FORMAT PARQUET);")
    log.info("Экспорт результатов DuckDB завершён")


if __name__ == "__main__":
    main()
