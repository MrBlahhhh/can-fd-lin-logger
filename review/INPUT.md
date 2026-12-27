# Rev D input protection screen · 2026-12-27

Use a fused, transient-suppressed 12 V accessory feed. Target 9–16 V at J1. The [TPS26600](https://www.ti.com/lit/ds/symlink/tps2660.pdf) disconnects on abnormal input and limits startup current. Expect a restart during deep cranking. No ride-through, unsuppressed load dump or ISO pulse qualification is claimed.

## Thresholds and startup

The [model](../gen/input_screen.py) checks the saved design manifest. Each threshold uses all 64 combinations of three 1% resistor extremes, two ±100 nA leakage extremes and both comparator limits from TI pp. 7–9. Values refer to U13 IN relative to its local RTN. The isolated RTN copper must stay separate from system ground to preserve reverse protection.

| Event | Minimum | Typical | Maximum |
|---|---:|---:|---:|
| Start on rising input | 7.96 V | 8.22 V | 8.63 V |
| Stop on falling input | 7.32 V | 7.60 V | 7.93 V |
| Disconnect on overvoltage | 17.43 V | 18.09 V | 19.00 V |
| Recover from overvoltage | 16.16 V | 16.72 V | 17.45 V |

At 12 V, C13 gives an estimated 6.84–15.16 ms ramp excluding enable delay. The nominal ramp takes 10.38 ms using TI Eq. 1. Allowing ±20% capacitance and the data-sheet current and gain ranges gives 67.3 mA worst modeled charge current into 31.97 µF nominal. The 10 kΩ current limit estimate of 1.13–1.27 A interpolates TI's 8 kΩ and 12 kΩ rows with resistor tolerance. Confirm the actual current limit and auto-retry on a current-limited bench supply.

At the [3.3 V](https://www.tracopower.com/sites/default/files/products/datasheets/tsr2_datasheet.pdf) and [5 V](https://www.tracopower.com/sites/default/files/products/datasheets/tsr1_datasheet.pdf) converters' respective 4.75 and 6.5 V input minima, the model applies full rail loads instantly, at assumed 84% and 86% efficiency. The [rail loads](THERMAL.md) include two external CAN FD controllers and one TJA1051T/3 in normal mode on the native CAN port. With JP4 open, peak estimated startup currents are 0.334 A logging, 0.723 A under stress and 0.913 A with the hypothetical 450 mA card burst. This leaves 0.216 A to the low current-limit estimate. The largest 16 V ramp rectangle is 0.0169 A²s. This excludes converter internal capacitance, output charging, switching dynamics and repeated starts. The [2 A slow F1](https://www.littelfuse.com/~/media/electronics/datasheets/fuses/littelfuse_fuse_468_datasheet.pdf.pdf) backs up an electronically limited logger load. TRACO's full-load suggestions of 2.5 A and 1.6 A apply to the individual modules. F1 has a 50 A DC interrupt rating at 63 V. Verify upstream fault-current limitation and coordination before use.

## Short pulse sensitivity

A midpoint integration compares 4 and 2 ns time steps. Peak voltage changes were under 0.004 V. The 1 µH harness model includes F1 at 32.5 mΩ cold, C12 and the protected-side capacitors. Each case runs twice, with nominal capacitance and low breakdown knees, then half effective capacitance and high knees. [Vishay D2 and D10](https://www.vishay.com/docs/88394/smcj.pdf) use linear interpolation from breakdown to rated 10/1000 µs clamp points. No parasitic overshoot or self-heating is modeled.

- From zero, a 16 V step through 0.25 Ω into C12 alone peaks at 23.1 A with 0.00213 A²s. U13 remains off during this 30 µs test.
- From 14.4 V, 100 µs steps to +24 V through 0.5 Ω and +35 V, +40 V, +60 V or −40 V through 2 Ω gave 24.35 V maximum protected voltage and 53.76 V maximum absolute differential across U13. The 4.7 µF C12 reduced the modeled worst reverse falling slew from 103 V/µs for the discarded 470 nF option to 10.5 V/µs. TI specifies 20 V/µs. Verify at least 2.35 µF effective in this scenario under bias and temperature.
- The model holds an 80 mΩ path until opening, without credit for current limiting or fast trip. It assumes 6 or 12 µs after crossing 19.4 V for positive pulses and 1.5 µs after −115 mV differential on reversal. TI quotes a typical 6 µs to the fault flag. Maximum isolation time remains unverified. Downstream loads are omitted during the pulse. D1 remains reverse-biased. Actual switches, wiring, electrolytic ESR and timing can change both peaks and energy.
- Across 16 cases the largest fuse integral is 0.0133 A²s against 0.506 A²s nominal melting. Neither this comparison nor TVS pulse ratings establish repeated surge survival. A separate 80 V, 2 Ω, 400 ms example demands about 720 W initially at D2 and 77.54 A²s if intact throughout. The input TVS sits upstream of U13 and can overload even after U13 opens. Exclude such sources.

The final D2 is a 36 V bidirectional part. The earlier 24 V part could conduct for the whole duration of a [centrally suppressed 35 V load dump](https://www.ti.com/document-viewer/lit/html/SNOAAA1/GUID-A29F6540-095F-4408-8FD4-388A1740884B). At 35 V the new TVS is below standoff. The 400 ms plateau calculation assumes U13 has opened after the modeled edge and allows about 0.62 mA total from the divider, eFuse and 25 °C leakage. It does not model a running converter or guarantee survival.

This change trades away some negative transient margin. Limit the reverse claim to the −40 V, 2 Ω simulation. Full rated 58.1 V negative TVS clamp with 19 V held at OUT would put 77.1 V across U13 and exceed its differential rating. Do not connect to a raw battery branch with unknown negative transients. Scope both polarities and IN minus OUT before a vehicle trial.

From the repository root, run `python3 -B gen/input_screen.py`. Expect 16 cases and a reproducible [JSON result](input-screen.json). Scope J1, both sides of U13, both rails and branch current through startup, cranking, shutdown and recovery. Measure peak current, pulse integrals and TVS temperature on protected lab equipment before relying on this design.
