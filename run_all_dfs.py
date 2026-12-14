"""
Run Recursive DFS and Iterative DFS on ALL knapsack_nXXXX folders.

Usage:
    python run_all_dfs.py <data_dir> [--timeout 10] [--per-family 3] [--repeats 3]

Policy (as required by the project: report timeouts, never estimate):
  * every instance gets a hard time limit (--timeout seconds)
  * if an algorithm times out on ALL sampled instances of a size, that size is
    marked TIMEOUT and all larger sizes are marked SKIPPED for that algorithm
    (2^n only grows with n)
  * correctness is checked against DP bottom-up when it is affordable
    (n*W <= DP_LIMIT), and against the other DFS version otherwise
"""
import argparse
import glob
import os
import re
import sys
import threading
import time
import tracemalloc

import pandas as pd

from knapsack_dfs import dfs_recursive, dfs_iterative, dp_reference, Timeout

DP_LIMIT = 2 * 10**8          # max n*W for which we compute the DP reference
ALGOS = {"DFS_recursive": dfs_recursive, "DFS_iterative": dfs_iterative}


def call_with_big_stack(fn, *args, **kw):
    """Run fn directly when n is small; otherwise in a thread with a large C stack
    (tries 256 -> 128 -> 64 -> 32 -> 16 MB because Windows may refuse big sizes)."""
    n = len(args[0])
    if n <= 900:                              # default recursion limit is enough
        return fn(*args, **kw)
    out = {}

    def target():
        try:
            out["res"] = fn(*args, **kw)
        except BaseException as e:           # noqa
            out["err"] = e

    old = threading.stack_size()
    started = False
    for mb in (256, 128, 64, 32, 16):
        try:
            threading.stack_size(mb * 1024 * 1024)
            t = threading.Thread(target=target)
            t.start()
            started = True
            break
        except (ValueError, RuntimeError):
            continue
    threading.stack_size(old)
    if not started:                           # last resort: run in the main thread
        return fn(*args, **kw)
    t.join()
    if "err" in out:
        raise out["err"]
    return out["res"]


def run_once(fn, w, v, W, timeout):
    sys.setrecursionlimit(len(w) + 1000)
    t0 = time.perf_counter()
    res = call_with_big_stack(fn, w, v, W, deadline=t0 + timeout)
    return res, time.perf_counter() - t0


def measure(fn, w, v, W, timeout, repeats):
    """Returns (status, result_tuple, avg_time). Repeats only when a run is fast (<0.5 s)."""
    try:
        res, t = run_once(fn, w, v, W, timeout)
    except Timeout:
        return "TIMEOUT", None, None
    except (RecursionError, MemoryError) as e:
        return type(e).__name__, None, None
    times = [t]
    if t < 0.5:
        for _ in range(repeats - 1):
            times.append(run_once(fn, w, v, W, timeout)[1])
    return "OK", res, sum(times) / len(times)


def peak_memory(fn, w, v, W, timeout):
    """Peak Python heap (tracemalloc) of one run, in KiB (heap only: call-stack frames not included)."""
    tracemalloc.start()
    try:
        run_once(fn, w, v, W, timeout)
        return tracemalloc.get_traced_memory()[1] / 1024
    except Exception:                         # noqa
        return None
    finally:
        tracemalloc.stop()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--per-family", type=int, default=3, help="instances per family and per size")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--out", default="results_dfs")
    ap.add_argument("--no-skip", action="store_true", help="keep testing larger sizes even after a full TIMEOUT")
    a = ap.parse_args()

    folders = sorted(glob.glob(os.path.join(a.data_dir, "knapsack_n*")),
                     key=lambda p: int(re.search(r"n(\d+)$", p).group(1)))
    dead = {name: False for name in ALGOS}    # True once an algorithm collapsed on a size
    rows = []

    for folder in folders:
        n = int(re.search(r"n(\d+)$", folder).group(1))
        tag = os.path.basename(folder).replace("knapsack_", "")
        inst = pd.read_csv(os.path.join(folder, f"instances_{tag}.csv"))
        items = pd.read_csv(os.path.join(folder, f"items_{tag}.csv"))
        groups = {k: g.sort_values("item_index") for k, g in items.groupby("instance_id")}
        sample = inst.groupby("family").head(a.per_family)
        print(f"\n=== n={n}: {len(sample)} instances ===", flush=True)

        size_status = {name: [] for name in ALGOS}
        for _, r in sample.iterrows():
            g = groups[r.instance_id]
            w, v, W = g.weight.tolist(), g.profit.tolist(), int(r.capacity)
            ref = dp_reference(w, v, W) if n * W <= DP_LIMIT else None
            vals = {}
            for name, fn in ALGOS.items():
                if dead[name]:
                    rows.append(dict(instance_id=r.instance_id, family=r.family, n=n, capacity=W,
                                     algorithm=name, status="SKIPPED"))
                    continue
                st, res, t = measure(fn, w, v, W, a.timeout, a.repeats)
                row = dict(instance_id=r.instance_id, family=r.family, n=n, capacity=W,
                           algorithm=name, status=st)
                size_status[name].append(st)
                if st == "OK":
                    val, sel, nodes = res[0], res[1], res[2]
                    vals[name] = val
                    row.update(value=val, n_selected=len(sel), selected=" ".join(map(str, sel)),
                               time_s=t, nodes=nodes,
                               max_stack=res[3] if len(res) > 3 else n + 1,
                               feasible=sum(w[i - 1] for i in sel) <= W
                               and sum(v[i - 1] for i in sel) == val,
                               matches_dp=(val == ref) if ref is not None else None)
                rows.append(row)
            if len(vals) == 2:                # cross-check when no DP reference
                for row in rows[-2:]:
                    if row.get("matches_dp") is None and row["status"] == "OK":
                        row["matches_dp"] = vals["DFS_recursive"] == vals["DFS_iterative"]

        # peak memory on one instance of this size (only if the algorithm finished it)
        first = sample.iloc[0]
        g = groups[first.instance_id]
        w, v, W = g.weight.tolist(), g.profit.tolist(), int(first.capacity)
        for name, fn in ALGOS.items():
            sts = size_status[name]
            if sts and all(s == "OK" for s in sts[:1]):
                mem = peak_memory(fn, w, v, W, a.timeout)
                for row in rows:
                    if row["n"] == n and row["algorithm"] == name and row["instance_id"] == first.instance_id:
                        row["peak_heap_kib"] = mem
            if sts and all(s != "OK" for s in sts) and not a.no_skip:
                dead[name] = True
            ok = [s for s in sts if s == "OK"]
            print(f"  {name:14s}: {len(ok)}/{len(sts)} solved", flush=True)

        pd.DataFrame(rows).to_csv(a.out + "_raw.csv", index=False)   # save progress each size
        if all(dead.values()):
            print("Both algorithms collapsed -> remaining sizes skipped.")

    df = pd.DataFrame(rows)
    df.to_csv(a.out + "_raw.csv", index=False)
    ok = df[df.status == "OK"]
    summary = (df.groupby(["n", "algorithm"])
                 .agg(instances=("status", "size"),
                      solved=("status", lambda s: (s == "OK").sum()),
                      timeouts=("status", lambda s: (s == "TIMEOUT").sum()),
                      skipped=("status", lambda s: (s == "SKIPPED").sum()))
                 .join(ok.groupby(["n", "algorithm"]).agg(
                       time_mean=("time_s", "mean"), time_max=("time_s", "max"),
                       nodes_mean=("nodes", "mean"), max_stack=("max_stack", "max"),
                       peak_heap_kib=("peak_heap_kib", "max"),
                       all_feasible=("feasible", "all"),
                       all_match=("matches_dp", lambda s: s.dropna().all())))
                 .reset_index())
    summary.to_csv(a.out + "_summary.csv", index=False)
    print("\n", summary.to_string(index=False))


if __name__ == "__main__":
    main()
