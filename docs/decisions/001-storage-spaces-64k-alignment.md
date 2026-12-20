# ADR-001: Windows Storage Spaces & End-to-End 64 KB Alignment

* **Status:** Accepted *(4 KB vs. 64 KB block-size A/B benchmark pending)*
* **Date:** 2026-12

## Context

The active L3 storage tier consists of 3× 3 TB 7200 RPM SATA HDDs (9 TB raw, 100 € / 11.11 €/TB). Pooling these drives for sequential throughput while masking random-access latency behind a kernel block cache (PrimoCache) introduces two design choices: the software striping layer and the block/cluster alignment across the entire I/O stack.

Default Windows configurations use 4 KB NTFS clusters and 4 KB cache blocks. On a 40 GB L1 RAM cache + 1 TB L2 SSD cache, tracking 4 KB blocks increases in-memory metadata-table overhead and CPU lookup work—a relevant concern on a legacy Ivy Bridge-EP CPU with dual-channel DDR3 bandwidth limited by the Jginyue X79M-G motherboard.

## Decision

1. Provision the 3× 3 TB HDD array using PowerShell-configured **Windows Storage Spaces** in `Simple` (striped) layout with `-NumberOfColumns 3` and `-Interleave 65536` (64 KB).
2. Format the resulting volume with a **64 KB NTFS allocation unit size**.
3. Configure the **PrimoCache** kernel block filter to a matching **64 KB block size**, achieving strict 1:1:1 alignment from filesystem to cache to disk stripe.

## Alternatives Considered & Rejected

* **Windows Dynamic Disks (LDM) Striped Volume:** Rejected. Dynamic Disks are deprecated by Microsoft and are less resilient to unexpected power loss and metadata corruption.
* **Default 4 KB Stack Alignment:** Deferred as the baseline control for A/B testing (`fio` + `LatencyMon`) rather than the target architecture, due to higher metadata overhead for large multi-tier caches.
* **Parity / Mirroring (RAID 5 / RAID 10):** Rejected due to capacity/cost constraints and severe random-write amplification on parity arrays without dedicated hardware RAID controllers.

## Consequences

* **Positive:** Eliminates misaligned read-modify-write penalties across filesystem, block cache, and stripe boundaries; reduces cache index memory footprint by a factor of 16 compared to 4 KB blocks.
* **Negative / Tradeoffs:** Slight storage space slack for workloads consisting of thousands of sub-64 KB files (acceptable given that the L3 pool primarily hosts large multi-GB assets).
* **Risk & Mitigation:** A `Simple` 3-column layout has **zero redundancy**—any single drive failure destroys the entire 9 TB volume. The L3 pool is therefore strictly restricted to reproducible/re-downloadable workloads; non-reproducible data is kept off the array.
