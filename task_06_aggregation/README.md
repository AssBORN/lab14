# task_06_aggregation — Агрегационный анализ данных

## Описание

Скрипт для группировки и агрегации очищенных отзывов с использованием `polars`.

- Группировка по полям **`marketplace`** (Ozon / Wildberries) и **`sku`** (ID товара)
- Расчёт агрегатов:
  - `avg_rating` — средний рейтинг товара
  - `review_count` — общее количество отзывов (COUNT)
  - `total_likes` — суммарное количество лайков (SUM)
  - `max_rating` — максимальный рейтинг
  - `min_rating` — минимальный рейтинг
- Вывод итогового DataFrame в консоль в табличном виде
- Сохранение агрегированных данных в `aggregated_reviews.csv` и `aggregated_reviews.json`

## Запуск

```bash
cd task_06_aggregation
python aggregate.py
```

**Важно:** предварительно выполнить `task_05_validation` для генерации очищенных данных.

## Требования

```bash
pip install polars
```
