# System Architecture x79-tiered-storage-latency

This document describes the layered architecture of **x79-tiered-storage-latency**, from physical and logical storage layout up to frame synchronization in the kernel and scheduler. The design eliminates metadata bottlenecks, maximizes effective bandwidth, and bounds tail latency.



## Layer Overview


```text
[Storage: 64 KB]  ──▶  [Firmware / PCIe: 64-bit MMIO]  ──▶  [Kernel / Scheduler: MSI, TSC, 1-frame]

| Layer | Primary Objective | Key Mechanism |
| :--- | :--- | :--- |
| Storage | Minimize metadata IOPS and fragmentation | Uniform 64 KB alignment across the entire data path |
| Firmware & PCIe | Expose full video memory without truncated apertures | Scaling MMIO window from 1 GB to 64-bit (6 GB) addressing |
| Kernel & Scheduler | Reduce latency jitter and unstable frame pacing | MSI High Priority, Invariant TSC, and a 1-frame swapchain queue |

## 1. Storage Layer (64 KB Alignment)
The entire I/O path is unified under a 64 KB granularity to prevent cross-layer misalignment that would trigger read-modify-write cycles or inflate in-memory tracking structures:

**Storage Spaces Interleave (Stripe Size = 64 KB):** Distributes sequential and random writes evenly across physical drives, preventing a single logical block from straddling stripe boundaries and hurting controller parallelism.

**NTFS Cluster Size (64 KB):** Matches the filesystem's minimum allocation unit to the underlying stripe. This significantly reduces the size of the MFT and allocation bitmaps, easing pressure on the operating system's metadata cache.

**PrimoCache Block Size (64 KB):** Aligns the cache's indexing and eviction unit with both the NTFS cluster and the stripe size. This eliminates internal fragmentation in block translation tables and keeps per-operation CPU overhead constant.

### Impact on CPU
By removing size mismatches across layers, the storage controller and caching subsystem process fewer descriptors per megabyte transferred. The CPU spends fewer cycles resolving fragment maps, range locks, and request coalescing, sustaining throughput under mixed workloads.

## 2. Firmware & PCIe Bus Layer (1 GB → 6 GB in 64-bit Space)
Exposing a full 6 GB framebuffer requires overcoming legacy 32-bit addressing constraints and restricted memory-mapped windows:

Initial Negotiation (1 GB Window): During POST and initial enumeration, the firmware or conservative defaults may cap the BAR/MMIO aperture to a contiguous 1 GB block, leaving the remainder of VRAM accessible only through indirect or paged driver mechanisms.

Reconfiguration to 64-bit Space: By enabling 64-bit MMIO decoding (and Above 4G Decoding / PCIe resource reallocation in firmware), the address space is relocated above the 4 GB boundary without colliding with legacy devices.

Full 6 GB Addressing: With BAR registers sized for the complete range, the host and DMA engine can map and reference all 6 GB linearly in bus physical address space, reducing translation overhead and preventing aperture thrashing.

## 3. Kernel & Scheduler Layer (Interrupts, Clock, and Queue)
Once data transport and memory mapping are stabilized, timing determinism depends on how the kernel dispatches events, measures time, and regulates the graphics pipeline:

Interrupt Flow (MSI High Priority)
Delivery is prioritized via Message Signaled Interrupts (MSI) with elevated priority and affinity, avoiding contention on shared IRQ lines and the decoding overhead of legacy interrupt controllers.

DMA and flip completion routines are serviced with lower DPC/ISR latency variance, shortening the gap between hardware completion and scheduler notification.

Clock Source Switch (HPET → Invariant TSC)
HPET introduces higher-latency reads and bus/chipset contention when polled frequently for fine-grained timing.

Invariant TSC provides a per-core, synchronized, constant-rate monotonic counter (independent of C/P power states), lowering the cost of each timestamp and stabilizing frame-time and pacing measurements.

Swapchain Queue Control (1-Frame Limit)
Restricting the effective swapchain queue depth to 1 frame prevents the CPU from running too far ahead of actual GPU rendering.

This trades a portion of the buffer against isolated load spikes for a strict ceiling on input-to-display latency and more predictable response during sudden camera or scene changes.
