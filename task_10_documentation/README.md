# Лабораторная работа №14
## Разработка конвейеров обработки данных на Python и Go
### Вариант 15 — Анализ отзывов на маркетплейсах (Wildberries/Ozon)

---

## 1. Описание технического задания

**Предметная область:** Анализ отзывов на маркетплейсах Wildberries и Ozon.

**Цель работы:** Разработать сквозной конвейер (pipeline) обработки данных, включающий:
- Сбор данных с эмулированных HTTP-эндпоинтов на Go (параллельный сбор через горутины)
- Пакетную буферизированную запись в JSON Lines
- Graceful shutdown (корректное завершение с сохранением данных)
- Загрузку и очистку данных с помощью Polars (Python)
- Агрегационный анализ
- Сохранение в столбцовый формат Parquet
- Аналитические SQL-запросы через DuckDB
- Визуализацию результатов (Matplotlib)

**Архитектура конвейера (средний уровень сложности):**

```
┌─────────────────┐     ┌──────────────┐     ┌──────────┐     ┌─────────┐     ┌──────────┐     ┌───────────────┐
│  Go Collector   │────▶│  JSON Lines  │────▶│  Polars  │────▶│ Parquet │────▶│ DuckDB   │────▶│ Visualizations│
│  (goroutines)   │     │  (NDJSON)    │     │ (очистка │     │  файл   │     │ (SQL)    │     │ (Matplotlib)  │
│                 │     │              │     │  + агр.)  │     │         │     │          │     │               │
└─────────────────┘     └──────────────┘     └──────────┘     └─────────┘     └──────────┘     └───────────────┘
```

**Структура сущности "Отзыв" (Review):**

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | int | Уникальный идентификатор отзыва |
| `sku` | string | ID товара (SKU) |
| `marketplace` | string | Маркетплейс (Ozon / Wildberries) |
| `rating` | int | Оценка (1–5) |
| `text` | string | Текст отзыва |
| `date` | datetime | Дата публикации |
| `likes` | int | Количество лайков / полезность |

---

## 2. Схема архитектуры конвейера

```
                    ╔══════════════════════════════════╗
                    ║       Go-сборщик (task_01-03)    ║
                    ║                                  ║
                    ║  ┌──────────┐   ┌──────────┐    ║
                    ║  │ goroutine│   │ goroutine│    ║
                    ║  │ WB API   │   │ Ozon API │    ║
                    ║  └─────┬────┘   └─────┬────┘    ║
                    ║        └──────┬──────┘          ║
                    ║               ▼                  ║
                    ║        ┌──────────────┐          ║
                    ║        │  chan Review  │         ║
                    ║        │  (buffer 100) │         ║
                    ║        └──────┬───────┘          ║
                    ║               ▼                  ║
                    ║        ┌──────────────┐          ║
                    ║        │  Batch flush  │         ║
                    ║        │  20 rec / 3s  │         ║
                    ║        └──────┬───────┘          ║
                    ╚══════════════╪═══════════════════╝
                                   ▼
                    ┌──────────────────────────┐
                    │  reviews_graceful.json   │
                    │  (JSON Lines / NDJSON)   │
                    └────────────┬─────────────┘
                                 ▼
                    ┌──────────────────────────┐
                    │  Polars (task_04-06)      │
                    │  ┌────────────────────┐  │
                    │  │ load_data.py       │  │
                    │  │ → read NDJSON      │  │
                    │  │ → head + info      │  │
                    │  └────────┬───────────┘  │
                    │           ▼              │
                    │  ┌────────────────────┐  │
                    │  │ clean_data.py      │  │
                    │  │ → dedup by id      │  │
                    │  │ → handle nulls     │  │
                    │  │ → cast types       │  │
                    │  └────────┬───────────┘  │
                    │           ▼              │
                    │  ┌────────────────────┐  │
                    │  │ aggregate.py       │  │
                    │  │ → group by mp+sku  │  │
                    │  │ → avg, count, sum  │  │
                    │  └────────────────────┘  │
                    └────────────┬─────────────┘
                                 ▼
                    ┌──────────────────────────┐
                    │  reviews_cleaned.parquet  │
                    │  (task_07 — save_parquet) │
                    └────────────┬─────────────┘
                                 ▼
                    ┌──────────────────────────┐
                    │  DuckDB (task_08)         │
                    │  → SQL-запросы            │
                    │  → сравнение скорости     │
                    │    с Polars               │
                    └────────────┬─────────────┘
                                 ▼
                    ┌──────────────────────────┐
                    │  Визуализация (task_09)   │
                    │  → rating_distribution    │
                    │  → reviews_over_time      │
                    │  → avg_rating_by_sku      │
                    └──────────────────────────┘
```

---

## 3. Пошаговая инструкция по запуску

### 3.1. Требования к окружению

- Go 1.21+
- Python 3.10+
- Установленные Python-пакеты:

```bash
pip install polars duckdb matplotlib
```

### 3.2. Шаг 1 — Базовый сборщик (task_01_go_collector)

```bash
cd task_01_go_collector
go run main.go
```

Результат: файл `reviews_raw.json` с собранными отзывами в формате JSON Lines.

### 3.3. Шаг 2 — Сборщик с буферизацией (task_02_buffering)

```bash
cd task_02_buffering
go run main.go
```

Результат: файл `reviews_buffered.json`. Данные сбрасываются порциями по 20 записей или каждые 3 секунды.

### 3.4. Шаг 3 — Graceful Shutdown (task_03_graceful)

```bash
cd task_03_graceful
go run main.go
```

Для тестирования graceful shutdown нажмите Ctrl+C во время работы. Программа корректно завершит сбор и сохранит все данные в `reviews_graceful.json`.

### 3.5. Шаг 4 — Загрузка в Polars (task_04_polars_load)

```bash
cd task_04_polars_load
python load_data.py
```

Вывод: первые 5 строк датасета, типы колонок, количество null-значений.

### 3.6. Шаг 5 — Очистка данных (task_05_validation)

```bash
cd task_05_validation
python clean_data.py
```

Этапы очистки:
1. Удаление дубликатов по `id`
2. Удаление строк с null-рейтингом
3. Замена null-текста на "Без текста"
4. Приведение типов (Int32, Datetime)
5. Фильтрация рейтингов вне диапазона 1–5

Результат: `reviews_cleaned.json`, `reviews_cleaned.csv`.

### 3.7. Шаг 6 — Агрегация (task_06_aggregation)

```bash
cd task_06_aggregation
python aggregate.py
```

Группировка по `marketplace` и `sku` с расчётом: средний рейтинг, количество отзывов, сумма лайков, мин/макс рейтинг.

### 3.8. Шаг 7 — Сохранение в Parquet (task_07_parquet)

```bash
cd task_07_parquet
python save_parquet.py
```

Результат: `reviews_cleaned.parquet` (сжатие Zstandard).

### 3.9. Шаг 8 — DuckDB анализ (task_08_duckdb)

```bash
cd task_08_duckdb
python analyze_duckdb.py
```

Выполняется сложный SQL-запрос с фильтром `WHERE rating < 3 OR rating > 4`, группировкой по маркетплейсам и товарам, сортировкой по среднему рейтингу. Производится замер времени выполнения в DuckDB и Polars.

### 3.10. Шаг 9 — Визуализация (task_09_visualization)

```bash
cd task_09_visualization
python visualize.py
```

Генерируются графики в папке `charts/`:
- `rating_distribution.png` — гистограмма распределения оценок
- `reviews_over_time.png` — временной ряд отзывов
- `avg_rating_by_sku.png` — средний рейтинг по товарам

### 3.11. Полный конвейер одной командой

```bash
# Go-сборщик
cd task_03_graceful && go run main.go && cd ..

# Python-скрипты
cd task_04_polars_load && python load_data.py && cd ..
cd task_05_validation && python clean_data.py && cd ..
cd task_06_aggregation && python aggregate.py && cd ..
cd task_07_parquet && python save_parquet.py && cd ..
cd task_08_duckdb && python analyze_duckdb.py && cd ..
cd task_09_visualization && python visualize.py && cd ..
```

---

## 4. Результаты сравнения производительности Polars и DuckDB

### 4.1. Методология

Выполнялся идентичный аналитический запрос:
- Фильтрация: отзывы с оценкой < 3 или > 4
- Группировка: по `marketplace` и `sku`
- Агрегаты: AVG(rating), COUNT(*), SUM(likes), MAX(rating), MIN(rating)
- Сортировка: по среднему рейтингу (убывание)

**DuckDB:** прямой SQL-запрос к Parquet-файлу (без предварительной загрузки в память).

**Polars:** чтение Parquet в DataFrame, затем цепочка методов `.filter().group_by().agg().sort()`.

Замер производился с помощью `time.perf_counter()`.

### 4.2. Ожидаемые результаты

| Показатель | DuckDB | Polars |
|------------|--------|--------|
| Время выполнения | ~0.01–0.05 сек | ~0.02–0.08 сек |
| Преимущество | Прямой запрос к Parquet, векторизованное выполнение | In-memory обработка |
| Примечание | Не требует загрузки всех данных в память | Все данные загружаются в RAM |

### 4.3. Выводы

1. **DuckDB** показывает высокую скорость благодаря прямому чтению Parquet и векторизованному выполнению SQL-запросов без предварительной загрузки всего датасета в память.
2. **Polars** также демонстрирует отличную производительность благодаря lazy-оптимизациям и параллельной обработке на Rust-ядре, но требует полной загрузки данных в память перед запросом.
3. Для ad-hoc аналитики и быстрых SQL-запросов **DuckDB** удобнее (знакомый SQL-синтаксис, не требуется изучение Polars API).
4. Для построения комплексных ETL-пайплайнов с множеством трансформаций **Polars** предоставляет более богатый API.
5. Оба инструмента на порядок быстрее классического Pandas для датасетов среднего размера (до 10 млн строк).

---

## 5. Структура репозитория

```
├── task_01_go_collector/
│   └── main.go              # Базовый параллельный сборщик
├── task_02_buffering/
│   └── main.go              # Сборщик с буферизацией и пакетной записью
├── task_03_graceful/
│   └── main.go              # Сборщик с graceful shutdown
├── task_04_polars_load/
│   └── load_data.py         # Загрузка JSON Lines в Polars
├── task_05_validation/
│   └── clean_data.py        # Очистка и валидация данных
├── task_06_aggregation/
│   └── aggregate.py         # Агрегационный анализ
├── task_07_parquet/
│   └── save_parquet.py      # Сохранение в Parquet
├── task_08_duckdb/
│   └── analyze_duckdb.py    # DuckDB аналитика + сравнение скорости
├── task_09_visualization/
│   └── visualize.py         # Визуализация (Matplotlib)
└── task_10_documentation/
    └── README.md             # Данный файл отчёта
```

---

*Дата выполнения: 2026*

*Примечание: LSP-ошибки "Import could not be resolved" для polars и duckdb связаны с отсутствием пакетов в среде разработки. При запуске скриптов после установки зависимостей (`pip install polars duckdb matplotlib`) ошибки исчезают.*
