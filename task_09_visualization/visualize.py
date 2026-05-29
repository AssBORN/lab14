import polars as pl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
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


plt.rcParams.update({
    "figure.figsize": (12, 6),
    "font.size": 12,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
})


def main():
    parquet_path = os.path.join("..", "task_07_parquet", "reviews_cleaned.parquet")
    if not os.path.exists(parquet_path):
        json_path = os.path.join("..", "task_05_validation", "reviews_cleaned.json")
        csv_path = os.path.join("..", "task_05_validation", "reviews_cleaned.csv")
        if os.path.exists(json_path):
            df = pl.read_ndjson(json_path)
        elif os.path.exists(csv_path):
            df = pl.read_csv(csv_path, try_parse_dates=True)
        else:
            log.error("Данные не найдены. Сначала запустите task_05_validation")
            sys.exit(1)
    else:
        df = pl.read_parquet(parquet_path)

    log.info("Загружено строк для визуализации: %d", df.shape[0])

    os.makedirs("charts", exist_ok=True)

    # График 1: Распределение оценок в разрезе маркетплейсов
    log.info("Построение гистограммы распределения оценок...")
    fig1, ax1 = plt.subplots(figsize=(10, 6))

    marketplaces = df["marketplace"].unique().to_list()
    bar_width = 0.35
    ratings = [1, 2, 3, 4, 5]
    x = range(len(ratings))

    for i, mp in enumerate(marketplaces):
        mp_df = df.filter(pl.col("marketplace") == mp)
        counts = [mp_df.filter(pl.col("rating") == r).shape[0] for r in ratings]
        offset = (i - 0.5) * bar_width
        bars = ax1.bar(
            [pos + offset for pos in x],
            counts,
            bar_width,
            label=mp,
            alpha=0.8,
        )
        for bar, count in zip(bars, counts):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + max(counts) * 0.01,
                str(count),
                ha="center",
                va="bottom",
                fontsize=9,
            )

    ax1.set_xlabel("Рейтинг (оценка)")
    ax1.set_ylabel("Количество отзывов")
    ax1.set_title("Распределение оценок отзывов по маркетплейсам")
    ax1.set_xticks([pos for pos in x])
    ax1.set_xticklabels(ratings)
    ax1.legend()
    ax1.grid(axis="y", alpha=0.3)

    fig1.tight_layout()
    fig1.savefig("charts/rating_distribution.png", dpi=150)
    log.info("Сохранён charts/rating_distribution.png")
    plt.close(fig1)

    # График 2: Временной ряд количества отзывов
    log.info("Построение временного ряда отзывов...")
    fig2, ax2 = plt.subplots(figsize=(14, 6))

    df_time = df.with_columns(
        pl.col("date").str.to_datetime().dt.date().alias("date_only")
    )

    for mp in marketplaces:
        mp_df = df_time.filter(pl.col("marketplace") == mp)
        daily_counts = mp_df.group_by("date_only").agg(
            pl.count("id").alias("count")
        ).sort("date_only")

        dates = daily_counts["date_only"].to_list()
        counts = daily_counts["count"].to_list()
        ax2.plot(dates, counts, marker="o", linestyle="-", label=mp, alpha=0.8)

    ax2.set_xlabel("Дата")
    ax2.set_ylabel("Количество отзывов")
    ax2.set_title("Количество отзывов по дням")
    ax2.legend()
    ax2.grid(alpha=0.3)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    fig2.autofmt_xdate()

    fig2.tight_layout()
    fig2.savefig("charts/reviews_over_time.png", dpi=150)
    log.info("Сохранён charts/reviews_over_time.png")
    plt.close(fig2)

    # График 3 (дополнительный): Средний рейтинг по товарам
    log.info("Построение графика среднего рейтинга по товарам...")
    fig3, ax3 = plt.subplots(figsize=(12, 6))

    avg_by_sku = df.group_by(["marketplace", "sku"]).agg(
        pl.mean("rating").alias("avg_rating"),
        pl.count("rating").alias("review_count"),
    ).sort("avg_rating", descending=True)

    sku_labels = [f"{r['marketplace']}-{r['sku']}" for r in avg_by_sku.iter_rows(named=True)]
    avg_ratings = avg_by_sku["avg_rating"].to_list()

    colors = ["#ff7f0e" if "Wildberries" in lbl else "#1f77b4" for lbl in sku_labels]
    bars = ax3.barh(range(len(sku_labels)), avg_ratings, color=colors, alpha=0.8)
    ax3.set_yticks(range(len(sku_labels)))
    ax3.set_yticklabels(sku_labels)
    ax3.set_xlabel("Средний рейтинг")
    ax3.set_title("Средний рейтинг по товарам и маркетплейсам")
    ax3.set_xlim(0, 5.5)
    ax3.grid(axis="x", alpha=0.3)

    for bar, val in zip(bars, avg_ratings):
        ax3.text(
            bar.get_width() + 0.1,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.2f}",
            va="center",
            fontsize=9,
        )

    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor="#ff7f0e", label="Wildberries"),
        Patch(facecolor="#1f77b4", label="Ozon"),
    ]
    ax3.legend(handles=legend_elements)

    fig3.tight_layout()
    fig3.savefig("charts/avg_rating_by_sku.png", dpi=150)
    log.info("Сохранён charts/avg_rating_by_sku.png")
    plt.close(fig3)

    print("\n" + "=" * 60)
    print("ВИЗУАЛИЗАЦИЯ ЗАВЕРШЕНА")
    print("=" * 60)
    print("Сгенерированные файлы:")
    print("  - charts/rating_distribution.png")
    print("  - charts/reviews_over_time.png")
    print("  - charts/avg_rating_by_sku.png")


if __name__ == "__main__":
    main()
