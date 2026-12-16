# Latest Changes

## 0/1 Knapsack benchmark split

The BFS benchmark remains in `0_1Knapsack/BFS_DPTopDown/knapsack.cpp`. The
Top-Down DP benchmark, including its result, summary, and solution CSV output,
is now in `0_1Knapsack/DPBottomUp/ProjectAlgo.C++`. The Bottom-Up single-instance
mode in that file remains available.

Both benchmarks locate the corresponding CSVs under `data/`. For example, the
10-item input files are:

```text
data/knapsack_n0010/instances_n0010.csv
data/knapsack_n0010/items_n0010.csv
```

Launching `ProjectAlgo.C++` without arguments runs the Top-Down benchmark by
default, including when started from the IDE. It writes `results_soheib.csv`,
`summary_soheib.csv`, and `solutions_soheib.csv` to the current directory.
The existing Bottom-Up single-instance mode remains available by providing its
instance CSV, items CSV, and instance ID as program arguments.
