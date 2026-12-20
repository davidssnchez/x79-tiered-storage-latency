# ADR-004: GPU Thermal Re-engineering & 150 W Power Envelope Stabilization

* **Status:** Accepted
* **Date:** 2026-12

## Context

The second-hand MSI Mech OC RX 5600 XT (70 €) suffered from two coupled bottlenecks under sustained load:
1. **Thermal Degradation:** Severe conventional thermal paste pump-out drove sustained GPU hotspot temperatures to **95 °C**, even after deshrouding the stock shroud (replaced with Corsair/NOX fans) and installing 24 W/mK VRM thermal pads.
2. **Power-Limit Throttling & Voltage Instability:** The stock **135 W** power limit caused frequent clock throttling under heavy compute/rendering loads. Initial attempts to recover headroom through aggressive undervolting via Soft Power Play Tables (SPPT) proved unstable under transient load swings.

## Decision

1. **Thermal Interface Re-engineering:** Replace conventional core paste with **Honeywell PTM7950 Phase Change Material (PCM)** and apply **Upsiren UTP-8** thermal putty to the GDDR6 modules, followed by a >50 °C burn-in cycle to minimize Bond Line Thickness (BLT).
2. **Power Envelope Expansion (135 W → 150 W):** Use MorePowerTool (SPPT) strictly to raise the sustained power limit from **135 W to 150 W**, giving the GPU thermal and electrical headroom to hold stable boost clocks without destabilizing the voltage-frequency curve.

## Alternatives Considered & Rejected

* **Aggressive SPPT Undervolting:** Tested and rejected. Lowering the voltage ceiling introduced instability and driver timeouts under load transients, proving counterproductive to system determinism.
* **Conventional High-Conductivity Thermal Paste:** Rejected. Repeatedly degraded over thermal cycles due to bare-die pump-out on the Navi 10 package.
* **Stock 135 W Power Limit:** Rejected. Left measurable performance on the table once the thermal bottleneck was resolved by the deshroud and PTM7950 conversion.

## Consequences

* **Positive:** Eliminates thermal paste pump-out long-term and removes 135 W power-limit throttling while preserving full electrical stability across transient loads.
* **Negative / Tradeoffs:** Slightly higher peak system power draw (+15 W, well within the Corsair 550 W PSU headroom); SPPT registry modifications must be re-applied after clean GPU driver reinstalls.
* **Validation Plan:** Sustained 10–15 minute load telemetry logged via HWiNFO64 CSV (tracking GPU Core, Hotspot, board power draw, and `WHEA = 0`).
