import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


HERE = Path(__file__).resolve().parent
RESULTS_FILE = HERE / "results_dp.csv"
TABLE_CSV = HERE / "execution_time_table.csv"
TABLE_PNG = HERE / "execution_time_table.png"
GRAPH_PNG = HERE / "execution_time_comparison.png"


def load_average_times():
    if not RESULTS_FILE.is_file():
        raise FileNotFoundError(
            f"{RESULTS_FILE.name} not found. Run the DP benchmark first."
        )

    times = defaultdict(list)
    with RESULTS_FILE.open(newline="", encoding="utf-8") as results:
        reader = csv.DictReader(results)
        required = {"n", "algorithm", "avg_time_us"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(
                f"{RESULTS_FILE.name} must contain columns: "
                + ", ".join(sorted(required))
            )

        for row in reader:
            algorithm = row["algorithm"].strip().lower()
            if algorithm not in {"topdown", "bottomup"}:
                continue
            try:
                n = int(row["n"])
                time_us = float(row["avg_time_us"])
            except (TypeError, ValueError):
                continue
            if n > 0 and time_us >= 0:
                times[(n, algorithm)].append(time_us)

    if not times:
        raise ValueError(
            f"No successful TopDown/BottomUp timing rows found in {RESULTS_FILE.name}. "
            "Regenerate results with the updated DP benchmark."
        )

    sizes = sorted({n for n, _ in times})
    averages = {
        key: sum(values) / len(values)
        for key, values in times.items()
    }
    return sizes, averages


def write_table(sizes, averages):
    rows = []
    for n in sizes:
        rows.append(
            [
                n,
                averages.get((n, "topdown")),
                averages.get((n, "bottomup")),
            ]
        )

    with TABLE_CSV.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(
            ["Items (n)", "Recursive Top-Down (avg µs)", "Iterative Bottom-Up (avg µs)"]
        )
        for n, top_down, bottom_up in rows:
            writer.writerow(
                [
                    n,
                    "" if top_down is None else f"{top_down:.2f}",
                    "" if bottom_up is None else f"{bottom_up:.2f}",
                ]
            )

    cell_text = [
        [
            str(n),
            "N/A" if top_down is None else f"{top_down:,.2f}",
            "N/A" if bottom_up is None else f"{bottom_up:,.2f}",
        ]
        for n, top_down, bottom_up in rows
    ]
    figure_height = max(2.5, 0.42 * (len(rows) + 1))
    figure, axis = plt.subplots(figsize=(10, figure_height))
    axis.axis("off")
    axis.set_title("Average Execution Time by Algorithm", pad=14, weight="bold")
    table = axis.table(
        cellText=cell_text,
        colLabels=["Items (n)", "Recursive Top-Down (µs)", "Iterative Bottom-Up (µs)"],
        loc="center",
        cellLoc="center",
        colLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.35)
    figure.tight_layout()
    figure.savefig(TABLE_PNG, dpi=180, bbox_inches="tight")
    plt.close(figure)


def write_comparison_graph(sizes, averages):
    figure, axis = plt.subplots(figsize=(9, 5.5))
    for key, label, marker in (
        ("topdown", "Recursive Top-Down", "o"),
        ("bottomup", "Iterative Bottom-Up", "s"),
    ):
        points = [
            (n, averages[(n, key)])
            for n in sizes
            if (n, key) in averages and averages[(n, key)] > 0
        ]
        if points:
            x_values, y_values = zip(*points)
            axis.plot(x_values, y_values, marker=marker, linewidth=2, label=label)

    axis.set_title("Recursive vs Iterative Dynamic Programming")
    axis.set_xlabel("Number of Items (n)")
    axis.set_ylabel("Average Execution Time (µs, log scale)")
    axis.set_xscale("log")
    axis.set_yscale("log")
    axis.grid(True, which="both", linestyle="--", alpha=0.45)
    axis.legend()
    figure.tight_layout()
    figure.savefig(GRAPH_PNG, dpi=180)
    plt.close(figure)


def main():
    sizes, averages = load_average_times()
    write_table(sizes, averages)
    write_comparison_graph(sizes, averages)
    print(f"Created {TABLE_CSV.name}, {TABLE_PNG.name}, and {GRAPH_PNG.name}")


if __name__ == "__main__":
    main()
