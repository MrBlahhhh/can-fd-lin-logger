# Rev G input protection screen · 2026-12-27

Use a fused, transient-suppressed 12 V accessory feed. Target 9–16 V at J1. The [TPS26600](https://www.ti.com/lit/ds/symlink/tps2660.pdf) disconnects on abnormal input and limits startup current. Expect a restart during deep cranking. U13 can hold on down to 7.6 V typical at its input. The EVISUN converters specify minimum inputs of 6.8 V for U1 and 6 V for U2. Check actual voltage after the fuse, switch and harness during cranking. No ride-through, unsuppressed load dump or ISO pulse qualification is claimed.

## Thresholds and startup

The [model](../gen/input_screen.py) checks the saved design manifest. Each threshold uses all 64 combinations of three 1% resistor extremes, two ±100 nA leakage extremes and both comparator limits from TI pp. 7–9. Values refer to U13 IN relative to its local RTN. The isolated RTN copper must stay separate from system ground to preserve reverse protection.

| Event | Minimum | Typical | Maximum |
|---|---:|---:|---:|
| Start on rising input | 7.96 V | 8.22 V | 8.63 V |
| Stop on falling input | 7.32 V | 7.60 V | 7.93 V |
| Disconnect on overvoltage | 17.43 V | 18.09 V | 19.00 V |
| Recover from overvoltage | 16.16 V | 16.72 V | 17.45 V |

At 12 V, C13 gives an estimated 6.84–15.16 ms ramp excluding enable delay. The nominal ramp takes 10.38 ms using TI Eq. 1. Allowing ±20% capacitance and the data-sheet current and gain ranges gives 68.4 mA worst modeled charge current into 32.5 µF nominal. The 10 kΩ current limit estimate of 1.13–1.27 A interpolates TI's 8 kΩ and 12 kΩ rows with resistor tolerance. Confirm the actual current limit and auto-retry on a current-limited bench supply.

The [rail demand model](THERMAL.md) includes the USB isolator, three CAN controllers including the ESP peripheral, three transceivers, active-high transmit enables and LIN with JP4 open. The input simulation applies the full loads at 4.75 V and 6.5 V during the ramp, below the 6 V and 6.8 V converter minima. This probes an early start. The efficiency assumptions of 84% and 85% plus 2.5 mA no-load allowance are unverified at these voltages.

| 16 V startup sensitivity | Requested peak | Margin to low trip | Rectangular fuse integral |
|---|---:|---:|---:|
| Logging | 0.348 A | 0.781 A | 0.00246 A²s |
| Stress | 0.737 A | 0.392 A | 0.01101 A²s |
| Stress with 450 mA card | 0.928 A | 0.201 A | 0.01742 A²s |
| 700 mA RF calibration with 450 mA card | 1.093 A | 0.036 A | 0.02419 A²s |
| Same RF and card with both converters at 70% | 1.296 A | −0.168 A | 0.03402 A²s |

**The last case can enter current limiting.** These are demand estimates before limiting. The model excludes module internal capacitance, output charging, switching dynamics and repeated starts. Real RF calibration may start later in the ramp. Neither the overlap nor 700 mA peak is guaranteed. Scope initial charging, radio initialization and card writes separately and together. Check retry behavior at the lowest intended supply and highest intended temperature.

The [2 A slow F1](https://www.littelfuse.com/~/media/electronics/datasheets/fuses/littelfuse_fuse_468_datasheet.pdf.pdf) backs up the electronically limited logger. F1 has a 50 A DC interrupt rating at 63 V. Verify upstream fault-current limitation and coordination before use.

U14 has four nominal 1 µF, 50 V bypass capacitors to keep margin over the manufacturer’s 0.1 µF minimum. C16 and C17 charge from the host. C18 and C19 charge from 3.3 V. Together the two logger capacitors store 10.89 µJ at 3.3 V, an extra 9.80 µJ compared with two 100 nF capacitors. Those secondary-side capacitors are excluded from the 32.5 µF on VIN_PROTECTED and from the ramp current estimate. Verify both ramp waveforms and actual effective capacitance under bias.

## USB supply

USB feeds the same VIN_PROTECTED rail, downstream of U13. Each boundary has its own block.

| Unwanted path | What stops it |
|---|---|
| Vehicle 12 V into VBUS | U15's transformer has no return path for power. D11 also blocks the rail from U15's output. |
| USB power out of J1 | U13 must reach its reverse trip threshold. A [lightly loaded input can remain energized](rev-g-validation/README.md) after unplugging a live feed. |
| Vehicle ground onto the USB shell or ground | U15 and U14 keep the grounds apart. |

- **Who carries the load.** U15 makes about 9 V, or 8.6 V after D11. A healthy vehicle feed sits above that, so D11 turns off. U13 can hold on down to 7.6 V. With USB connected, D11 may pick up the load near 9 V. Measure crossover and rail minima under load before relying on crank ride-through.
- **Unloaded output.** With D11 off, U15 only sees R27 and R28, about 5% of its rating. Its data sheet asks for 5–10%. D11's leakage flows through the same resistors and can't lift VUSB_ISO much. C22 is rated 25 V.
- **D11 margin.** The 26.22 V worst modeled pulse below leaves 14 V on the 40 V diode.
- **Hot plugging.** The data sheet rules out plugging U15's input live. R26 and C21 ramp Q5 with a 10 ms time constant. VBUS sees about 2 µF at attach, plus C20 once Q5 opens up. A plug bounced faster than C21 discharges gets a harder start. Scope VBUS and USB_SW on repeated fast replugs.
- **Reversed J1 with USB on.** At −16 V in and up to 9 V out, U13 sees 25 V across it. The 77.1 V corner below already assumes 19 V on the output, so USB doesn't make that worse.

All of this is from the data sheets and the netlist. None of it has been measured.

## Control states and wire faults

- [NXP TJA1051, Table 7](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=8) lists a high threshold of 0.7 VIO and up to 10 µA high input current on S. A 5.1 kΩ pull-up at +1% feeding that current and an assumed extra 10 µA of off-state leakage gives 2.997 V at 3.1 V VIO, 0.827 V above threshold. R107, R207 and R307 hold the AO3400A gates low until firmware requests transmit. Measure hot leakage, GPIO startup and slow rail ramps. This static estimate cannot exclude a transient enable.
- GPIO4 drives LIN_EN with R18 pulling down. R403 pulls Q1’s gate low and R404 holds TXD high until transmit is enabled. Verify both startup sequences and the transition from listen to transmit on a bench bus. The [TLIN1029A-Q1](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf#page=25) needs EN high for normal reception.
- JP4 ships open. With it closed, grounding LIN at 16 V causes up to 0.259 W in R406, using 990 Ω and ignoring the diode drop. For LIN forced to −16 V with a +16 V protected rail the same calculation gives 1.034 W. The [FOJAN FRP2512F1001TS](https://www.lcsc.com/datasheet/C52175204.pdf) is rated 2 W at 70 °C and derates to about 1.65 W at 85 °C. A hypothetical +26.22 V rail with LIN at −16 V would demand 1.80 W. A brief event needs pulse data and bench verification. This resistor check does not establish survival of U8, D9, the TVS, remote wiring or a sustained fault.
- U14 isolates USB data and host return. PIN follows the logger 3.3 V rail, giving 1.1 V static margin to the [ADuM3160 2 V high threshold](https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf#page=3) at 3.1 V. R2 and C7 control the MCU reset only. The host can remain attached across reset. Check USB-first and vehicle-first power-up, warm reset, ROM download and cable reconnection. This is functional isolation, without a safety voltage rating for the board.

## Short pulse sensitivity

A midpoint integration compares 4 and 2 ns time steps. Peak voltage changes were under 0.004 V. The 1 µH harness model includes F1 at 32.5 mΩ cold, C12 and the protected-side capacitors. Each case runs twice, with nominal capacitance and low breakdown knees, then half effective capacitance and high knees. D2 (SMCJ36CA) and D10 (SMBJ18A) use linear interpolation from breakdown to rated 10/1000 µs clamp points. No parasitic overshoot or self-heating is modeled.

- From zero, a 16 V step through 0.25 Ω into C12 alone peaks at 23.1 A with 0.00213 A²s. U13 remains off during this 30 µs test.
- From 14.4 V, 100 µs steps to +24 V through 0.5 Ω and +35 V, +40 V, +60 V or −40 V through 2 Ω gave 26.22 V maximum protected voltage and 53.77 V maximum absolute differential across U13. The 4.7 µF C12 reduced the modeled worst reverse falling slew from 103 V/µs for the discarded 470 nF option to 10.5 V/µs. TI specifies 20 V/µs. Verify at least 2.35 µF effective in this scenario under bias and temperature.
- The model holds an 80 mΩ path until opening, without credit for current limiting or fast trip. It assumes 6 or 12 µs after crossing 19.4 V for positive pulses and 1.5 µs after −115 mV differential on reversal. TI quotes a typical 6 µs to the fault flag. Maximum isolation time remains unverified. Downstream loads are omitted during the pulse. D1 remains reverse-biased. Actual switches, wiring, electrolytic ESR and timing can change both peaks and energy.
- Across 16 cases the largest fuse integral is 0.0133 A²s against 0.506 A²s nominal melting. Neither this comparison nor TVS pulse ratings establish repeated surge survival. A separate 80 V, 2 Ω, 400 ms example demands about 720 W initially at D2 and 77.54 A²s if intact throughout. The input TVS sits upstream of U13 and can overload even after U13 opens. Exclude such sources.

The final D2 is a 36 V bidirectional part. The earlier 24 V part could conduct for the whole duration of a [centrally suppressed 35 V load dump](https://www.ti.com/document-viewer/lit/html/SNOAAA1/GUID-A29F6540-095F-4408-8FD4-388A1740884B). At 35 V the new TVS is below standoff. The 400 ms plateau calculation assumes U13 has opened after the modeled edge and allows about 0.62 mA total from the divider, eFuse and 25 °C leakage. It does not model a running converter or guarantee survival.

This change trades away some negative transient margin. Limit the reverse claim to the −40 V, 2 Ω simulation. Full rated 58.1 V negative TVS clamp with 19 V held at OUT would put 77.1 V across U13 and exceed its differential rating. Do not connect to a raw battery branch with unknown negative transients. Scope both polarities and IN minus OUT before a vehicle trial.

From the repository root, run `python3 -B gen/input_screen.py`. Expect 16 cases and a reproducible [JSON result](input-screen.json). Scope J1, both sides of U13, both rails and branch current through startup, cranking, shutdown and recovery. Measure peak current, pulse integrals and TVS temperature on protected lab equipment before relying on this design.
