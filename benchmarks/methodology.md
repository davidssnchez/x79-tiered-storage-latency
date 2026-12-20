
# Benchmark Methodology & Testing Protocol

This document defines the controlled testing protocol used to evaluate storage tiering, block-size alignment, kernel timer behavior, GPU thermal/power stability, and frame pacing on the X79 testbed.

---

## 1. Test Environment & Pre-Conditions

* **Platform:** Intel Xeon E5-2667 v2 (8C/16T) | Jginyue X79M-G (Dual-Channel DDR3-1600 ECC, 64 GB) | MSI Mech OC RX 5600 XT (PTM7950 + UTP-8, 150 W SPPT, NimeZ ReBAR driver).
* **Storage Layout:** 1 TB PCIe NVMe (OS & persistent shader caches) | 1 TB SATA SSD (L2 Read-Only Cache) | 3× 3 TB 7200 RPM HDDs (L3 Storage Spaces Simple, 3 columns, 64 KB interleave, 64 KB NTFS cluster).
* **Control Conditions:**
  * Close non-essential background applications, overlays, and Windows Update/indexing tasks prior to each run.
  * Allow the system to reach ambient idle baseline before starting thermal runs.
  * Every automated benchmark is repeated across **N = 5 runs**. Results report **median, standard deviation (or IQR), p95, and p99** rather than bare averages.

---

## 2. Tiered Storage I/O (`fio`)

### Isolating OS Page Cache vs. Block Cache (`--direct=1`)
All `fio` workloads run with `--direct=1` (`FILE_FLAG_NO_BUFFERING` on Windows) to bypass the **Windows OS Page Cache**. Because PrimoCache operates below the filesystem as a kernel block-filter driver, `--direct=1` cleanly isolates L1/L2 block-cache behavior without Windows RAM caching skewing throughput or latency measurements.

### Working-Set Sizing Across Tiers
A single test file size cannot expose a three-tier hierarchy. Tests are executed from the root of the L3 volume (`D:\`) across three distinct working sets:

1. **L1 Tier (~10 GB working set):** Fits comfortably inside the 40 GB DDR3 ECC L1 RAM cache. Run once to warm the blocks, then execute `N = 5` measured runs.
2. **L2 Tier (~100 GB working set):** Exceeds the 40 GB L1 RAM capacity and spills into the 1 TB SATA SSD L2 read-only cache. Warm the working set, then execute `N = 5` measured runs.
3. **L3 Tier (Cold / Bypassed Pool):** Pause PrimoCache (or target uncached blocks) to measure raw 3-column mechanical HDD pool performance across `N = 5` runs.

### Reference `fio` Command (Windows)
Run inside `D:\` (adjust `--size` to `10G` for L1 or `100G` for L2):

```powershell
fio --name=randread_64k ^
    --filename=fio_test.bin ^
    --ioengine=windowsaio ^
    --direct=1 ^
    --rw=randread ^
    --bs=64k ^
    --iodepth=32 ^
    --numjobs=1 ^
    --size=10G ^
    --runtime=60 ^
    --time_based ^
    --group_reporting ^
    --output-format=json ^
    --output=benchmarks\results\fio_l1_run1.json
```

Aggregate the 5 runs per tier into `benchmarks/results/storage_tiers.csv` (`tier,run,read_mb_s`) for automated plotting.

---

## 3. Core Hypothesis A/B Test: 4 KB vs. 64 KB Cache Block Size

To empirically validate whether end-to-end **64 KB** alignment reduces metadata overhead and kernel interrupt latency compared to default **4 KB** cache blocks:

1. Configure the PrimoCache task with a **4 KB block size** (keeping L1 = 40 GB and L2 = 1 TB identical).
2. Run the `fio` 64K random read workload (`N = 5` runs) while simultaneously recording kernel DPC execution latency with **LatencyMon**.
3. Reconfigure PrimoCache to a **64 KB block size** (matching the 64 KB Storage Spaces interleave and 64 KB NTFS cluster).
4. Repeat the exact same `fio` + `LatencyMon` capture (`N = 5` runs).
5. Compare throughput, CPU utilization, and max/p99 DPC execution latency (µs) between both configurations.

---

## 4. Kernel Timers & DPC Latency (`bcdedit` & `LatencyMon`)

1. **Baseline Audit:** Execute `.\scripts\configure-timers.ps1` in read-only audit mode to record the initial BCD state (`useplatformclock`, `disabledynamictick`, `tscsyncpolicy`) and capture a 10–15 minute baseline `LatencyMon` report (both idle and under storage I/O load).
2. **Post-Tuning Capture:** If an explicit `useplatformclock` override is present (or `disabledynamictick` is unset), run `.\scripts\configure-timers.ps1 -Apply`, reboot, and repeat the 10–15 minute `LatencyMon` capture.
3. **Null-Delta Validity:** If Windows already defaults to the CPU's Invariant TSC (no `useplatformclock` override present), zero measurable delta from removing it is recorded as a valid empirical result.

---

## 5. GPU Thermals, Power Envelope & Stability (`HWiNFO64`)

Because the PTM7950/UTP-8 thermal conversion and deshroud are already permanently installed on the RX 5600 XT, thermal performance is validated as steady-state telemetry against the documented stock baseline (**95 °C Hotspot** at **135 W**):

1. Start **HWiNFO64** CSV logging at a 1000 ms polling interval.
2. Apply a sustained GPU compute/rendering load for **10–15 minutes** to reach full thermal soak.
3. Export the CSV to `benchmarks/results/hwinfo_gpu_sustained.csv` and verify:
   * Sustained **GPU Core** and **Hotspot** temperatures (°C).
   * Sustained **GPU Board Power** confirming the **150 W** SPPT power envelope without throttling.
   * **Windows Hardware Errors (WHEA) = 0** across the entire run.

---

## 6. Frame Pacing & Swapchain Variance (`PresentMon`)

To measure tail-latency improvements in frame delivery:

1. Select a deterministic, repeatable 60–90 second workload/scene.
2. **Baseline Capture:** Run with standard presentation queue / default V-Sync and export `benchmarks/results/presentmon_baseline.csv`.
3. **Optimized Capture:** Run the exact same 60–90 second path with **Flip Model + Waitable Swapchains (Max Frame Latency = 1)** and export `benchmarks/results/presentmon_optimized.csv`.
4. Extract `MsBetweenPresents` from both CSVs and compute **p50 (median), p95, and p99** frametimes.

---

## 7. Automated Analysis & Chart Generation

Once raw CSV files are placed in `benchmarks/results/`, install dependencies and generate all figures reproducibly:

```bash
pip install -r requirements.txt
python scripts/plot-benchmarks.py
```

Generated charts are saved to `benchmarks/charts/` and referenced directly in the root `README.md`.
