# ADR-002: Three-Tier Block Cache & Persistent NVMe Shader Storage

* **Status:** Accepted
* **Date:** 2026-12

## Context

The platform has 64 GB of DDR3-1600 ECC RDIMM (board-limited to dual-channel, 25.6 GB/s max), a 1 TB PCIe NVMe SSD, a 1 TB SATA SSD, and a 9 TB mechanical L3 pool. Mechanical drives exhibit high random-access latency and Rotational Vibration Interference (RVI), while modern graphics APIs (DirectX 12 / Vulkan) rely heavily on compiled Pipeline State Object (PSO) shader caches to avoid runtime CPU compilation stalls.

## Decision

1. **L1 Cache (RAM):** Allocate 40 GB of DDR3 ECC RAM to PrimoCache as an L1 Read/Write block cache, leaving 24 GB for Windows and active applications.
2. **L2 Cache (SATA SSD):** Dedicate the 1 TB SATA SSD strictly as a **100% Read-Only L2 cache** to protect flash endurance and prevent write-amplification stalls on SATA.
3. **NVMe Isolation:** Keep the OS and persistent DirectX/Vulkan shader caches on the 1 TB PCIe NVMe SSD, outside the mechanical pool.
4. **Write Deferral Policy:** Use a 10-second RAM write-deferral window for general burst writes to L3, but explicitly disable Defer-Write for workloads using `DirectStorage` or `BypassIO`.

## Alternatives Considered & Rejected

* **Volatile RAMDisk for Shader Caches (Architectural):** Rejected. Hosting PSO shader caches in volatile RAM forces full shader recompilation after every cold boot, negating the latency benefit on a CPU with modest single-thread IPC.
* **L2 Read/Write Caching on SATA SSD:** Rejected to avoid unnecessary NAND wear and write-queue contention on the SATA bus.

## Consequences

* **Positive:** Active working sets (≤10 GB in L1, ≤100 GB spilling into L2) bypass mechanical seek latency without relying on the Windows OS Page Cache; shader caches remain persistent across reboots.
* **Negative / Tradeoffs:** 40 GB of RAM is statically reserved for L1 caching, reducing available system memory to 24 GB; Defer-Write introduces a 10-second data-loss window on sudden power failure.
* **Validation Plan:** Benchmark tiered working sets (~10 GB, ~100 GB, and cold/bypassed L3) with `fio --direct=1` across `N = 5` runs to isolate block-level cache behavior from the Windows Page Cache.
