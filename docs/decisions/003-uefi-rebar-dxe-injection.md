# ADR-003: UEFI DXE Resizable BAR Injection Over S3 Sleep

* **Status:** Accepted
* **Date:** 2026-12

## Context

The MSI Mech OC RX 5600 XT (6 GB GDDR6) vBIOS advertises a maximum 1 GB PCIe Base Address Register (BAR) window on legacy platforms without native Above 4G Decoding / Resizable BAR support. On the Jginyue X79M-G AMI UEFI firmware, the CPU is restricted to accessing VRAM in smaller windows, increasing PCIe mapping overhead during asset streaming.

## Decision

Patch the Jginyue X79M-G AMI UEFI ROM by injecting the `ReBarDxe.ffs` DXE driver and expanding the ACPI DSDT `QWordMemory` resource range to expose the full **6 GB VRAM buffer** via 64-bit MMIO addressing.

## Alternatives Considered & Rejected

* **Stock Legacy BIOS (1 GB / 256 MB BAR Window):** Rejected. Leaves PCIe addressing constrained by artificial firmware/vBIOS limits rather than hardware capability.
* **Platform Upgrade to Native ReBAR Board:** Rejected. Violates the strict budget constraint (432 € total system BOM) and the core goal of evaluating legacy platform optimization ceilings.

## Consequences

* **Positive:** Enables direct 64-bit CPU-to-VRAM addressing across the full 6 GB framebuffer (validated via GPU-Z PCIe Resizable BAR telemetry).
* **Negative / Tradeoffs:** Modifying the legacy X79 ACPI DSDT power-state chain **permanently breaks ACPI S3 Sleep/Resume**. The system must use full shutdown or hibernate instead of S3 suspend.
* **Risk & Mitigation:** Flashing a modified UEFI image on a budget X79 motherboard carries a non-trivial bricking risk. Recovery requires maintaining a stock ROM image backup and using an external **CH341A SPI hardware programmer** with an SOIC8 clip.
