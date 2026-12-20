# ADR-003: Enabling Resizable BAR via Native BIOS Flags & NimeZ Drivers

* **Status:** Accepted
* **Date:** 2026-12

## Context

On legacy platforms paired with RDNA 1 GPUs (AMD Radeon RX 5600 XT, 6 GB GDDR6), PCIe Base Address Register (BAR) addressing is typically restricted by official driver whitelists and legacy firmware defaults. While many X79 motherboards require invasive UEFI DXE firmware injection to expose 64-bit MMIO space, the **Jginyue X79M-G** already includes native **Above 4G Decoding** and **Resizable BAR** toggles in its stock BIOS. However, enabling these firmware flags alone is insufficient because stock AMD Adrenalin drivers block full ReBAR/SAM activation on RDNA 1 and legacy Ivy Bridge-EP platforms.

## Decision

1. **Firmware Prerequisite Check (First Step for Reproduction):** Before attempting any risky BIOS modding or external SPI flashing, verify whether the target motherboard already exposes `Above 4G Decoding` and `Resizable BAR` in its stock UEFI/BIOS menus.
2. **BIOS Configuration:** Enable both **Above 4G Decoding** and **Resizable BAR** natively in the Jginyue X79M-G BIOS.
3. **Driver-Level Unlock:** Replace the stock AMD driver stack with **NimeZ (Amernime Zone)** community-modified kernel drivers configured to enable full Resizable BAR support on Navi 10 (`0x731F`) over the X79 PCIe bus.

## Alternatives Considered & Rejected

* **Stock AMD Adrenalin Drivers:** Rejected. Enforces artificial platform/architecture whitelists that prevent full ReBAR activation even when the motherboard BIOS exposes the required 64-bit MMIO resources.
* **UEFI DXE Injection (`ReBarDxe.ffs`) via CH341A Programmer:** Rejected as unnecessary on this specific motherboard revision. Because the Jginyue X79M-G already supports Above 4G Decoding and ReBAR in stock firmware, patching the SPI ROM would introduce bricking risk with zero architectural benefit.

## Consequences

* **Positive:** Unlocks full 64-bit PCIe VRAM addressing without modifying motherboard firmware or sacrificing board warranty/stability; avoids SPI flashing risks entirely.
* **Negative / Tradeoffs:** Relies on community-maintained drivers (NimeZ) rather than WHQL-signed official releases, requiring manual driver installation and testing across major Windows updates.
* **Validation:** Confirmed via GPU-Z (`Advanced → PCIe Resizable BAR` status and mapped BAR size).
