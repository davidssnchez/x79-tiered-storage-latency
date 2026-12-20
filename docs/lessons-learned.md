# Lessons Learned & Hardware Triage

This log documents unexpected hardware, thermal, and I/O bottlenecks encountered during platform bring-up and tuning, along with the root-cause analysis and final mitigations applied.

---

## 1. Bare-Die Thermal Paste Pump-Out on the RX 5600 XT

* **Symptom:** Despite deshrouding the MSI Mech OC cooler (replacing stock fans with Corsair/NOX units) and upgrading the VRM pads to 24 W/mK, sustained GPU hotspot temperatures still climbed to **95 °C** under load, with performance degrading over short thermal cycles.
* **Root Cause:** Conventional high-conductivity thermal pastes suffer from the *pump-out effect* on bare-die GPU silicon. Repeated expansion and contraction between the Navi 10 die and the heatsink base gradually pushes paste outward from the center of the die, spiking thermal resistance.
* **Resolution:** Replaced conventional paste with **Honeywell PTM7950 Phase Change Material (PCM)** on the core and **Upsiren UTP-8** thermal putty on the GDDR6 modules, followed by a >50 °C burn-in cycle to minimize Bond Line Thickness (BLT). Because PCM transitions to a viscous state only under load and solidifies when cool, it resists pump-out long-term.

---

## 2. Aggressive SPPT Undervolting vs. Power Envelope Expansion

* **Symptom:** Initial Soft Power Play Table (SPPT) tuning aimed to recover boost clocks through aggressive core undervolting, but caused intermittent instability and driver timeouts during rapid load transients.
* **Root Cause:** Lowering the voltage ceiling reduced electrical margin below what the silicon required during transient clock/load spikes, trading away system determinism for minor thermal gains.
* **Resolution:** Reverted the aggressive undervolt and instead used MorePowerTool strictly to raise the sustained power limit from **135 W to 150 W**. Once the PTM7950 conversion and deshroud resolved the thermal ceiling, expanding the power envelope eliminated 135 W throttling while keeping the GPU completely stable.

---

## 3. Rotational Vibration Interference (RVI) in a Lightweight Chassis

* **Symptom:** Running three 7200 RPM SATA HDDs simultaneously in a thin consumer ATX chassis (NOX) introduced audible harmonic resonance and mechanical vibration across the drive cage.
* **Root Cause:** Consumer chassis lack the structural mass and dampening of enterprise server backplanes. Synchronous rotation of multiple 7200 RPM platters induces **Rotational Vibration Interference (RVI)**, which forces drive actuators into repeated head-realignment retries and degrades sustained IOPS.
* **Resolution:** Lined the chassis panels with automotive butyl rubber sheets and mechanically isolated the drives (EPDM damping) to absorb harmonic resonance and decouple drive vibrations from the frame.

---

## 4. Manual Cache Warming (`NUL` Reads) vs. Block-Level Boot Prefetch

* **Symptom:** Early attempts to pre-warm the L1/L2 cache using a manual script that sequentially read target files into `NUL` produced poor real-world hit rates and unnecessary I/O churn.
* **Root Cause:** Reading files to `NUL` operates at the Windows filesystem layer: it pollutes the OS Page Cache, reads sequential blocks that the application may never touch during startup, and fails to reflect actual random LBA (Logical Block Address) access patterns.
* **Resolution:** Dropped manual warming scripts in favor of PrimoCache's native **block-level Prefetch at boot**. Because it operates below the filesystem and records exact hot LBA blocks from previous sessions, it restores the genuine working set directly into the 40 GB L1 RAM tier after a cold boot.

---

## 5. Defer-Write Conflicts with `DirectStorage` and `BypassIO`

* **Symptom / Risk:** While a 10-second RAM Defer-Write window effectively absorbs bursty random writes destined for the mechanical L3 pool, keeping it globally enabled introduces both a 10-second power-loss corruption window and compatibility conflicts with modern storage APIs.
* **Root Cause:** APIs such as `DirectStorage` and Windows `BypassIO` are explicitly designed to streamline the I/O stack and expect direct block-device consistency without opaque write-back caching sitting in the path.
* **Resolution:** Restricted Defer-Write strictly to general mechanical pool workloads, explicitly disabled it for `DirectStorage`/`BypassIO` paths, and kept latency-critical and irreplaceable writes isolated on the 1 TB NVMe drive.

---

## 6. Auditing Stock Firmware Before Invasive BIOS Modding

* **Observation:** Legacy X79 platforms typically require extracting the SPI ROM, injecting `ReBarDxe.ffs`, and flashing via an external CH341A programmer to enable Resizable BAR.
* **Root Cause of Blocked ReBAR:** Inspecting the Jginyue X79M-G BIOS revealed that `Above 4G Decoding` and `Resizable BAR` were already exposed natively in stock firmware; the actual blocker was the official AMD Adrenalin driver whitelist rejecting RDNA 1 on legacy platforms.
* **Takeaway:** Always audit stock UEFI flags and driver-side restrictions before modifying firmware. Pairing the native BIOS toggles with **NimeZ** community drivers unlocked full 64-bit PCIe BAR addressing with zero motherboard bricking risk.
