import polars as pl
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
    input_path = os.path.join("..", "task_05_validation", "reviews_cleaned.json")
    if not os.path.exists(input_path):
        alt_path = os.path.join("..", "task_05_validation", "reviews_cleaned.csv")
        if os.path.exists(alt_path):
            input_path = alt_path
        else:
            log.error("Очищенные данные не найдены. Сначала запустите task_05_validation")
            sys.exit(1)

    log.info("Загрузка очищенных данных из %s", input_path)
    if input_path.endswith(".csv"):
        df = pl.read_csv(input_path, try_parse_dates=True)
    else:
        df = pl.read_ndjson(input_path)

    log.info("Загружено строк: %d", df.shape[0])

    log.info("Группировка по 'marketplace' и 'sku'")

    agg_df = df.group_by(["marketplace", "sku"]).agg([
        pl.mean("rating").alias("avg_rating"),
        pl.count("rating").alias("review_count"),
        pl.sum("likes").alias("total_likes"),
        pl.max("rating").alias("max_rating"),
        pl.min("rating").alias("min_rating"),
    ])

    agg_df = agg_df.sort(["marketplace", "sku"])

    print("\n" + "=" * 100)
    print("АГРЕГИРОВАННЫЕ ДАННЫЕ ПО МАРКЕТПЛЕЙСАМ И ТОВАРАМ")
    print("=" * 100)
    print(agg_df)

    print("\n" + "=" * 100)
    print("СВОДНАЯ СТАТИСТИКА ПО МАРКЕТПЛЕЙСАМ")
    print("=" * 100)
    mp_df = df.group_by("marketplace").agg([
        pl.mean("rating").alias("avg_rating"),
        pl.count("rating").alias("review_count"),
        pl.sum("likes").alias("total_likes"),
    ])
    print(mp_df)

    log.info("Сохранение агрегированных данных")
    agg_df.write_csv("aggregated_reviews.csv")
    agg_df.write_ndjson("aggregated_reviews.json")
    log.info("Сохранено в aggregated_reviews.csv и aggregated_reviews.json")


if __name__ == "__main__":
    main()
