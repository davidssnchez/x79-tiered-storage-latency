import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

RESULTS_DIR = os.path.join("benchmarks", "results")
CHARTS_DIR = os.path.join("benchmarks", "charts")


def ensure_output_dir():
    """Creates benchmarks/charts/ if it does not exist."""
    if not os.path.exists(CHARTS_DIR):
        os.makedirs(CHARTS_DIR)


def compute_percentiles(values):
    """Returns median, p95, and p99 for a numeric array."""
    median = float(np.percentile(values, 50))
    p95 = float(np.percentile(values, 95))
    p99 = float(np.percentile(values, 99))
    return median, p95, p99


def plot_frametime_comparison():
    """
    Compares baseline vs. optimized PresentMon frametime CSVs.
    Expected files in benchmarks/results/:
      - presentmon_baseline.csv  (column: 'MsBetweenPresents')
      - presentmon_optimized.csv (column: 'MsBetweenPresents')
    """
    baseline_path = os.path.join(RESULTS_DIR, "presentmon_baseline.csv")
    optimized_path = os.path.join(RESULTS_DIR, "presentmon_optimized.csv")

    if not os.path.exists(baseline_path) or not os.path.exists(optimized_path):
        print("[Skip] Frametime CSVs not found in benchmarks/results/.")
        return

    df_base = pd.read_csv(baseline_path)
    df_opt = pd.read_csv(optimized_path)

    base_stats = compute_percentiles(df_base["MsBetweenPresents"].dropna())
    opt_stats = compute_percentiles(df_opt["MsBetweenPresents"].dropna())

    labels = ["Median (p50)", "p95", "p99"]
    x = np.arange(len(labels))
    bar_width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(x - bar_width / 2, base_stats, bar_width, label="Baseline (Standard Queue)", color="#7f8c8d")
    ax.bar(x + bar_width / 2, opt_stats, bar_width, label="Optimized (Flip Model Q=1)", color="#2980b9")

    ax.set_ylabel("Frametime (ms) — Lower is Better")
    ax.set_title("Frametime Tail Latency: Baseline vs. Optimized")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    output_file = os.path.join(CHARTS_DIR, "frametime_percentiles.png")
    plt.tight_layout()
    plt.savefig(output_file, dpi=150)
    plt.close()
    print(f"[OK] Saved {output_file}")


def plot_storage_tiers():
    """
    Plots 64K random read throughput across cache tiers (L1, L2, L3) with std deviation.
    Expected file in benchmarks/results/storage_tiers.csv with columns:
      tier, run, read_mb_s
    Example rows:
      L1 (10GB RAM),1,4200
      L2 (100GB SATA),1,510
      L3 (Cold HDD Pool),1,45
    """
    csv_path = os.path.join(RESULTS_DIR, "storage_tiers.csv")

    if not os.path.exists(csv_path):
        print("[Skip] storage_tiers.csv not found in benchmarks/results/.")
        return

    df = pd.read_csv(csv_path)

    tiers = []
    medians = []
    stds = []

    for tier_name, group in df.groupby("tier", sort=False):
        tiers.append(tier_name)
        medians.append(group["read_mb_s"].median())
        stds.append(group["read_mb_s"].std())

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(tiers, medians, yerr=stds, capsize=6, color=["#27ae60", "#2980b9", "#c0392b"])

    ax.set_ylabel("64K Random Read (MB/s) — Higher is Better")
    ax.set_title("Tiered Storage Throughput (fio --direct=1, N=5 Runs)")
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    output_file = os.path.join(CHARTS_DIR, "storage_tiers_throughput.png")
    plt.tight_layout()
    plt.savefig(output_file, dpi=150)
    plt.close()
    print(f"[OK] Saved {output_file}")


def main():
    ensure_output_dir()
    plot_frametime_comparison()
    plot_storage_tiers()


if __name__ == "__main__":
    main()
