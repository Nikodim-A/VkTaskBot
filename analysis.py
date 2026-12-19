import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def generate_data(n: int = 400, seed: int = 42) -> pd.DataFrame:
    """Генерирует синтетический датасет опроса и расчёта метрик."""
    rng = np.random.default_rng(seed)

    segments = rng.choice(
        ["Студенты", "Фрилансеры", "Офис / Менеджмент", "Преподаватели"],
        size=n,
        p=[0.40, 0.25, 0.25, 0.10],
    )

    # Событий в неделю (зависит от сегмента)
    base_events = {
        "Студенты": 9.0,
        "Фрилансеры": 12.0,
        "Офис / Менеджмент": 16.0,
        "Преподаватели": 14.0,
    }
    events_per_week = np.clip(
        rng.normal([base_events[s] for s in segments], scale=3.5),
        2,
        35,
    ).round(1)

    # Доля забытых/пропущенных событий без напоминаний
    missed_rate = np.clip(rng.beta(2.1, 6.5, size=n), 0.02, 0.65)

    # Среднее время ручного создания события в секундах (календарь/текст)
    manual_sec_per_event = np.clip(rng.normal(38, 11, size=n), 15, 85)

    # Готовность использовать голосовой бот (шкала 1..5)
    segment_bias = {
        "Студенты": 0.45,
        "Фрилансеры": 0.55,
        "Офис / Менеджмент": 0.15,
        "Преподаватели": -0.10,
    }
    raw_interest = rng.normal(3.6, 0.95, size=n) + np.array(
        [segment_bias[s] for s in segments]
    )
    interest_score = np.clip(np.rint(raw_interest), 1, 5).astype(int)

    # Оценка времени на голосовой ввод + быструю проверку полей (сек)
    voice_sec_per_event = np.clip(rng.normal(14, 4.5, size=n), 6, 35)

    df = pd.DataFrame(
        {
            "segment": segments,
            "events_per_week": events_per_week,
            "missed_rate": missed_rate,
            "manual_sec_per_event": manual_sec_per_event,
            "voice_sec_per_event": voice_sec_per_event,
            "interest_score": interest_score,
        }
    )

    # Расчёт экономии времени (минут в неделю) и предотвращённых пропусков
    df["saved_sec_per_event"] = df["manual_sec_per_event"] - df["voice_sec_per_event"]
    df["saved_min_per_week"] = (
        df["saved_sec_per_event"] * df["events_per_week"]
    ) / 60.0
    df["missed_events_week"] = df["events_per_week"] * df["missed_rate"]
    # Консервативная оценка: настраиваемые напоминания снижают пропуски на 45%
    df["prevented_misses_week"] = df["missed_events_week"] * 0.45
    df["high_interest"] = df["interest_score"] >= 4

    return df


def print_summary(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("segment", observed=True)
        .agg(
            users=("interest_score", "count"),
            avg_events_wk=("events_per_week", "mean"),
            avg_missed_pct=("missed_rate", lambda x: np.mean(x) * 100),
            avg_saved_min_wk=("saved_min_per_week", "mean"),
            interest_4_5_pct=("high_interest", lambda x: np.mean(x) * 100),
        )
        .round(2)
    )

    print("=== Сводка по сегментам ===")
    print(summary)
    print(
        f"\nМедианная экономия времени: {np.median(df['saved_min_per_week']):.2f} мин/нед"
    )
    print(f"Доля пользователей с оценкой 4–5: {df['high_interest'].mean() * 100:.1f}%")
    print(
        f"Суммарно предотвращено пропусков/нед (на {len(df)} чел.): "
        f"{df['prevented_misses_week'].sum():.1f}"
    )
    return summary


def plot_charts(df: pd.DataFrame, summary: pd.DataFrame) -> None:
    plt.figure(figsize=(8, 4.5))
    order = summary.sort_values("avg_saved_min_wk", ascending=True).index
    vals = summary.loc[order, "avg_saved_min_wk"]
    plt.barh(order, vals)
    plt.xlabel("Средняя экономия времени (мин / неделю)")
    plt.title("Оценка экономии времени при голосовом вводе событий")
    plt.grid(axis="x", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig("saved_time_by_segment.png", dpi=150)

    plt.figure(figsize=(7, 4.2))
    counts = df["interest_score"].value_counts().sort_index()
    plt.bar(counts.index.astype(str), counts.values)
    plt.xlabel("Оценка готовности пользоваться ботом (1–5)")
    plt.ylabel("Количество респондентов")
    plt.title("Распределение интереса к голосовому календарю-боту")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig("interest_distribution.png", dpi=150)

    plt.figure(figsize=(7.5, 4.5))
    for seg, grp in df.groupby("segment", observed=True):
        plt.scatter(
            grp["events_per_week"],
            grp["missed_rate"] * 100,
            alpha=0.55,
            label=seg,
            s=22,
        )
    plt.xlabel("Событий в неделю")
    plt.ylabel("Доля пропущенных событий (%)")
    plt.title("Зависимость пропусков от плотности расписания")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig("events_vs_missed.png", dpi=150)

    plt.show()



df = generate_data(n=400, seed=42)
df.to_csv("synthetic_survey_data.csv", index=False)
summary = print_summary(df)
plot_charts(df, summary)

