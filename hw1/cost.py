"""Homework 1: turn metrics.json into fixed cost F, marginal cost c and cost per asset at N.

calculate_cost is copied from the course's code/common.py (lesson 05 cost model):
    c = rate * median(t_gen)
    F = rate * (startup_s + t_ready + idle_s)
    cost_per_asset(N) = F / N + c
"""
import argparse
import json
import math
import statistics
from pathlib import Path

from run import interval


def calculate_cost(startup_s, ready_s, latency_s, price_per_hour, counts=(1, 10, 100, 1000), idle_s=0.0):
    values = [startup_s, ready_s, *latency_s, price_per_hour, idle_s]
    if not latency_s or any(v is None or not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("Need finite nonnegative startup, readiness and latency measurements")
    rate = price_per_hour / 3600.0
    t_gen = statistics.median(latency_s)
    marginal = rate * t_gen
    fixed = rate * (startup_s + ready_s + idle_s)
    return {
        "price_per_hour": price_per_hour,
        "t_gen_median_s": t_gen,
        "marginal_compute_usd": marginal,
        "fixed_run_usd": fixed,
        "projected_compute_usd_per_asset": {str(n): fixed / n + marginal for n in counts},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("metrics", type=Path)
    p.add_argument("--price-per-hour", type=float, required=True, help="preemptible $/h for your GPU on the run date")
    p.add_argument("--stopped-at", help="UTC time you clicked Stop (adds the real billable/idle time)")
    a = p.parse_args()

    m = json.loads(a.metrics.read_text())
    ready_s = m["ready_wait_s"] if m["mode"] == "endpoint" else m["load_s"]
    result = {"lesson05_idle0": calculate_cost(m["startup_s"], ready_s, m["latency_s"], a.price_per_hour)}

    if a.stopped_at:
        lc = m["lifecycle"]
        idle_s = interval(lc["gen_finished_at"], a.stopped_at)
        billable_s = interval(lc["created_at"], a.stopped_at)
        result["actual"] = {
            "stopped_at": a.stopped_at,
            "idle_s": idle_s,
            "billable_s": billable_s,
            "run_cost_usd": a.price_per_hour / 3600 * billable_s,
        }

    out = a.metrics.with_name("cost.json")
    out.write_text(json.dumps(result, indent=2) + "\n")
    r = result["lesson05_idle0"]
    print(f"median t_gen       {r['t_gen_median_s']:.3f} s")
    print(f"marginal c         ${r['marginal_compute_usd']:.6f} / asset")
    print(f"fixed F            ${r['fixed_run_usd']:.6f} / run")
    for n, v in r["projected_compute_usd_per_asset"].items():
        print(f"cost/asset N={n:<5}  ${v:.6f}")
    if "actual" in result:
        x = result["actual"]
        print(f"actual billable    {x['billable_s']:.0f} s (idle {x['idle_s']:.0f} s) -> ${x['run_cost_usd']:.4f}")
    print(f"saved {out}")


if __name__ == "__main__":
    main()
