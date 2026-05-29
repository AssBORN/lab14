# task_07_parquet — Сохранение данных в формат Parquet

## Описание

Скрипт для конвертации очищенного DataFrame из `task_05_validation` в эффективный столбцовый формат **Apache Parquet**.

- Загружает очищенные данные (JSON или CSV)
- Сохраняет в файл `reviews_cleaned.parquet` со сжатием **Zstandard (zstd)**
- Выводит:
  - Размер Parquet-файла в MB
  - Подтверждение целостности (чтение файла обратно)
  - Схему данных (колонки и их типы)

Parquet обеспечивает сжатие в 5–10 раз по сравнению с JSON и оптимизирован для аналитических запросов.

## Запуск

```bash
cd task_07_parquet
python save_parquet.py
```

**Важно:** предварительно выполнить `task_05_validation`.

## Результат

`reviews_cleaned.parquet` — столбцовый файл для дальнейшего анализа в DuckDB.

## Требования

```bash
pip install polars
```
