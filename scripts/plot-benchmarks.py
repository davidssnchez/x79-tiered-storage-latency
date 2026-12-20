import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

RESULTS_DIR = os.path.join("benchmarks", "results")
CHARTS_DIR = os.path.join("benchmarks", "charts")


def ensure_output_dir():
    if not os.path.exists(CHARTS_DIR):
        os.makedirs(CHARTS_DIR)


def find_column(df, keyword):
    """Finds a column whose name contains keyword (ignores GPU-Z encoding quirks)."""
    for col in df.columns:
        if keyword.lower() in col.lower():
            return col
    return None


def plot_storage_comparison():
    """Generates a log-scale bar chart comparing L3 Raw HDD vs. L1 PrimoCache."""
    csv_path = os.path.join(RESULTS_DIR, "storage_benchmarks.csv")
    if not os.path.exists(csv_path):
        print("[Skip] storage_benchmarks.csv not found.")
        return

    df = pd.read_csv(csv_path)

    labels = df["metric"].tolist()
    l3_vals = df["l3_raw_mb_s"].tolist()
    l1_vals = df["l1_cached_mb_s"].tolist()

    x = np.arange(len(labels))
    bar_width = 0.38

    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.bar(x - bar_width / 2, l3_vals, bar_width, label="L3 Raw HDD Pool (Cache Paused)", color="#7f8c8d")
    ax.bar(x + bar_width / 2, l1_vals, bar_width, label="L1 PrimoCache Active (40 GB RAM, 64 KB)", color="#2980b9")

    # Log scale makes both 0.66 MB/s and 14,020 MB/s clearly visible
    ax.set_yscale("log")
    ax.set_ylabel("Throughput (MB/s, log scale) — Higher is Better")
    ax.set_title("Storage Throughput on M: (CrystalDiskMark 8 GiB, Unbuffered I/O)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=25, ha="right")
    ax.legend()
    ax.grid(axis="y", which="both", linestyle="--", alpha=0.4)

    output_file = os.path.join(CHARTS_DIR, "storage_comparison.png")
    plt.tight_layout()
    plt.savefig(output_file, dpi=150)
    plt.close()
    print(f"[OK] Saved {output_file}")


def plot_gpu_thermals_and_power():
    """Reads GPU-Z sensor logs and plots Hotspot temperature & chip power under load."""
    log_path = os.path.join(RESULTS_DIR, "gpuz_log_session2.txt")
    if not os.path.exists(log_path):
        log_path = os.path.join(RESULTS_DIR, "gpuz_log_session1.txt")
    if not os.path.exists(log_path):
        print("[Skip] GPU-Z sensor log not found in benchmarks/results/.")
        return

    # GPU-Z logs use latin1 encoding and extra spaces in column headers
    df = pd.read_csv(log_path, encoding="latin1", skipinitialspace=True)
    df.columns = [c.strip() for c in df.columns]

    col_core = find_column(df, "GPU Temperature [")
    col_hotspot = find_column(df, "Hot Spot")
    col_power = find_column(df, "GPU Chip Power Draw")
    col_load = find_column(df, "GPU Load")

    # Convert to numeric safely
    for col in [col_core, col_hotspot, col_power, col_load]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Keep only active load samples (GPU Load >= 50%) so idle menus don't skew the chart
    active = df[df[col_load] >= 50].reset_index(drop=True)
    seconds = np.arange(len(active))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True)

    # Top plot: Temperatures vs. Stock 95 C baseline
    ax1.plot(seconds, active[col_hotspot], label="GPU Hotspot (PTM7950 + Deshroud)", color="#e74c3c", linewidth=1.5)
    ax1.plot(seconds, active[col_core], label="GPU Core Temp", color="#3498db", linewidth=1.5)
    ax1.axhline(95.0, color="#c0392b", linestyle="--", linewidth=1.2, label="Stock Paste Hotspot Baseline (95 °C)")
    ax1.set_ylabel("Temperature (°C)")
    ax1.set_title("RX 5600 XT Steady-State Thermal & Power Telemetry (Active Load >= 50%)")
    ax1.set_ylim(40, 105)
    ax1.legend(loc="upper right")
    ax1.grid(True, linestyle="--", alpha=0.4)

    # Bottom plot: Chip Power Draw vs. Stock 135 W & SPPT 150 W limits
    ax2.plot(seconds, active[col_power], label="GPU Chip Power Draw (W)", color="#27ae60", linewidth=1.5)
    ax2.axhline(135.0, color="#7f8c8d", linestyle="--", linewidth=1.2, label="Stock Power Limit (135 W)")
    ax2.axhline(150.0, color="#f39c12", linestyle=":", linewidth=1.5, label="SPPT Expanded Limit (150 W)")
    ax2.set_xlabel("Active Load Time (seconds)")
    ax2.set_ylabel("Power Draw (W)")
    ax2.legend(loc="lower right")
    ax2.grid(True, linestyle="--", alpha=0.4)

    output_file = os.path.join(CHARTS_DIR, "gpu_thermals_power.png")
    plt.tight_layout()
    plt.savefig(output_file, dpi=150)
    plt.close()
    print(f"[OK] Saved {output_file}")


def main():
    ensure_output_dir()
    plot_storage_comparison()
    plot_gpu_thermals_and_power()


if __name__ == "__main__":
    main()
