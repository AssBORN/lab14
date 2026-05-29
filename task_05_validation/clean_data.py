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
    json_path = os.path.join("..", "task_03_graceful", "reviews_graceful.json")
    if not os.path.exists(json_path):
        log.error("Файл не найден: %s", json_path)
        log.info("Сначала запустите Go-сборщик из task_03_graceful")
        sys.exit(1)

    log.info("Загрузка данных из %s", json_path)
    df = pl.read_ndjson(json_path)
    initial_rows = df.shape[0]
    log.info("Загружено строк: %d", initial_rows)

    log.info("Шаг 1. Удаление дубликатов по полю 'id'")
    before_dedup = df.shape[0]
    df = df.unique(subset=["id"], keep="first")
    after_dedup = df.shape[0]
    removed_dup = before_dedup - after_dedup
    log.info("Удалено дубликатов: %d. Осталось строк: %d", removed_dup, after_dedup)

    log.info("Шаг 2. Обработка пропусков")
    null_rating_before = df.filter(pl.col("rating").is_null()).shape[0]
    log.info("  Строк с null-рейтингом: %d. Удаляем их.", null_rating_before)
    df = df.filter(pl.col("rating").is_not_null())
    log.info("  После удаления null-рейтингов осталось: %d", df.shape[0])

    null_text_before = df.filter(pl.col("text").is_null()).shape[0]
    if null_text_before > 0:
        log.info("  Строк с null-текстом: %d. Заменяем на 'Без текста'.", null_text_before)
        df = df.with_columns(
            pl.col("text").fill_null("Без текста")
        )

    log.info("Шаг 3. Приведение типов данных")

    log.info("  Приведение 'rating' к Int32")
    df = df.with_columns(
        pl.col("rating").cast(pl.Int32)
    )

    log.info("  Приведение 'date' к Datetime")
    df = df.with_columns(
        pl.col("date").cast(pl.Datetime)
    )

    log.info("  Приведение 'id' и 'likes' к Int32")
    df = df.with_columns(
        pl.col("id").cast(pl.Int32),
        pl.col("likes").cast(pl.Int32),
    )

    log.info("Шаг 4. Фильтрация некорректных рейтингов")
    invalid_rating = df.filter(
        (pl.col("rating") < 1) | (pl.col("rating") > 5)
    ).shape[0]
    if invalid_rating > 0:
        log.warning("Найдено рейтингов вне диапазона 1-5: %d. Удаляем.", invalid_rating)
        df = df.filter(
            (pl.col("rating") >= 1) & (pl.col("rating") <= 5)
        )

    log.info("Итоговое количество строк после очистки: %d", df.shape[0])
    log.info("Итоговое количество колонок: %d", df.shape[1])

    log.info("Сохранение очищенного DataFrame во временный CSV для передачи")
    output_path = "reviews_cleaned.csv"
    df.write_csv(output_path)
    log.info("Сохранено в %s", output_path)

    df.write_ndjson("reviews_cleaned.json")
    log.info("Также сохранено в reviews_cleaned.json")

    print("\n" + "=" * 60)
    print("ИТОГОВЫЙ ОЧИЩЕННЫЙ ДАТАСЕТ (первые 10 строк):")
    print("=" * 60)
    print(df.head(10))

    print("\n" + "=" * 60)
    print("СТАТИСТИКА ПО ЧИСЛОВЫМ КОЛОНКАМ:")
    print("=" * 60)
    print(df.describe())


if __name__ == "__main__":
    main()
