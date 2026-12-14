"""
0/1 Knapsack - Exhaustive Search (DFS): recursive and iterative versions.
Usage:  python knapsack_dfs.py <data_dir> <n>      e.g.  python knapsack_dfs.py data 10
"""
import sys
import time
import pandas as pd

CHECK_EVERY = 1 << 14  # check the clock every 16384 nodes


class Timeout(Exception):
    pass


# ----------------------------------------------------------------------
# 1) Recursive DFS
#    State = (i, cur_w, cur_v) : decision on item i, current weight/value.
#    Two branches: exclude item i  /  include item i (only if it fits).
#    Base case: i == n  -> a leaf = one complete solution.
# ----------------------------------------------------------------------
def dfs_recursive(weights, values, W, deadline=None):
    n = len(weights)
    best = {"value": 0, "items": [], "nodes": 0}
    chosen = []  # shared path (backtracking) -> O(n) memory

    def explore(i, cur_w, cur_v):
        best["nodes"] += 1
        if deadline and best["nodes"] % CHECK_EVERY == 0 and time.perf_counter() > deadline:
            raise Timeout
        if i == n:                                   # leaf
            if cur_v > best["value"]:
                best["value"] = cur_v
                best["items"] = chosen.copy()
            return
        explore(i + 1, cur_w, cur_v)                 # branch 1: exclude
        if cur_w + weights[i] <= W:                  # branch 2: include
            chosen.append(i + 1)                     # 1-based index (as in CSV)
            explore(i + 1, cur_w + weights[i], cur_v + values[i])
            chosen.pop()                             # backtrack

    explore(0, 0, 0)
    return best["value"], best["items"], best["nodes"]


# ----------------------------------------------------------------------
# 2) Iterative DFS : explicit stack replaces the call stack.
#    Each stack entry = (i, cur_w, cur_v, path) where path is a linked list
#    (item_index, parent_path) -> O(1) extra memory per node instead of O(n).
#    Pushing "include" first and "exclude" last => exclude is popped first,
#    which reproduces exactly the same visiting order as the recursive version.
#    Stack size never exceeds n+1 entries.
# ----------------------------------------------------------------------
def dfs_iterative(weights, values, W, deadline=None):
    n = len(weights)
    stack = [(0, 0, 0, None)]
    best_v, best_path, nodes, max_stack = 0, None, 0, 1
    while stack:
        i, cur_w, cur_v, path = stack.pop()
        nodes += 1
        if deadline and nodes % CHECK_EVERY == 0 and time.perf_counter() > deadline:
            raise Timeout
        if i == n:
            if cur_v > best_v:
                best_v, best_path = cur_v, path
            continue
        if cur_w + weights[i] <= W:                  # include (pushed first)
            stack.append((i + 1, cur_w + weights[i], cur_v + values[i], (i + 1, path)))
        stack.append((i + 1, cur_w, cur_v, path))   # exclude (popped first)
        max_stack = max(max_stack, len(stack))
    items = []
    while best_path:                                 # rebuild solution from linked list
        items.append(best_path[0])
        best_path = best_path[1]
    return best_v, sorted(items), nodes, max_stack


# ----------------------------------------------------------------------
# Reference solver (DP bottom-up, 1-D) used ONLY to verify correctness
# ----------------------------------------------------------------------
def dp_reference(weights, values, W):
    dp = [0] * (W + 1)
    for w, v in zip(weights, values):
        for c in range(W, w - 1, -1):
            if dp[c - w] + v > dp[c]:
                dp[c] = dp[c - w] + v
    return dp[W]


# ----------------------------------------------------------------------
def run_one(fn, weights, values, W, timeout, repeats):
    """Average time over `repeats` runs; returns (status, value, items, avg_time, nodes)."""
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        try:
            res = fn(weights, values, W, deadline=t0 + timeout)
        except Timeout:
            return "TIMEOUT", None, None, None, None
        except RecursionError:
            return "RECURSION_ERROR", None, None, None, None
        times.append(time.perf_counter() - t0)
    return "OK", res[0], res[1], sum(times) / len(times), res[2]


def benchmark(data_dir, n, timeout=10.0, repeats=3, per_family=None):
    tag = f"{n:04d}"
    inst = pd.read_csv(f"{data_dir}/knapsack_n{tag}/instances_n{tag}.csv")
    items = pd.read_csv(f"{data_dir}/knapsack_n{tag}/items_n{tag}.csv")
    groups = {k: g.sort_values("item_index") for k, g in items.groupby("instance_id")}
    if per_family:                                   # optional sampling
        inst = inst.groupby("family").head(per_family)
    rows = []
    for _, r in inst.iterrows():
        g = groups[r.instance_id]
        w, v, W = g.weight.tolist(), g.profit.tolist(), int(r.capacity)
        ref = dp_reference(w, v, W)
        for name, fn in (("DFS_recursive", dfs_recursive), ("DFS_iterative", dfs_iterative)):
            st, val, sel, t, nodes = run_one(fn, w, v, W, timeout, repeats)
            ok = None
            if st == "OK":                           # value optimal AND selection consistent
                ok = (val == ref and sum(w[i - 1] for i in sel) <= W
                      and sum(v[i - 1] for i in sel) == val)
            rows.append(dict(instance_id=r.instance_id, family=r.family, n=n, algorithm=name,
                             status=st, value=val, time_s=t, nodes=nodes, correct=ok))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    d, n = sys.argv[1], int(sys.argv[2])
    df = benchmark(d, n)
    df.to_csv(f"results_dfs_n{n:04d}.csv", index=False)
    print(df.groupby("algorithm").agg(time_mean=("time_s", "mean"), nodes=("nodes", "mean"),
                                       correct=("correct", "mean"), runs=("status", "size")))
