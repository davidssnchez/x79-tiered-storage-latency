# System Architecture — Monster Cache

This document describes the layered architecture of **Monster Cache**, from physical and logical storage layout up to frame synchronization in the kernel and scheduler. The design eliminates metadata bottlenecks, maximizes effective bandwidth, and bounds tail latency.

---

## Layer Overview

```text
[Storage: 64 KB]  ──▶  [Firmware / PCIe: 64-bit MMIO]  ──▶  [Kernel / Scheduler: MSI, TSC, 1-frame]
