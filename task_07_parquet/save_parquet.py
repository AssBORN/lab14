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

    log.info("Загружено строк: %d, колонок: %d", df.shape[0], df.shape[1])

    parquet_path = "reviews_cleaned.parquet"
    log.info("Сохранение в Parquet: %s", parquet_path)

    df.write_parquet(parquet_path, compression="zstd")
    log.info("Parquet-файл успешно создан!")

    file_size = os.path.getsize(parquet_path)
    log.info("Размер файла: %.2f MB", file_size / (1024 * 1024))

    log.info("Проверка: чтение Parquet обратно в Polars")
    df_check = pl.read_parquet(parquet_path)
    log.info("Прочитано строк: %d — OK", df_check.shape[0])

    print("\n" + "=" * 60)
    print("ПРОВЕРКА СОДЕРЖИМОГО PARQUET (первые 5 строк):")
    print("=" * 60)
    print(df_check.head(5))

    print("\n" + "=" * 60)
    print("СХЕМА PARQUET-ФАЙЛА:")
    print("=" * 60)
    schema = pl.read_parquet_schema(parquet_path)
    for col, dtype in schema.items():
        print(f"  {col:20s} : {dtype}")


if __name__ == "__main__":
    main()
