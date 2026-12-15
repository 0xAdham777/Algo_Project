"""
Draw all DFS figures from results_dfs_raw.csv  (produced by run_all_dfs.py).

Usage:   python plot_dfs.py results_dfs_raw.csv [--outdir figures]
Needs:   pip install pandas matplotlib
Rules:   TIMEOUT / SKIPPED are never drawn as measured times; they appear as red X markers
         or as table cells.
"""
import argparse
import os

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COL = {"DFS_recursive": "#1f77b4", "DFS_iterative": "#d62728"}
MRK = {"DFS_recursive": "o", "DFS_iterative": "s"}
LBL = {"DFS_recursive": "Recursive DFS", "DFS_iterative": "Iterative DFS"}
plt.rcParams.update({"font.size": 11, "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 110})


def save(fig, outdir, name):
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, name + ".png"), dpi=200)
    fig.savefig(os.path.join(outdir, name + ".pdf"))
    plt.close(fig)
    print("saved", name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("--outdir", default="figures")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)

    df = pd.read_csv(a.raw)
    for c in ("time_s", "nodes", "max_stack", "peak_heap_kib", "value"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    ok = df[df.status == "OK"].copy()
    sizes = sorted(df.n.unique())
    algos = [x for x in COL if x in df.algorithm.unique()]
    families = sorted(df.family.unique())

    # ---------- Fig 1: time vs n, one panel per algorithm, one line per family -------------
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    cmap = plt.get_cmap("tab10")
    for ax, alg in zip(axes, algos):
        for k, fam in enumerate(families):
            sub = df[(df.algorithm == alg) & (df.family == fam)]
            m = sub[sub.status == "OK"].groupby("n").time_s.mean()
            if len(m):
                ax.plot(m.index, m.values, marker="o", color=cmap(k), label=fam, lw=1.3)
            # timeouts: red X at top of the axis
            to = sub[sub.status == "TIMEOUT"].groupby("n").size().index
            if len(to):
                ax.scatter(to, [1e2] * len(to), marker="x", color=cmap(k), s=55, zorder=5)
        ax.set_yscale("log")
        ax.set_xscale("log")
        ax.set_xticks(sizes)
        ax.set_xticklabels(sizes, rotation=45)
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlabel("Number of items n (log scale)")
        ax.set_title(LBL[alg])
    axes[0].set_ylabel("Mean execution time (s, log scale)")
    axes[1].legend(fontsize=8, title="family   (x = TIMEOUT)", loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.suptitle("Execution time vs problem size, per family")
    save(fig, a.outdir, "fig1_time_vs_n_by_family")

    # ---------- Fig 2: recursive vs iterative on the hard families (same instances) ---------
    # hard = families solved at the largest n that both algorithms solved on the 'uncorrelated'-like data
    both_ok = ok.pivot_table(index=["instance_id", "n", "family"], columns="algorithm", values="time_s").dropna()
    fig, ax = plt.subplots(figsize=(8, 5))
    for alg in algos:
        m = both_ok[alg].groupby("n").mean()
        lo = both_ok[alg].groupby("n").min()
        hi = both_ok[alg].groupby("n").max()
        ax.errorbar(m.index, m.values, yerr=[m - lo, hi - m], fmt="-" + MRK[alg], color=COL[alg],
                    capsize=3, label=LBL[alg])
    ax.set_yscale("log")
    ax.set_xscale("log")
    ax.set_xticks(sorted(both_ok.index.get_level_values("n").unique()))
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel("Number of items n (log scale)")
    ax.set_ylabel("Execution time (s, log scale)")
    ax.set_title("Recursive vs Iterative DFS (instances solved by both; bars = min/max)")
    ax.legend()
    save(fig, a.outdir, "fig2_recursive_vs_iterative")

    # ---------- Fig 3: nodes vs n with theoretical 2^(n+1)-1 ------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    r = ok[ok.algorithm == algos[0]]
    for k, fam in enumerate(families):
        s = r[r.family == fam]
        ax.scatter(s.n, s.nodes, s=14, color=cmap(k), alpha=0.7, label=fam)
    nn = np.arange(min(sizes), min(max(sizes), 40) + 1)
    ax.plot(nn, 2.0 ** (nn + 1) - 1, "k--", label=r"worst case $2^{n+1}-1$")
    ax.set_yscale("log")
    ax.set_xlabel("Number of items n")
    ax.set_ylabel("Visited nodes (log scale)")
    ax.set_title("Visited nodes vs n (each dot = one instance)")
    ax.legend(fontsize=8)
    save(fig, a.outdir, "fig3_nodes_vs_n")

    # ---------- Fig 4: time vs nodes (cost per node) ----------------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    for alg in algos:
        s = ok[ok.algorithm == alg]
        ax.scatter(s.nodes, s.time_s, s=14, color=COL[alg], marker=MRK[alg], alpha=0.6, label=LBL[alg])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Visited nodes (log scale)")
    ax.set_ylabel("Execution time (s, log scale)")
    ax.set_title("Time is proportional to visited nodes (slope 1 on log-log)")
    ax.legend()
    save(fig, a.outdir, "fig4_time_vs_nodes")

    # ---------- Fig 5: ratio recursive / iterative ------------------------------------------
    piv = ok.pivot_table(index=["instance_id", "n"], columns="algorithm", values="time_s").dropna()
    if len(algos) == 2 and len(piv):
        piv["ratio"] = piv["DFS_recursive"] / piv["DFS_iterative"]
        fig, ax = plt.subplots(figsize=(8, 5))
        big = piv[piv["DFS_iterative"] > 0.01]          # ignore sub-10 ms runs (timer noise)
        ns = sorted(big.index.get_level_values("n").unique())
        if ns:
            ax.boxplot([big.xs(n, level="n").ratio.values for n in ns])   # works on all matplotlib versions
            ax.set_xticks(range(1, len(ns) + 1))
            ax.set_xticklabels(ns)
            ax.axhline(1, color="k", ls="--", lw=1)
            ax.set_xlabel("Number of items n")
            ax.set_ylabel("time(recursive) / time(iterative)")
            ax.set_title("Speed ratio (>1: iterative faster).  Runs < 10 ms excluded (timer noise)")
            save(fig, a.outdir, "fig5_ratio_recursive_over_iterative")
        else:
            plt.close(fig)

    # ---------- Fig 6: memory (recursion depth / stack size) --------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    for alg in algos:
        s = ok[ok.algorithm == alg].groupby("n").max_stack.max()
        ax.plot(s.index, s.values, MRK[alg] + "-", color=COL[alg],
                label=("max recursion depth" if alg == "DFS_recursive" else "max explicit-stack size") +
                      " - " + LBL[alg])
    ax.plot(sizes, [n + 1 for n in sizes], "k--", label="n + 1  (theory, O(n))")
    ax.set_xlabel("Number of items n")
    ax.set_ylabel("Max frames held at once")
    ax.set_title("Space usage: linear in n for both versions")
    ax.legend(fontsize=9)
    save(fig, a.outdir, "fig6_memory_depth_stack")

    # ---------- Fig 7: time by family for the largest size solved by both --------------------
    if len(both_ok):
        nmax = both_ok.index.get_level_values("n").max()
        sub = both_ok.xs(nmax, level="n").groupby("family").mean()
        fig, ax = plt.subplots(figsize=(10, 5))
        x = np.arange(len(sub))
        for j, alg in enumerate(algos):
            ax.bar(x + (j - 0.5) * 0.4, sub[alg], 0.4, color=COL[alg], label=LBL[alg])
        ax.set_xticks(x)
        ax.set_xticklabels(sub.index, rotation=40, ha="right")
        ax.set_yscale("log")
        ax.set_ylabel("Mean execution time (s, log scale)")
        ax.set_title(f"Time per family at n = {nmax}  (instances solved by both)")
        ax.legend()
        save(fig, a.outdir, "fig7_time_by_family")

    # ---------- Table: solved / timeout / skipped per n and algorithm -------------------------
    t = (df.groupby(["n", "algorithm"]).status.value_counts().unstack(fill_value=0)
           .reindex(columns=["OK", "TIMEOUT", "SKIPPED"], fill_value=0).reset_index())
    t["total"] = t[["OK", "TIMEOUT", "SKIPPED"]].sum(axis=1)
    tm = ok.groupby(["n", "algorithm"]).time_s.agg(["mean", "max"]).reset_index()
    t = t.merge(tm, on=["n", "algorithm"], how="left")
    t.to_csv(os.path.join(a.outdir, "summary_table.csv"), index=False)
    cells = [[int(r.n), LBL[r.algorithm], f"{int(r.OK)}/{int(r.total)}", int(r.TIMEOUT), int(r.SKIPPED),
              "-" if pd.isna(r["mean"]) else f"{r['mean']:.4g}",
              "-" if pd.isna(r["max"]) else f"{r['max']:.4g}"] for _, r in t.iterrows()]
    fig, ax = plt.subplots(figsize=(10, 0.4 * len(cells) + 1.2))
    ax.axis("off")
    tb = ax.table(cellText=cells, loc="center", cellLoc="center",
                  colLabels=["n", "Algorithm", "Solved", "TIMEOUT", "SKIPPED", "Mean time (s)", "Max time (s)"])
    tb.auto_set_font_size(False)
    tb.set_fontsize(9)
    tb.scale(1, 1.3)
    ax.set_title("Summary: solved instances, timeouts and execution times")
    save(fig, a.outdir, "fig8_summary_table")

    # correctness report
    print("\nCorrectness: feasible all =", bool(ok.feasible.all()),
          "| matches DP all =", bool(ok.matches_dp.dropna().all()))
    # equal node counts for both versions?
    nd = ok.pivot_table(index="instance_id", columns="algorithm", values="nodes").dropna()
    if len(algos) == 2:
        print("Same node count for both versions on every instance:", bool((nd.iloc[:, 0] == nd.iloc[:, 1]).all()))


if __name__ == "__main__":
    import matplotlib.ticker  # noqa
    main()
