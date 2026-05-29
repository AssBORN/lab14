# task_04_polars_load — Загрузка JSON Lines в Polars

## Описание

Python-скрипт для загрузки собранных Go-сборщиком данных в DataFrame библиотеки `polars`.

- Читает файл `reviews_graceful.json` (JSON Lines) из папки `task_03_graceful`
- Использует `pl.read_ndjson()` для загрузки
- Выводит:
  - **Первые 5 строк** датасета (`df.head(5)`)
  - **Типы всех колонок** (dtypes)
  - **Общее количество строк**
  - **Количество пропущенных (null) значений** по каждой колонке

## Запуск

```bash
cd task_04_polars_load
python load_data.py
```

**Важно:** перед запуском необходимо сгенерировать данные, выполнив Go-сборщик из `task_03_graceful`.

## Требования

```bash
pip install polars
```
