# Hardware Specification & System Constraints

This document details the physical Bill of Materials (BOM), component-level modifications, and architectural bottlenecks of the testbed platform. The system is built around salvaged enterprise and second-hand consumer hardware to evaluate how far software, firmware, and storage-hierarchy optimizations can mitigate legacy platform constraints under a strict budget.

## Bill of Materials (BOM)

| Subsystem | Component / Model | Key Specifications | Condition | Cost (€) |
| :--- | :--- | :--- | :--- | :--- |
| **CPU** | Intel Xeon E5-2667 v2 | Ivy Bridge-EP, 8C / 16T, up to 4.0 GHz, Invariant TSC | Used | 17 € |
| **Motherboard** | Jginyue X79M-G (Micro-ATX) | Dual-Channel DDR3, Legacy AMI UEFI *(replaced a faulty ZSUS X79, 30 €)* | Used | `[TBD]` |
| **Memory (L1 Cache)** | 64 GB (4×16 GB) DDR3-1600 ECC RDIMM | Registered ECC, Dual-Channel (25.6 GB/s max), tuned to CL10 (12.50 ns) | Used | `[TBD]` *(initial kit: 15 €)* |
| **GPU** | AMD Radeon RX 5600 XT (MSI Mech OC) | RDNA 1 (Navi 10, Device ID `0x731F`), 6 GB GDDR6 | Used | 70 € |
| **OS & Shader Drive** | 1 TB NVMe SSD (+ aftermarket heatsink) | PCIe NVMe, dedicated to OS and persistent DirectX/Vulkan shader cache | Used | 55 € |
| **L2 Cache Drive** | 1 TB SATA SSD | Dedicated L2 Read Cache (PrimoCache) | Used | `[TBD]` |
| **L3 Active Pool** | 3× 3 TB SATA HDDs (9 TB Raw) | 7200 RPM, Striped Array / Storage Spaces (64 KB alignment) | Used | `[TBD]` |
| **Cold Archive** | 1× 3 TB SATA HDD | 5400 RPM, isolated sequential archive drive | Used | `[TBD]` |
| **Power Supply** | Corsair 550 W | Dedicated 12V rail | New | 35 € |
| **Chassis & Cooling** | NOX ATX + Snowman 6-heatpipe Tower | 2× Corsair + 2× Molex fans; automotive butyl rubber sound-deadening | Used | 35 € |
| **Total System Cost** | — | **Cost per TB (Storage):** `[TBD] €/TB` | — | **`[TBD] €`** |

## Physical & Firmware Modifications

* **Platform Bring-Up & Hardware Triage:**  Jginyue X79M-G Micro-ATX board.
* **Acoustic & Rotational Vibration Damping:** Operating three 7200 RPM mechanical drives in a lightweight ATX chassis induces Rotational Vibration Interference (RVI), causing actuator head-realignment stalls and IOPS degradation. The chassis panels were lined with automotive butyl rubber sheets and the drives mechanically isolated to suppress harmonic resonance.
* **GPU Thermal Interface Re-engineering:** The stock MSI Mech cooler suffered from severe thermal paste pump-out, driving hotspot temperatures to 95 °C under load despite an earlier fan deshroud (Corsair/NOX fans) and 24 W/mK VRM pads. The core interface was replaced with Honeywell PTM7950 Phase Change Material (PCM) and Upsiren UTP-8 thermal putty on the GDDR6 modules, followed by a >50 °C burn-in cycle to minimize Bond Line Thickness (BLT).
* **Firmware & Power Delivery Tuning:**
  * **UEFI DXE Injection:** Patched the X79 BIOS image with `ReBarDxe.ffs` and modified the ACPI DSDT (`QWordMemory`) to bypass the GPU vBIOS 1 GB BAR limit.
  * **GPU Soft Power Play Tables (SPPT):** Applied a hard voltage ceiling (950–970 mV) with raised current/power limits (180 A TDC, +50% Power Limit, 1950–2000 MHz core) via MorePowerTool.

## Inherent Platform Constraints

Optimizations in this repository are bounded by the following hardware-level limitations:

1. **Memory Bandwidth Ceiling (25.6 GB/s):** Unlike native quad-channel X79 workstations, the Jginyue X79M-G operates strictly in Dual-Channel mode. Because 40 GB of RAM serves as the L1 storage cache, latency and signal integrity are critical; pushing DDR3 ECC modules to CL9 triggers silent bit-correction floods (WHEA errors), establishing CL10 (`tWR +2`) as the stability floor.
2. **Legacy PCIe BAR & ACPI Tradeoff:** The RX 5600 XT vBIOS advertises a maximum 1 GB BAR window on non-native platforms. Enabling full 6 GB 64-bit MMIO mapping via UEFI DXE injection breaks the legacy ACPI power-state chain, permanently sacrificing S3 Sleep support.
3. **Lack of Hardware Matrix/INT8 Acceleration:** The RDNA 1 (Navi 10) architecture lacks dedicated DP4a/INT8 matrix units. Software-emulated AI upscaling paths (e.g., FP32 fallback) incur a >6 ms per-frame compute penalty and are excluded from latency-sensitive workloads.
4. **Single-Thread CPU Overhead:** The Ivy Bridge-EP architecture has modest single-thread IPC by modern standards, making kernel DPC latency, timer query overhead (HPET vs. Invariant TSC), and driver thread overhead primary bottlenecks for deterministic frame pacing.
