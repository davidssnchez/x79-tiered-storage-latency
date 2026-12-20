# Benchmark Methodology & Verification Protocol

This document details the exact testing and verification procedures used to validate storage tiering, kernel scheduling latency, and GPU thermal/power behavior on the X79 testbed.

---

## 1. Platform & Baseline Verification

Before running performance tests, hardware topology, storage alignment, and Windows boot timers were verified via read-only inspection and archived in `benchmarks/results/system_audit.txt` and `docs/images/`:

* **CPU, Board & Memory (`CPU-Z`):** Confirmed Intel Xeon E5-2667 v2 (8C/16T), Jginyue X79M-G ARGB V1.2 (PCIe 3.0 x16 @ 8.0 GT/s), and 64 GB Dual-Channel DDR3-1600 CL11 ECC (`11-11-11-28 2T`).
* **PCIe Resizable BAR (`GPU-Z`):** Confirmed `Resizable BAR: Enabled` (6144 MB GDDR6, PCIe 3.0 x16) via native BIOS flags (`Above 4G Decoding` + `ReBAR`) combined with NimeZ community drivers (`Pro 25.Q1 Beta`).
* **Storage Alignment (`PowerShell`):** Verified 1:1:1 alignment across all three layers:
  * Storage Spaces virtual disk `MonsterRAID`: `Simple` layout, `NumberOfColumns = 3`, `Interleave = 65536` (64 KB).
  * NTFS volume `M:`: `Bytes Per Cluster = 65536` (64 KB).
  * PrimoCache 4.4.1 task: `64 KB` block size, `40 GB` L1 RAM (Read/Write), `914.43 GB` L2 SATA SSD (Read-Only), `10 s` Defer-Write, boot Prefetch enabled.
* **Kernel Timers & Interrupts (`bcdedit` & `MSI Utility V3`):** Confirmed `useplatformclock No`, `disabledynamictick Yes`, and MSI mode with `High` priority on both the GPU and NVMe controller (`Normal` on SATA AHCI).

---

## 2. Tiered Storage Benchmark (`CrystalDiskMark 9.0.1`)

### Isolating OS Page Cache vs. Kernel Block Cache
CrystalDiskMark executes unbuffered I/O by default on Windows, bypassing the **Windows OS Page Cache**. Because PrimoCache operates below the NTFS layer as a kernel block-filter driver (`rxfcv.sys`), toggling the PrimoCache task cleanly isolates L1 block-cache performance from raw mechanical L3 performance.

### Test Protocol
* **Target Volume:** `M:` (`MonsterRAID`, 8.2 TB usable).
* **Parameters:** `4 passes`, `8 GiB` test file size (fits within the 40 GB L1 RAM tier to characterize active working-set acceleration), default `SEQ1M Q8T1`, `SEQ1M Q1T1`, `RND4K Q32T1`, and `RND4K Q1T1` profiles.
* **Baseline Run (L3 Raw Pool):** Pause PrimoCache (both Read and Write caching paused) and run `All`. Save screenshot to `benchmarks/results/cdm_l3_raw_paused.png`.
* **Optimized Run (L1 Active):** Resume PrimoCache and repeat the exact `8 GiB` test on `M:`. Save screenshot to `benchmarks/results/cdm_l1_primocache_active.png` and transcribe all metrics into `benchmarks/results/storage_benchmarks.csv`.

---

## 3. Kernel DPC & ISR Latency (`LatencyMon v7.40`)

To verify that legacy X79 hardware, NimeZ GPU drivers, and the PrimoCache kernel filter do not introduce scheduling stalls:

1. Launch `LatencyMon v7.40` (Home Edition) and run continuously for **~5 minutes** (`00:04:53` recorded).
2. Capture the `Main` summary (`latencymon_main.png`) to record current/highest interrupt-to-process latency, highest ISR routine execution time, and highest DPC routine execution time.
3. Capture the `Drivers` tab sorted by highest execution time (`latencymon_drivers_top.png` and `latencymon_drivers_storage_gpu.png`) to isolate per-driver overhead for `ntoskrnl.exe`, `dxgkrnl.sys`, `storport.sys`, `amdkmdag.sys`, `stornvme.sys`, `rxfcv.sys`, and `storahci.sys`.

---

## 4. GPU Thermal & Power Telemetry (`GPU-Z Sensor Log`)

Because the Honeywell PTM7950 PCM application, Upsiren UTP-8 putty, and fan deshroud are permanently installed, post-mod thermal stability and expanded power headroom (150 W SPPT) are validated as steady-state telemetry against the documented stock baseline (**95 °C Hotspot** at **135 W**):

1. Enable `Log to file` in `GPU-Z → Sensors` (1-second polling interval) across two real-world 3D load sessions (`gpuz_log_session1.txt` and `gpuz_log_session2.txt`).
2. Filter active load samples (`GPU Load >= 50%`) to report peak and median **GPU Core**, **GPU Hotspot**, **Memory/VRM temperatures**, and **GPU Chip Power Draw (W)**.
3. Note: Because the stock GPU shroud fans were replaced by motherboard/case-header fans (deshroud mod), `Fan Speed (RPM)` reads `0` in GPU-Z telemetry by design.

---

## 5. Reproducible Chart Generation

All charts embedded in the root `README.md` are generated directly from the archived raw data:

```bash
pip install -r requirements.txt
python scripts/plot-benchmarks.py
```

Output figures are written to `benchmarks/charts/storage_comparison.png` and `benchmarks/charts/gpu_thermals_power.png`.
