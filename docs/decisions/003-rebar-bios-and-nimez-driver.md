# ADR-003: Enabling 6 GB Resizable BAR via Native BIOS Flags & NimeZ Drivers

* **Status:** Accepted
* **Date:** 2026-08

## Context

On the PCIe 3.0 x16 X79 platform, the MSI Mech OC RX 5600 XT (RDNA 1, 6 GB GDDR6) defaults to a legacy 256 MB Base Address Register (BAR) aperture. Two barriers normally prevent enabling Resizable BAR (ReBAR) on this hardware combination:

1. **Firmware Barrier:** Most 2011–2013 X79 motherboards lack `Above 4G Decoding` and `Resizable BAR` support, typically forcing users to extract the UEFI image, inject `ReBarDxe.ffs`, and flash the BIOS via an external SPI programmer (CH341A)—a procedure that carries bricking risk and frequently breaks S3 sleep.
2. **Driver Whitelist Barrier:** AMD's official Adrenalin drivers artificially restrict ReBAR/SAM to RDNA 2 and newer architectures, blocking RDNA 1 GPUs even when the platform supports it.

## Decision

Instead of performing invasive UEFI DXE injection, we audited the **Jginyue X79M-G ARGB V1.2** BIOS and enabled its native **`Above 4G Decoding`** and **`Resizable BAR`** flags directly. To bypass AMD's RDNA 1 software whitelist, we replaced the stock driver with **NimeZ (Amernime Zone) Community Drivers (`Pro 25.Q1 Beta`)**.

## Consequences

### Positive
* **Full 6 GB VRAM Mapping:** Verified via GPU-Z (`Resizable BAR: Enabled`, `PCIe x16 4.0 @ x16 3.0`, `6144 MB GDDR6`), eliminating 256 MB aperture copy overhead.
* **Zero Firmware Risk:** Avoided external SPI flashing, BIOS checksum errors, and S3 sleep regressions.
* **Low Kernel Overhead:** Measured `amdkmdag.sys` peak DPC execution time at **54.7 µs** in LatencyMon under MSI `High` interrupt priority.

### Tradeoffs & Caveats
* **Community Driver Dependency:** Relies on test/beta-signed community drivers rather than WHQL releases, requiring manual updates.
* **Cosmetic Device Reporting:** The NimeZ driver reports the card name as `AMD Radeon RX 5700` in GPU-Z and MSI Utility V3, though the PCI Device ID (`1002 731F - 1462 381E`) and 192-bit / 6144 MB memory bus confirm it is the MSI RX 5600 XT.
* **Positive:** Unlocks full 64-bit PCIe VRAM addressing without modifying motherboard firmware or sacrificing board warranty/stability; avoids SPI flashing risks entirely.
* **Negative / Tradeoffs:** Relies on community-maintained drivers (NimeZ) rather than WHQL-signed official releases, requiring manual driver installation and testing across major Windows updates.
* **Validation:** Confirmed via GPU-Z (`Advanced → PCIe Resizable BAR` status and mapped BAR size).
