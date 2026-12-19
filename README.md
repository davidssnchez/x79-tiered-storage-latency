# Tiered Storage & Windows Kernel-Level Latency Optimization

An empirical systems-engineering study evaluating how far **end-to-end storage alignment, UEFI firmware patching, Windows kernel tuning, and thermal/power re-engineering** can reduce I/O and scheduling latency on a **432 €** budget testbed (a salvaged server-grade CPU paired with a budget consumer X79 board and an RDNA 1 GPU).

> **Project Status:** Hardware bring-up and initial configuration are in place. Controlled benchmarks (`fio`, LatencyMon, HWiNFO64, PresentMon) and Python percentile analysis are currently in progress.
>
> **Headline Results *(Pending Measurement)*:** `64K Random Read (L1/L2 vs. L3): [X] → [Y] MB/s` | `PrimoCache 4 KB vs. 64 KB DPC p99: [X] → [Y] µs` | `GPU Hotspot: 95 °C → [Y] °C` | `p99 Frametime: [X] → [Y] ms`

---

## Problem, Hypothesis & Scope

* **Problem:** Salvaged legacy platforms with mechanical storage suffer from three compounding bottlenecks: random-access HDD stalls, modest single-thread CPU IPC amplified by kernel DPC/timer overhead, and artificial firmware/bus limits (1 GB PCIe BAR cap, thermal throttling).
* **Hypothesis:** Aligning the storage stack end-to-end at **64 KB** (NTFS cluster, Storage Spaces interleave, and block-cache size) behind a RAM/SSD cache hierarchy—combined with UEFI DXE BAR unlocking and GPU undervolting—can deliver near-flash read throughput for active working sets and measurably lower tail latency ($p95$/$p99$) at a fraction of modern hardware cost (**11.11 €/TB** for the 9 TB mechanical pool alone; **100 €** for 3× 3 TB HDDs).
* **What Is Measured:** Tiered `fio` throughput/latency across working-set sizes, a direct **4 KB vs. 64 KB** PrimoCache block-size A/B test, baseline vs. post-tuning timer/DPC telemetry (`bcdedit`, `LatencyMon`), sustained GPU thermal/voltage logs and WHEA counts (`HWiNFO64`), and $p95$/$p99$ frametime variance (`PresentMon`).

---

## System Architecture

The storage subsystem isolates OS and persistent shader caches on NVMe flash while masking a 9 TB mechanical array behind a **64 KB end-to-end aligned** three-tier cache hierarchy. While the Xeon E5-2667 v2 natively supports quad-channel memory, the budget **Jginyue X79M-G** motherboard constrains the platform to **dual-channel DDR3-1600 (25.6 GB/s max)**.

```mermaid
flowchart LR
    Workload["Application / OS I/O"] --> NVMe["OS & Persistent Shader Cache<br/>1 TB PCIe NVMe SSD"]
    Workload --> Filter["Kernel Block Filter (PrimoCache)<br/>64 KB Block Size"]
    subgraph Aligned["64 KB End-to-End Aligned Storage Path"]
        direction LR
        Filter --> L1["L1 Read/Write Cache<br/>40 GB DDR3-1600 ECC<br/>(Board-Limited Dual-Channel: 25.6 GB/s)"]
        L1 -. "L1 Miss" .-> L2["L2 Read-Only Cache<br/>1 TB SATA SSD<br/>(Zero-Write Wear Protection)"]
        L2 -. "L2 Miss" .-> L3["L3 Active Pool (9 TB Raw)<br/>3x 3 TB 7200 RPM HDDs<br/>(Storage Spaces: 3-Col, 64 KB Interleave, 64 KB NTFS)"]
    end
```

*Detailed subsystem breakdown (planned): `docs/architecture.md`.*

---

## Results

| Subsystem | Metric | Baseline / Stock | Optimized State | Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **Platform Economics** | Total BOM / L3 Mechanical Pool | — | **432 €** total / **11.11 €/TB** (100 € for 9 TB HDDs) | [`docs/hardware.md`](docs/hardware.md) |
| **PCIe Addressing** | Mapped GPU BAR Window | 1 GB (vBIOS limit) | **6 GB** (64-bit MMIO) | *Pending GPU-Z* |
| **Storage I/O (Tiered)** | 64K Rand Read (L1 / L2 / L3) | *Pending (Cache Paused)* | *Pending (10 GB / 100 GB / Cold L3)* | *Pending CSV* |
| **Block Alignment A/B** | DPC Latency (4 KB vs. 64 KB block) | *Pending (4 KB Block)* | *Pending (64 KB Block)* | *Pending CSV* |
| **Kernel Scheduling** | Max DPC Execution Latency | *Pending (Baseline)* | *Pending (Post-Tuning)* | *Pending CSV* |
| **GPU Thermals** | Sustained Hotspot Temp | 95 °C (Stock Paste) | *Pending HWiNFO64 CSV* | *Pending CSV* |
| **Frame Pacing** | Frametime Variance (p99) | *Pending (Standard Queue)* | *Pending (Flip Model Q=1)* | *Pending CSV* |

---

## Methodology

* **Tiered Working-Set Sizing:** A single file size cannot expose a three-tier hierarchy. `fio` runs are segmented by working set: **~10 GB** (fits within 40 GB L1 RAM), **~100 GB** (spills past L1 into the 1 TB L2 SATA SSD), and **cold/bypassed pool runs** to characterize raw L3 mechanical throughput.
* **Isolating OS Page Cache vs. Block Cache (`direct=1`):** Benchmarks run with `fio --direct=1` to bypass the Windows OS Page Cache. Because PrimoCache operates below the filesystem as a kernel block-filter driver, `direct=1` cleanly isolates the L1/L2 block-cache layer without Windows RAM caching skewing results.
* **Core Hypothesis A/B (4 KB vs. 64 KB):** PrimoCache block size is directly compared at 4 KB vs. 64 KB under identical I/O loads to verify whether 64 KB alignment measurably reduces CPU metadata overhead and DPC spikes.
* **Repeatability & Dispersion:** Each benchmark is executed across **$N = 5$ runs** (reporting median, IQR/std, $p95$, and $p99$ rather than bare averages). Hardware/firmware changes already committed to the platform are validated as steady-state telemetry against stock limits.

*Full testing protocol (planned): `benchmarks/methodology.md`.*

---

## Reproducing It (Scripts & Configs)

All reproducible steps are versioned as scripts and exported profiles (currently being populated):

* `scripts/setup-storage-pool.ps1` — Provisions the 3-column Windows Storage Spaces Simple volume with `-Interleave 65536` (64 KB).
* `scripts/configure-timers.ps1` — Audits current Windows clock settings (`bcdedit /enum` and timer resolution) and removes any explicit `useplatformclock` override so Windows can use the CPU's Invariant TSC natively (null changes are recorded as valid results if Windows already defaults to TSC).
* `scripts/plot-benchmarks.py` — Parses raw CSV telemetry from `benchmarks/results/` and generates $p95$/$p99$ charts in `benchmarks/charts/` (dependencies listed in `requirements.txt`).
* `configs/` — Exported profiles for MorePowerTool (SPPT 950–970 mV cap, 180 A TDC, +50% Power Limit), PrimoCache task parameters, and swapchain tuning (`Flip Model` + `Waitable Swapchains`).

---

## Risks & Mitigations

* **Zero Redundancy on Striped L3 Pool (RAID 0 / Simple):** A single-drive failure in the 3× 3 TB Storage Spaces pool results in total loss of the active volume.
  * *Mitigation:* The L3 pool is strictly restricted to reproducible/re-downloadable workloads; non-reproducible data is kept off the striped array.
* **BIOS Bricking via UEFI DXE Injection (`ReBarDxe.ffs` / DSDT Patch):** Flashing a modified AMI UEFI ROM onto a budget X79 board risks bricking the motherboard.
  * *Mitigation:* Recovery requires a backup of the stock ROM image and an external **CH341A SPI hardware programmer** with an SOIC8 clip.
* **Defer-Write Data Consistency:** A 10-second RAM write-deferral window improves burst write absorption on mechanical disks but risks data loss on power failure or under `DirectStorage`/`BypassIO` APIs.
  * *Mitigation:* Defer-Write is disabled for `DirectStorage`/`BypassIO` workloads, and critical writes target the NVMe drive.

---

## Limitations & Rejected Approaches

Key architectural tradeoffs and approaches excluded by design (full ADRs planned in `docs/decisions/`):

* **S3 Sleep Permanently Lost:** Injecting `ReBarDxe.ffs` and patching the legacy X79 ACPI DSDT (`QWordMemory`) breaks ACPI S3 sleep/resume states. Accepted as a deliberate tradeoff for full 6 GB VRAM addressing.
* **Deprecated Dynamic Disks (LDM) Rejected:** Windows Dynamic Disks are deprecated by Microsoft and less resilient to power loss and metadata corruption. Replaced with PowerShell-provisioned Storage Spaces.
* **Volatile RAMDisk Rejected for Shader Caches (Architectural):** Hosting DirectX/Vulkan PSO shader caches in volatile RAM forces full shader recompilation after every cold boot; kept persistent on NVMe flash instead.
* **Software-Emulated INT8/DP4a Upscaling Rejected (Architectural, Unbenchmarked):** RDNA 1 (Navi 10) lacks dedicated matrix/DP4a units; falling back to FP32 emulation introduces substantial compute overhead and was excluded from latency-sensitive pipelines.

---

## Repository Structure

```text
.
├── README.md                  # Problem, architecture, results, methodology, risks
├── LICENSE                    # MIT License
├── requirements.txt           # Python dependencies for benchmark parsing & plotting
├── docs/
│   ├── hardware.md            # Full BOM (432 €), physical mods, and platform constraints
│   ├── architecture.md        # Storage, firmware/PCIe, and kernel-level dataflow
│   ├── decisions/             # Architecture Decision Records (ADRs)
│   └── lessons-learned.md     # Hardware triage, failed hypotheses, and root-cause fixes
├── scripts/                   # PowerShell provisioning, timer audit/tuning, Python plotting
├── configs/                   # Exported tool profiles (MPT, PrimoCache, Swapchain)
└── benchmarks/
    ├── methodology.md         # Controlled testing protocol (working sets, direct=1, N=5)
    ├── results/               # Raw telemetry exports (CSV/JSON)
    └── charts/                # Automated Matplotlib visualizations
```

## License

This project is licensed under the MIT License — see `LICENSE` for details.
