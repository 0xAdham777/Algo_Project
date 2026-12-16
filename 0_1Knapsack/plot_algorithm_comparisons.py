import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
FIGURES = ROOT / "figures"
OUTPUTS = {
    "exhaustive": FIGURES / "bfs_vs_dfs.png",
    "all": FIGURES / "exhaustive_vs_dynamic_programming.png",
}


def load_results(path, algorithm_column, algorithm_names, time_column,
                 time_scale=1.0, status_column=None):
    if not path.is_file():
        raise FileNotFoundError(f"Results CSV not found: {path}")

    times = defaultdict(list)
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        required = {"n", algorithm_column, time_column}
        if status_column:
            required.add(status_column)
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(
                f"{path} must contain columns: {', '.join(sorted(required))}"
            )

        for row in reader:
            algorithm = algorithm_names.get(row[algorithm_column].strip().lower())
            if algorithm is None:
                continue
            if status_column and row[status_column].strip().lower() not in {
                "ok", "success", "completed"
            }:
                continue

            try:
                n = int(row["n"])
                elapsed = float(row[time_column]) * time_scale
            except (TypeError, ValueError):
                continue
            if n > 0 and elapsed > 0:
                times[(algorithm, n)].append(elapsed)

    return {
        key: sum(values) / len(values)
        for key, values in times.items()
    }


def collect_times():
    bfs = load_results(
        ROOT / "BFS" / "results_bfs.csv",
        "algorithm",
        {"bfs": "BFS"},
        "avg_time_us",
    )
    dfs = load_results(
        ROOT / "DFS" / "results_dfs_raw.csv",
        "algorithm",
        {
            "dfs_recursive": "DFS Recursive",
            "dfs_iterative": "DFS Iterative",
        },
        "time_s",
        time_scale=1_000_000,
        status_column="status",
    )
    dp = load_results(
        ROOT / "DP" / "results_dp.csv",
        "algorithm",
        {
            "topdown": "DP Top-Down",
            "bottomup": "DP Bottom-Up",
        },
        "avg_time_us",
    )
    return {**bfs, **dfs, **dp}


def plot_graph(times, output, title, algorithms):
    figure, axis = plt.subplots(figsize=(10, 6))
    markers = ("o", "s", "^", "D", "v")
    plotted = False

    for index, algorithm in enumerate(algorithms):
        points = sorted(
            (n, elapsed)
            for (name, n), elapsed in times.items()
            if name == algorithm
        )
        if not points:
            continue
        x_values, y_values = zip(*points)
        axis.plot(
            x_values,
            y_values,
            marker=markers[index % len(markers)],
            linewidth=2,
            label=algorithm,
        )
        plotted = True

    if not plotted:
        raise ValueError(f"No successful timing values available for {title}.")

    axis.set_title(title)
    axis.set_xlabel("Number of Items (n)")
    axis.set_ylabel("Average Execution Time (µs)")
    axis.set_xscale("log")
    axis.set_yscale("log")
    axis.grid(True, which="both", linestyle="--", alpha=0.4)
    axis.legend()
    figure.tight_layout()
    figure.savefig(output, dpi=180)
    plt.close(figure)


def main():
    times = collect_times()
    FIGURES.mkdir(parents=True, exist_ok=True)

    plot_graph(
        times,
        OUTPUTS["exhaustive"],
        "Exhaustive Search: BFS vs DFS",
        ["BFS", "DFS Recursive", "DFS Iterative"],
    )
    plot_graph(
        times,
        OUTPUTS["all"],
        "Exhaustive Search vs Dynamic Programming",
        [
            "BFS",
            "DFS Recursive",
            "DFS Iterative",
            "DP Top-Down",
            "DP Bottom-Up",
        ],
    )
    print(f"Created {OUTPUTS['exhaustive']}")
    print(f"Created {OUTPUTS['all']}")


if __name__ == "__main__":
    main()
