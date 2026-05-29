import polars as pl
import sys
import os

sys.stdout.reconfigure(encoding='utf-8')

def main():
    json_path = os.path.join("..", "task_03_graceful", "reviews_graceful.json")
    if not os.path.exists(json_path):
        print(f"[ERROR] Файл не найден: {json_path}")
        print("[INFO] Попробуйте сначала запустить Go-сборщик из task_03_graceful")
        sys.exit(1)

    print("=" * 60)
    print("ЗАГРУЗКА ДАННЫХ ИЗ JSON LINES В POLARS")
    print("=" * 60)

    df = pl.read_ndjson(json_path)
    print(f"\n[OK] Файл загружен. Всего строк: {df.shape[0]}")
    print(f"[OK] Количество колонок: {df.shape[1]}\n")

    print("-" * 60)
    print("ПЕРВЫЕ 5 СТРОК ДАТАСЕТА:")
    print("-" * 60)
    print(df.head(5))
    print()

    print("-" * 60)
    print("ТИПЫ КОЛОНОК:")
    print("-" * 60)
    for col in df.columns:
        print(f"  {col:20s} : {df[col].dtype}")

    print()
    print("-" * 60)
    print("КОЛИЧЕСТВО ПРОПУЩЕННЫХ (NULL) ЗНАЧЕНИЙ:")
    print("-" * 60)
    null_counts = df.null_count()
    for col in df.columns:
        null_val = null_counts[col].item()
        print(f"  {col:20s} : {null_val}")
    total_nulls = sum(null_counts.row(0))
    print(f"  {'TOTAL':20s} : {total_nulls}")

if __name__ == "__main__":
    main()
