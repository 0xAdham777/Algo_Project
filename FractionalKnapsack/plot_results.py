"""Summarize Fractional Knapsack timings and compare the greedy strategies.

Run with: python plot_results.py [--results-dir results] [--outdir figures]
Requires matplotlib.
"""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


STRATEGIES = ("profit", "weight", "ratio")
LABELS = {
    "profit": "Highest profit first",
    "weight": "Lowest weight first",
    "ratio": "Highest profit/weight first",
}
COLORS = {"profit": "#1f77b4", "weight": "#ff7f0e", "ratio": "#2ca02c"}


def load_timings(results_dir):
    timings = defaultdict(lambda: defaultdict(list))
    result_files = sorted(results_dir.glob("results_*.csv"))
    if not result_files:
        raise FileNotFoundError(f"No results_*.csv files found in {results_dir}")

    for path in result_files:
        with path.open(newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            required = {"n", "strategy", "avg_time_us"}
            if not reader.fieldnames or not required.issubset(reader.fieldnames):
                raise ValueError(f"{path} must contain columns: {', '.join(sorted(required))}")

            for line_number, row in enumerate(reader, start=2):
                try:
                    n = int(row["n"])
                    strategy = row["strategy"].strip()
                    elapsed = float(row["avg_time_us"])
                except (TypeError, ValueError) as error:
                    raise ValueError(f"Invalid timing data in {path}:{line_number}") from error

                if strategy not in STRATEGIES:
                    raise ValueError(f"Unknown strategy {strategy!r} in {path}:{line_number}")
                if n <= 0 or not math.isfinite(elapsed) or elapsed <= 0:
                    raise ValueError(f"Invalid n or avg_time_us in {path}:{line_number}")
                timings[n][strategy].append(elapsed)

    for n, by_strategy in sorted(timings.items()):
        missing = [strategy for strategy in STRATEGIES if not by_strategy[strategy]]
        if missing:
            raise ValueError(f"n={n} has no timing data for: {', '.join(missing)}")
    return timings


def save_summary(timings, outdir):
    summary = []
    for n, by_strategy in sorted(timings.items()):
        counts = {len(by_strategy[strategy]) for strategy in STRATEGIES}
        if len(counts) != 1:
            raise ValueError(f"n={n} has different instance counts across strategies")

        row = {"n": n, "instances": counts.pop()}
        for strategy in STRATEGIES:
            samples = by_strategy[strategy]
            row[strategy] = sum(samples) / len(samples)
        summary.append(row)

    csv_path = outdir / "execution_time_summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=["n", "instances", *STRATEGIES])
        writer.writeheader()
        for row in summary:
            writer.writerow(
                {
                    **row,
                    **{strategy: f"{row[strategy]:.4f}" for strategy in STRATEGIES},
                }
            )
    return summary


def save_table(summary, outdir):
    headers = [
        "Items (n)",
        "Instances",
        "Profit first (us)",
        "Lightest first (us)",
        "Best ratio first (us)",
    ]
    cells = [
        [
            f"{row['n']:,}",
            str(row["instances"]),
            *(f"{row[strategy]:.2f}" for strategy in STRATEGIES),
        ]
        for row in summary
    ]
    fig, ax = plt.subplots(figsize=(11, max(3.0, 0.38 * len(cells) + 1.5)))
    ax.axis("off")
    table = ax.table(
        cellText=cells,
        colLabels=headers,
        cellLoc="center",
        colLoc="center",
        loc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.35)
    for (row, _), cell in table.get_celld().items():
        if row == 0:
            cell.set_facecolor("#2f5597")
            cell.set_text_props(color="white", weight="bold")
        elif row % 2 == 0:
            cell.set_facecolor("#eef3f8")
    ax.set_title("Average execution time by input size and greedy strategy", pad=18)
    save_figure(fig, outdir, "execution_time_table")


def save_comparison_plot(summary, outdir):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    sizes = [row["n"] for row in summary]
    for strategy in STRATEGIES:
        means = [row[strategy] for row in summary]
        ax.plot(
            sizes,
            means,
            marker="o",
            linewidth=1.8,
            markersize=5,
            color=COLORS[strategy],
            label=LABELS[strategy],
        )

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(sizes)
    ax.set_xticklabels([f"{n:,}" for n in sizes], rotation=45, ha="right")
    ax.set_xlabel("Number of items (log scale)")
    ax.set_ylabel("Average execution time (us, log scale)")
    ax.set_title("Fractional Knapsack: greedy strategy execution times")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    save_figure(fig, outdir, "greedy_strategy_comparison")


def save_figure(fig, outdir, name):
    fig.tight_layout()
    fig.savefig(outdir / f"{name}.png", dpi=200)
    fig.savefig(outdir / f"{name}.pdf")
    plt.close(fig)


def main():
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=script_dir / "results")
    parser.add_argument("--outdir", type=Path, default=script_dir / "figures")
    args = parser.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)

    timings = load_timings(args.results_dir)
    summary = save_summary(timings, args.outdir)
    save_table(summary, args.outdir)
    save_comparison_plot(summary, args.outdir)
    print(f"Summarized {len(summary)} input sizes in {args.outdir}")


if __name__ == "__main__":
    main()
