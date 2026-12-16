import csv
from pathlib import Path

import matplotlib.pyplot as plt


HERE = Path(__file__).resolve().parent
SUMMARY_FILE = HERE / "summary_bfs.csv"
OUTPUT_FILE = HERE / "figures" / "bfs_execution_times.png"


def main():
    if not SUMMARY_FILE.is_file():
        raise FileNotFoundError(f"Required benchmark summary not found: {SUMMARY_FILE}")

    with SUMMARY_FILE.open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        required = {"n", "BFS_avg_us", "BFS_status"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(
                f"{SUMMARY_FILE.name} must contain columns: "
                + ", ".join(sorted(required))
            )

        rows = []
        for row in reader:
            average = row["BFS_avg_us"].strip()
            status = row["BFS_status"].strip()
            rows.append(
                [
                    row["n"],
                    f"{float(average):,.0f}" if average else "N/A",
                    status or "unknown",
                ]
            )

    if not rows:
        raise ValueError(f"No benchmark rows found in {SUMMARY_FILE.name}")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    figure, axis = plt.subplots(figsize=(8, max(3, 0.38 * (len(rows) + 1))))
    axis.axis("off")
    axis.set_title("BFS Average Execution Times", fontsize=14, weight="bold", pad=14)
    table = axis.table(
        cellText=rows,
        colLabels=["Number of Items (n)", "Average Time (µs)", "Status"],
        loc="center",
        cellLoc="center",
        colLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.35)
    figure.tight_layout()
    figure.savefig(OUTPUT_FILE, dpi=180, bbox_inches="tight")
    plt.close(figure)
    print(f"Created {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
