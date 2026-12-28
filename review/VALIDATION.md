# Rev H verification · 28 December 2026

**Prototype for quotation.** The checks below cover the saved design and software models. No physical board, qualified assembly process, complete ESP32 application or vehicle tests exist for this revision. Start with [power](INPUT.md), [startup](STARTUP.md) and [assembly limits](COST.md).

## Results against the Rev G review

| Finding | Rev H disposition | Still to measure |
|---|---|---|
| USB keeping J1 live after key-off | D12 isolates VEH_OUT from the shared converter input. R29/R30 bleed the vehicle rail. LIN power and JP4 are on VEH_OUT. With U13 held on, 1 kΩ at J1 and 100 µA assumed leakage the [disconnect model](INPUT.md) predicts 86 mV after 30 ms. | Capture current and voltage with a real harness, hot and cold parts, residual charge and partial LIN power. |
| USB current | JP5 open disconnects the isolated power converter. Use J1 with a laptop. Bench power remains limited to 3 W. | Check idle, suspend, enumeration, cable drop, startup and brownout. Radio peaks can exceed the limit. |
| SD power loss and incorrect modeled return | Removed J7, the card circuit and its load. The [live record format](../firmware/README.md) carries bus identity, timestamps, sequences and loss counters. | Integrate target and host. Measure drops, buffering and loss of unsent data on key-off. |
| TX remaining enabled during reset or stall | U16 qualifies vehicle power and EN. U18 requires edges on GPIO8. U17 requires individual requests. U19 moves CS requests off GPIO47/48. | Check slow rail ramps, pulse widths, boot glitches, CPU-only reset, stuck requests, radio pickup and physically silent outputs. |
| Dedicated pressure sensor needs ACK | Separate J3 pressure mode allows normal TWAI without software payloads. Independent termination is required. | Check two-node ACK and bus recovery on the bench. Keep vehicle taps passive. |
| Assembly and sourcing | Revised U13 footprint and two [quote packages](../release/Rev-H/README.md). Audited the routed board against 49 fitted part codes. | Confirm the actual process for U3 and C15, stencil thickness, U13 voids, module center pad, tooling edges, stock and orientations. |

## Reproducibility

The [verification log](rev-h-validation/checks.txt) records KiCad 10.0.8 on Linux, ignored rule categories, replay and archive comparisons. The checked [PCB](../bus-logger.kicad_pcb) SHA-256 with LF endings is `271c6d017ec360bb92434104fdc53ceb9593c71c720604630a26ae93daf22887`. [Reproduction steps](../README.md#reproduce-the-checks) include the independent route replay. The [Rev G evidence](rev-g-validation/README.md) is historical.

| Check | Result |
|---|---|
| KiCad electrical and physical rules | Zero ERC and DRC violations under project rules, zero unrouted pads and zero schematic parity differences, both saved and freshly refilled zones |
| Electrical source, PCB and [function drawings](schematic.pdf) | 144 references, 476 logical pins including 36 NC, 91 named nets. Verified wires and ports, browser geometry, navigation, phone scrolling and 12 A3 pages |
| [Routing session](../gen/rev-h.ses) replay | 1,223 segments and vias reproduced by net, layer, width, drill and endpoints |
| [USB domains and plane checks](../gen/signals.py) | Host copper separation checks passed. All 3,595 centerline samples at intervals ≤25 µm over the two USB sides had the intended In1 return. Functional isolation only |
| [Interlock and wiring](FAULTS.md) | Independent pad contract, 16 request masks, static and retriggered heartbeat, asynchronous clear, 256 reversed-supply combinations and 5,184 within-plug permutations. These are logic and stress screens. Several faults remain destructive. |
| [Mechanical coding](../mechanical/README.md) | 5 intended mates, 20 cross-port and 25 inverted combinations checked. Seven closed meshes. Measure actual plug fit, cable retention and case clearance. |
| [Input](INPUT.md) and [load](THERMAL.md) | 16 input cases plus DC and thermal sweeps. At 12 V the live estimate is 1.48 W. USB-only light load is 1.38 W at U15 output. |
| [Copper heating](THERMAL-AUDIT.md) | Three KiPI DC cases. At 25 °C ambient, modeled PCB peaks are 45.5–49.5 °C live, 78.8–87.3 °C under sustained stress and 56.7–58.0 °C USB-only live. These are board temperatures under assumed cooling. |
| [Field screen](EMI.md) | 676 samples on selected routes. Check TX_HEART susceptibility. Layer-changing SPI clocks are outside the ideal-plane model. |
| [Host C++ tests](../firmware/test.cpp) | Simulated GPIO, authorization, timeout, pressure mode, SPI READ_CRC and retry, timebase wrap and loss accounting passed. No physical peripheral exercise. |
| [Quote readback](../gen/check_release.py) | 140/138 placements, 49/47 catalog codes and 454/403 paste flashes. All eleven non-paste fabrication files match between options. |

## Full-speed USB lengths

The [length check](../gen/usb_lengths.py) walks the active Type-C branch for each orientation. Each leg uses the same 0603 package. The figures exclude the component spans. U14 regenerates the signal between independent domains.

| Section | D+ mm | D− mm | Absolute difference mm |
|---|---:|---:|---:|
| J6 A contacts to U14 | 23.668286 | 23.668294 | 0.000008 |
| J6 B contacts to U14 | 20.278601 | 20.278294 | 0.000307 |
| U14 to U3 | 19.553968 | 19.554259 | 0.000291 |

The extra digits distinguish CAD geometry. Confirm [JLC04161H-2116](IMPEDANCE.md), thickness, etch, mask and finished trace geometry. Selected differential sections model at 87.8–92.8 Ω. Check both orientations, power orders, USB resets and sustained load on hardware.

## Before connecting to a vehicle

1. Review the actual factory parts, profile, paste, drills, U3 and U13 exposed pads and component orientation. Check the [harness](../HARNESS.md), insulated shell, antenna and mounting hardware with power removed. An extra return can bypass F1 and U13 under reverse connection.
2. Use isolated, fused, current-limited fixtures. Check J1, VBUS, VEH_OUT, TP2 and both rails through each intended operating mode and loss of either source. Test the interlock as described in [startup acceptance](STARTUP.md#acceptance-on-isolated-fixtures). Avoid fault injection on a vehicle, computer or live network.
3. Capture all four buses simultaneously against a known reference. Include identical IDs across buses, timestamp rollover and drift, stalled host, disconnect, overflow and recovery. Verify no ACK on silent taps and adequate J3 acknowledgement on its own dedicated fixture. Check interrupted LIN frames and echo.
4. Verify startup, enclosure heat, derating, transients, RF and immunity under realistic cabin conditions. Keep the prototype off vehicle networks until these checks and integration are complete.
