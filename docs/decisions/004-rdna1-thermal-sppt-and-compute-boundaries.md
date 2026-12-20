# ADR-004: GPU Thermal/SPPT Tuning & Exclusion of Emulated INT8/DP4a

* **Status:** Accepted
* **Date:** 2026-12

## Context

The used MSI Mech OC RX 5600 XT (RDNA 1 / Navi 10, 70 €) exhibited two distinct bottlenecks:
1. **Thermal:** Severe conventional thermal paste pump-out driving sustained GPU hotspot temperatures to 95 °C under load, even after fan deshrouding and 24 W/mK VRM pads.
2. **Architectural:** RDNA 1 lacks dedicated hardware INT8/DP4a matrix units, limiting the viability of AI-based upscaling paths on latency-sensitive workloads.

## Decision

1. **Thermal Interface Re-engineering:** Replace conventional core paste with **Honeywell PTM7950 Phase Change Material (PCM)** and apply **Upsiren UTP-8** thermal putty to GDDR6 modules, followed by a >50 °C burn-in cycle to minimize Bond Line Thickness (BLT).
2. **Soft Power Play Tables (SPPT):** Apply a hard core voltage ceiling of **950–970 mV** via MorePowerTool while raising electrical ceilings (180 A TDC, +50% Power Limit, 1950–2000 MHz target) to eliminate power-limit clock throttling without increasing thermal load.
3. **Compute Pipeline Boundary:** Explicitly exclude software-emulated INT8/DP4a upscaling paths (FP32 fallback) from latency-sensitive rendering pipelines.

## Alternatives Considered & Rejected

* **Conventional High-Conductivity Thermal Paste:** Rejected. Repeatedly degraded due to thermal cycling pump-out on bare-die GPU silicon.
* **Stock Voltage Curve (~1050+ mV):** Rejected. Produces excess heat and fan noise for negligible frequency gain on Navi 10 silicon.
* **Software-Emulated AI Upscaling (Architectural, Unbenchmarked):** Rejected. Falling back to FP32 shaders on RDNA 1 adds substantial per-frame compute overhead that contradicts the project's tail-latency goals.

## Consequences

* **Positive:** Stabilizes thermal resistance long-term (PCM resists pump-out) and shifts the GPU into a more efficient voltage-frequency operating point (to be validated via 10–15 min sustained HWiNFO64 CSV logging).
* **Negative / Tradeoffs:** SPPT registry modifications must be re-applied after major GPU driver clean installs; aggressive undervolting requires stability validation across transient load spikes to prevent driver timeouts.
