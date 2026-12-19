# Hardware Specification & System Constraints

This document details the physical Bill of Materials (BOM), component-level modifications, and architectural bottlenecks of the testbed platform. The system is built around salvaged enterprise and second-hand consumer hardware to evaluate how far software, firmware, and storage-hierarchy optimizations can mitigate legacy platform constraints.

## Bill of Materials (BOM)

| Subsystem | Component / Model | Key Specifications | Condition | Cost (€) |
| :--- | :--- | :--- | :--- | :--- |
| **CPU** | Intel Xeon E5-2667 v2 | Ivy Bridge-EP, 8C / 16T, Invariant TSC | Used | `[TBD]` |
| **Motherboard** | Jginyue X79 | Dual-Channel DDR3L, Legacy AMI UEFI | Used | `[TBD]` |
| **Memory (L1 Cache)** | 64 GB DDR3L-1600 ECC RDIMM | Registered ECC, Dual-Channel (25.6 GB/s max), tuned to CL10 (12.50 ns) | Used | `[TBD]` |
| **GPU** | AMD Radeon RX 5600 XT (MSI Mech) | RDNA 1 (Navi 10, Device ID `0x731F`), 6 GB GDDR6 | Used | `[TBD]` |
| **OS & Shader Drive** | `[TBD - NVMe SSD Model]` | NVMe PCIe, dedicated to OS and persistent DirectX/Vulkan shader cache | `[TBD]` | `[TBD]` |
| **L2 Cache Drive** | HP 256 GB SATA SSD | Firmware-unlocked (HPA/DCO removed from 128 GB OEM cap), 100% Read Cache | Salvaged | `[TBD]` |
| **L3 Storage Pool** | 3× 3 TB SATA HDDs (9 TB Raw) | 7200 RPM, Windows Storage Spaces (Simple, 3 columns, 64 KB interleave) | Used | `[TBD]` |
| **Power Supply** | `[TBD - PSU Model & Wattage]` | `[TBD - Efficiency Rating]` | `[TBD]` | `[TBD]` |
| **Chassis & Cooling** | NOX Mid-Tower + `[TBD - CPU Cooler]` | EPDM viscoelastic HDD mounts; deshrouded GPU cooler | Used | `[TBD]` |
| **Total System Cost** | — | **Cost per TB (L3 Pool):** `[TBD] €/TB` | — | **`[TBD] €`** |

## Physical & Firmware Modifications

* **SSD Firmware Recovery (L2 Tier):** The salvaged HP 256 GB SSD was OEM-locked to 128 GB via a Host Protected Area (HPA) / Device Configuration Overlay (DCO). Full LBA capacity was restored at the controller level (`diskpart clean` / `SET MAX ADDRESS`) to expose all 256 GB as a dedicated L2 read cache.
* **Acoustic & Rotational Vibration Isolation (L3 Tier):** Running three 7200 RPM drives in a lightweight metal chassis induces Rotational Vibration Interference (RVI), causing actuator head-realignment stalls and IOPS degradation. All three drives are mechanically decoupled from the chassis using EPDM viscoelastic foam pads applied strictly to the metallic casing (avoiding PCB contact).
* **GPU Thermal Interface Re-engineering:** The stock MSI Mech cooler exhibited severe thermal paste pump-out, driving hotspot temperatures to 95 °C under load despite an earlier fan deshroud and 24 W/mK VRM pads. The core interface was replaced with Honeywell PTM7950 Phase Change Material (PCM) alongside UTP8 thermal putty on the GDDR6 modules, followed by a >50 °C burn-in cycle to minimize Bond Line Thickness (BLT).
* **Firmware & Power Delivery Tuning:**
  * **UEFI DXE Injection:** Patched the X79 BIOS image with `ReBarDxe.ffs` and modified the ACPI DSDT (`QWordMemory`) via an external CH341A SPI programmer to bypass the GPU vBIOS 1 GB BAR limit.
  * **GPU Soft Power Play Tables (SPPT):** Applied a hard voltage cap (950–970 mV) with raised current/power ceilings (180 A TDC, +50% Power Limit, 1950–2000 MHz core) via MorePowerTool.

## Inherent Platform Constraints

Optimizations in this repository are bounded by the following hardware-level limitations:

1. **Memory Bandwidth Ceiling (25.6 GB/s):** Unlike native quad-channel X79 workstations, the Jginyue X79 board operates strictly in Dual-Channel mode. Because 40 GB of RAM acts as the L1 storage cache, latency and signal integrity are critical; pushing DDR3L ECC modules to CL9 triggers silent bit-correction floods (WHEA errors), establishing CL10 (`tWR +2`) as the stability floor.
2. **Legacy PCIe BAR & ACPI Tradeoff:** The RX 5600 XT vBIOS advertises a maximum 1 GB BAR window on non-native platforms. Enabling full 6 GB 64-bit MMIO mapping via UEFI DXE injection breaks the legacy ACPI power-state chain, permanently sacrificing S3 Sleep support.
3. **Lack of Hardware Matrix/INT8 Acceleration:** The RDNA 1 (Navi 10) architecture lacks dedicated DP4a/INT8 matrix units. Software-emulated AI upscaling paths (e.g., FP32 fallback) incur a >6 ms per-frame compute penalty and are explicitly excluded from the rendering pipeline.
4. **Single-Thread CPU Overhead:** The Ivy Bridge-EP architecture has modest single-thread IPC by modern standards, making kernel DPC latency, timer query overhead (HPET vs. Invariant TSC), and driver thread overhead primary bottlenecks for frame pacing.
