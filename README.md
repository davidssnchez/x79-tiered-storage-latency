# Tiered Storage & Windows Kernel-Level Latency Optimization

An empirical systems-engineering study evaluating how far **end-to-end 64 KB storage alignment, PCIe/driver-level unlocks, Windows kernel tuning, and thermal/power re-engineering** can reduce I/O and scheduling latency on a **432 €** salvaged X79 testbed (server-grade Ivy Bridge-EP CPU paired with a budget X79 board and an RDNA 1 GPU).

> **Key Measured Results:** `4K Q1T1 Random Read: 0.66 → 360.64 MB/s (546×)` | `Seq Read Q8T1: 565.81 → 8,693.44 MB/s (15.4×)` | `Max Global DPC: 683.1 µs (PrimoCache rxfcv.sys: 44.3 µs)` | `GPU Hotspot: 95 °C → 69–73 °C (up to 146 W)`

---

## Problem, Hypothesis & Scope

* **Problem:** Salvaged legacy platforms with mechanical storage suffer from three compounding bottlenecks: severe random-access HDD stalls, modest single-thread CPU IPC amplified by kernel DPC/timer overhead, and artificial driver/thermal limits (blocked Resizable BAR on RDNA 1, bare-die thermal paste pump-out, and 135 W power-limit throttling).
* **Hypothesis:** Aligning the storage stack end-to-end at **64 KB** (NTFS cluster, Storage Spaces interleave, and kernel block-cache size) behind a RAM/SSD cache hierarchy—combined with native BIOS + NimeZ ReBAR unlocking, MSI interrupt prioritization, and thermal/power re-engineering—can deliver flash-exceeding I/O throughput for active working sets and sub-millisecond kernel latency at a fraction of modern hardware cost (**11.11 €/TB** for the 9 TB mechanical pool; **100 €** for 3× 3 TB HDDs).
* **What Is Measured:** Unbuffered storage throughput across raw mechanical L3 vs. L1-cached active working sets (`CrystalDiskMark 9.0.1`, 8 GiB), kernel ISR/DPC execution latency under load (`LatencyMon v7.40`), sustained GPU thermal/power telemetry (`GPU-Z Sensor Logs`), and read-only OS/firmware audits (`PowerShell`, `bcdedit`, `CPU-Z`, `GPU-Z`).

---

## System Architecture

The storage subsystem isolates OS and persistent shader caches on NVMe flash while masking a 9 TB mechanical array (`MonsterRAID`, volume `M:`) behind a **64 KB end-to-end aligned** three-tier cache hierarchy. While the Xeon E5-2667 v2 natively supports quad-channel memory, the budget **Jginyue X79M-G ARGB V1.2** motherboard constrains the platform to **dual-channel DDR3-1600 CL11 (25.6 GB/s max)**.

```mermaid
flowchart LR
    Workload["Application / OS I/O"] --> NVMe["OS & Persistent Shader Cache<br/>1 TB PCIe NVMe SSD<br/>(MSI Priority: High)"]
    Workload --> Filter["Kernel Block Filter (PrimoCache)<br/>64 KB Block Size | 44.3 µs Max DPC"]
    subgraph Aligned["64 KB End-to-End Aligned Storage Path (M:)"]
        direction LR
        Filter --> L1["L1 Read/Write Cache<br/>40 GB DDR3-1600 CL11 ECC<br/>(Board-Limited Dual-Channel: 25.6 GB/s)"]
        L1 -. "L1 Miss" .-> L2["L2 Read-Only Cache<br/>914.4 GB SATA SSD<br/>(Zero-Write Wear Protection)"]
        L2 -. "L2 Miss" .-> L3["L3 Active Pool: MonsterRAID (9 TB Raw)<br/>3x 3 TB 7200 RPM HDDs<br/>(Storage Spaces: 3-Col, 64 KB Interleave, 64 KB NTFS)"]
    end
```

*Detailed subsystem breakdown: [`docs/architecture.md`](docs/architecture.md) | Hardware BOM & mods: [`docs/hardware.md`](docs/hardware.md).*

---

## Measured Results

| Subsystem | Metric | Baseline / Stock | Optimized State | Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **Platform Economics** | Total BOM / L3 Mechanical Pool | — | **432 €** total / **11.11 €/TB** (100 € for 9 TB HDDs) | [`docs/hardware.md`](docs/hardware.md) |
| **PCIe Addressing** | Resizable BAR / Mapped VRAM | Blocked (Stock Driver Whitelist) | **Enabled — 6 GB** (Native BIOS + NimeZ Pro 25.Q1) | [`gpuz-main-rebar.png`](docs/images/gpuz-main-rebar.png) |
| **Storage — Seq Read** | SEQ1M Q8T1 (8 GiB on `M:`) | 565.81 MB/s (L3 Raw HDD Pool) | **8,693.44 MB/s** (**15.4×**, L1 RAM Hit) | [`cdm_l1_primocache_active.png`](benchmarks/results/cdm_l1_primocache_active.png) |
| **Storage — Seq Write** | SEQ1M Q8T1 (8 GiB on `M:`) | 543.46 MB/s (L3 Raw HDD Pool) | **14,020.17 MB/s** (**25.8×**, 10s Defer-Write) | [`cdm_l1_primocache_active.png`](benchmarks/results/cdm_l1_primocache_active.png) |
| **Storage — Rand Read** | RND4K Q1T1 (8 GiB on `M:`) | 0.66 MB/s (L3 Raw HDD Pool) | **360.64 MB/s** (**546×**, L1 RAM Hit) | [`storage_benchmarks.csv`](benchmarks/results/storage_benchmarks.csv) |
| **Storage — Rand Read** | RND4K Q32T1 (8 GiB on `M:`) | 3.92 MB/s (L3 Raw HDD Pool) | **493.66 MB/s** (**126×**, L1 RAM Hit) | [`storage_benchmarks.csv`](benchmarks/results/storage_benchmarks.csv) |
| **Kernel Scheduling** | Max Global DPC / ISR (~5 min) | — | **683.1 µs** (`ntoskrnl.exe`) / **97.4 µs** (`USBPORT.SYS`) | [`latencymon_main.png`](benchmarks/results/latencymon_main.png) |
| **Driver Overhead** | PrimoCache / GPU / NVMe Max DPC | — | **44.3 µs** (`rxfcv.sys`) / **54.7 µs** (`amdkmdag.sys`) / **54.1 µs** (`stornvme.sys`) | [`latencymon_drivers_storage_gpu.png`](benchmarks/results/latencymon_drivers_storage_gpu.png) |
| **GPU Thermals & Power** | Sustained Hotspot / Peak Chip Power | 95 °C (Stock Paste) / 135 W cap | **69–73 °C** (PTM7950 + Deshroud) / **146 W** peak (150 W SPPT) | [`gpuz_log_session1.txt`](benchmarks/results/gpuz_log_session1.txt), [`session2.txt`](benchmarks/results/gpuz_log_session2.txt) |

### Visual Summary

![Tiered Storage Throughput Comparison](benchmarks/charts/storage_comparison.png)

![GPU Thermal & Power Telemetry](benchmarks/charts/gpu_thermals_power.png)

> **Scope Note on L1 Benchmarks:** The 8 GiB CrystalDiskMark working set fits entirely within the 40 GB L1 DDR3 ECC cache, demonstrating active working-set acceleration (bounded by dual-channel DDR3 bandwidth and kernel overhead). Cold/uncached reads fall back to the 3-column mechanical L3 baseline (~565 MB/s sequential, 0.66 MB/s 4K Q1T1), which scales nearly linearly across the three 7200 RPM spindles.

---

## Methodology

* **Unbuffered Storage Testing:** CrystalDiskMark 9.0.1 runs with unbuffered I/O (bypassing the Windows OS Page Cache) across 4 passes on an 8 GiB test file directly on `M:` (`MonsterRAID`). Because PrimoCache operates below NTFS as a kernel block-filter driver (`rxfcv.sys`), pausing and resuming the cache task cleanly isolates L1 block-cache throughput against raw 3-column mechanical L3 throughput.
* **Kernel Latency Verification:** `LatencyMon v7.40` was executed for ~5 minutes to verify real-time scheduling headroom (`useplatformclock No`, `disabledynamictick Yes`) and per-driver DPC execution overhead under MSI interrupt prioritization (`High` on GPU and NVMe, `Normal` on SATA AHCI).
* **GPU Steady-State Telemetry:** Because the PTM7950/UTP-8 thermal rebuild and fan deshroud are permanently installed, post-mod thermal resistance and expanded power headroom (150 W SPPT) are validated via 1-second polling `GPU-Z` sensor logs against the documented stock baseline (95 °C Hotspot / 135 W limit).

*Full testing protocol: [`benchmarks/methodology.md`](benchmarks/methodology.md).*

---

## Reproducing It (Scripts & Configs)

* [`scripts/setup-storage-pool.ps1`](scripts/setup-storage-pool.ps1) — Provisions the 3-column Windows Storage Spaces Simple volume (`MonsterRAID`) with `-Interleave 65536` (64 KB) and 64 KB NTFS cluster formatting.
* [`scripts/configure-timers.ps1`](scripts/configure-timers.ps1) — Audits Windows boot clock settings (`bcdedit /enum`) in read-only mode and optionally removes explicit `useplatformclock` overrides while setting `disabledynamictick yes`.
* [`scripts/plot-benchmarks.py`](scripts/plot-benchmarks.py) — Parses `benchmarks/results/storage_benchmarks.csv` and raw GPU-Z sensor logs to generate the charts in `benchmarks/charts/` (dependencies in [`requirements.txt`](requirements.txt)).
* [`docs/config/rx5600xt-150w-sppt.mpt`](docs/config/rx5600xt-150w-sppt.mpt) — Exported MorePowerTool Soft Power Play Table (135 W → 150 W envelope).

---

## Risks, Tradeoffs & Rejected Approaches

Full architectural rationale and hardware triage logs are documented in [`docs/decisions/`](docs/decisions/) and [`docs/lessons-learned.md`](docs/lessons-learned.md):

* **Zero Redundancy on Striped L3 Pool (`Simple` / RAID 0):** Any single-drive failure in the 3× 3 TB pool destroys the active volume. *Mitigation:* Strictly restricted to reproducible/re-downloadable workloads; irreplaceable data stays off `M:`.
* **Aggressive SPPT Undervolting Rejected (Unstable):** Lowering the GPU core voltage ceiling caused driver timeouts under transient load swings. Reverted in favor of a permanent thermal rebuild (PTM7950 + UTP-8) and raising the sustained power limit from **135 W to 150 W**.
* **Invasive UEFI DXE Modding Avoided:** Auditing the Jginyue X79M-G BIOS revealed native `Above 4G Decoding` and `Resizable BAR` flags, eliminating the bricking risk of external SPI ROM flashing once paired with NimeZ drivers.
* **Defer-Write Consistency:** The 10-second RAM write-deferral window improves burst write absorption (shown in the 14,020 MB/s SEQ write burst) but introduces a 10-second power-loss risk and conflicts with `DirectStorage`/`BypassIO`. Disabled for those APIs; critical writes stay on NVMe.
* **Deprecated Dynamic Disks & Volatile RAMDisk Shader Caches Rejected:** Replaced LDM with PowerShell Storage Spaces, and kept DirectX/Vulkan shader caches persistent on NVMe to avoid cold-boot recompilation stalls.

---

## Repository Structure

```text
.
├── README.md                  # Problem, architecture, measured results, methodology, risks
├── LICENSE                    # MIT License
├── requirements.txt           # Python dependencies (pandas, matplotlib, numpy)
├── docs/
│   ├── hardware.md            # Full BOM (432 €), physical mods, and platform constraints
│   ├── architecture.md        # Storage, PCIe/ReBAR, and kernel-level dataflow
│   ├── decisions/             # Architecture Decision Records (ADR-001 to ADR-004)
│   ├── lessons-learned.md     # Hardware triage, failed hypotheses, and root-cause fixes
│   └── images/                # Verification screenshots (GPU-Z, CPU-Z, PrimoCache, MSI Util)
├── scripts/                   # PowerShell provisioning, timer audit/tuning, Python plotting
├── configs/                   # Exported MorePowerTool SPPT profile (.mpt)
└── benchmarks/
    ├── methodology.md         # Testing protocol (CrystalDiskMark, LatencyMon, GPU-Z)
    ├── results/               # Raw CSV/TXT telemetry, system audit, and benchmark captures
    └── charts/                # Automated Matplotlib visualizations
```

## License

This project is licensed under the MIT License — see [`LICENSE`](LICENSE) for details.
