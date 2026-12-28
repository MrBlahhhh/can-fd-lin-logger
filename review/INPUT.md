# Rev H input protection and source transfer

**Use a switched, fused, surge-suppressed 9–16 V feed at J1 in a dry, ventilated cabin. Leave JP5 open for ordinary laptop data and JP4 open on existing LIN networks.** No battery-direct, uninterrupted crank, surge compliance or arbitrary wiring-fault claim follows from these calculations. The interlock supervises the vehicle rail and reset. It does not measure the 5 V or 3.3 V outputs.

## What changed at the power boundary

J1.1 feeds F1 and U13. The eFuse output **VEH_OUT** supplies U8, the optional JP4 bias, two 1 kΩ series bleeders and U16's divider. D12 passes vehicle current from that node to **VIN_PROTECTED**, the converter input at TP2. U15 can feed TP2 through D11 only with JP5 fitted. U14 provides full-speed USB data with JP5 open or closed.

- **Vehicle disconnected, USB connected.** D12 puts a physical rectifier between TP2 and U13's output. The earlier [Rev G failure mechanism](rev-g-validation/README.md) required U13 to detect a few millivolts of reverse drop. D12 opposes that sustained path even with U13 on. No path through D12 requires firmware to switch off.
- **Laptop side.** U14 and U15 keep the grounds separate. D11 opposes vehicle current into U15's secondary. U15 has a transformer boundary. With JP5 closed, Q5 can still return C20 charge to a falling USB supply. Measure that transient separately. Prevent extra bonds via antenna hardware, test equipment, cable shields or the case. Reversing J1 with a second ground can bypass the input protection altogether.
- **USB bench power.** Change JP5 only when both supplies are disconnected. Closing JP5 allows Q5, U15 and the preload to run continuously from VBUS. The gate time constant R26 × C21 is 10 ms. This is neither a negotiated power contract nor a guaranteed inrush limit. With D11 off R27 and R28 draw 18 mA at 9 V, below the [converter's characterized 34 mA minimum load](https://atta.szlcsc.com/upload/public/pdf/source/20230831/A5AD935DE9A614A425F1B858D17F8F4B.pdf). The light-load output and crossover are uncertain. At nominal drops the vehicle takes over near 9.4 V. A valid VEH_OK does not prove which source is carrying the load. See the [bench budget](THERMAL.md#running-from-usb-alone).
- **LIN.** U8 and the JP4 supply sit upstream of D12. USB alone does not intentionally power the LIN interface. Leave LIN_EN low and GPIO1 high impedance with no vehicle rail. R17, R404 and the Q1 body diode can still expose the unpowered device to 3.3 V logic. [TI §7.6](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf#page=7) specifies 5 µA bus leakage with LIN at 18 V and VSUP grounded. This does not bound MCU-side injection into a floating VSUP. Measure VEH_OUT and J1 with all pin states, both cable orders and both JP4 states on isolated fixtures.

## Residual voltage and transmit release

The [MDD SMA S2M](https://www.microdiode.com/file/products/pdf/MDD-S2A%20THRU%20S2M%20SMA%20250415.pdf) specifies reverse leakage at its rated blocking voltage of 5 µA at 25 °C and 100 µA at 125 °C. Applied to 2.02 kΩ (R29 plus R30, +1%), those currents alone produce **10.1 mV and 202 mV** respectively on VEH_OUT after discharge. This excludes other leakage and external sources. Neither value is a universal J1 limit. At 16 V each bleed resistor dissipates up to about 65 mW including tolerance, rising to 91 mW at 19 V.

For comparison with Rev G, the [input model](../gen/input_screen.py) opens a 12 V source and leaves 1 kΩ across the input. It assumes U13 stays on, a continuous 100 µA contribution, 2.02 kΩ bleeders and 6.96 µF from C12, C14 and C10 at +20%. With no external capacitance it predicts 7.83 V after 2 ms, 1.46 V after 10 ms, 86 mV after 30 ms and 67 mV steady. The first milliseconds can still contain charge. If U13 opens, C12 discharges separately through the harness, divider and eFuse. An open cable can retain voltage longer. Check loaded current as well as voltage. The model excludes D12 recovery, cable capacitance, contact bounce and alternate injection.

U16 monitors VEH_OUT through R31 and R32. The [TPS3808G01 §§6.5–6.6](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=6) has a nominal 405 mV falling trip. Applying ±2%, ±25 nA sense current, 1% divider extremes and 0/1.5/3% hysteresis gives the following estimates. Zero is used where no minimum hysteresis is specified.

| VEH_OUT event | Low | Typical | High |
|---|---:|---:|---:|
| Falling trip | 7.395 V | 7.695 V | 8.004 V |
| Rising threshold | 7.395 V | 7.810 V | 8.244 V |

GPIO9 observes VEH_OK through R43. Keep it input-only without pulls. If it drives high against reset, R43 and R33 together demand at most 0.728 mA at 3.6 V, within the U16 1 mA low-level test above 1.8 V. A forced low with U16 released puts the reset node near mid-rail. Scope the node through startup, slow edges and partial power.

U16 pin 3 (MR) follows U3 EN. Its [internal 90 kΩ typical pull-up](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=6) is in parallel with R2. With nominal C7, the reset time constant is 9 ms and an ideal 3.3 V step reaches the 0.7 VDD MR high level in 10.84 ms. These exclude rail slew, U3 loading and component tolerance. With CT open, allow a further 12–28 ms for VEH_OK release once MR and VEH_OUT are both valid. The two 180 kΩ / 100 nF timing networks at U18 control the subsequent heartbeat timeout independently.

With just the bleeders, C12 plus C14 and C10 at +20%, U13 held on and 100 µA assumed, decay from 16 V to the lowest falling trip takes about **11.1 ms**. This estimates stored charge only. Harness capacitance can extend it. Measure supervisor delays, watchdog clearing, 3.3 V brownout, 5 V regulation and the individual transmitter enables. A slow fall can take U1 below its 6.8 V input minimum before the lowest vehicle trip. See [startup and interlock checks](STARTUP.md).

## Input thresholds and startup

The [TPS26600 §§7.5–7.6](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=7) divider analysis covers 64 combinations per threshold of three 1% resistor extremes, two ±100 nA leakages and both comparator limits. Voltages are U13 IN relative to EF_RTN. Preserve its separate copper island and exposed pad.

| Event | Minimum | Typical | Maximum |
|---|---:|---:|---:|
| Start on rising input | 7.96 V | 8.22 V | 8.63 V |
| Stop on falling input | 7.32 V | 7.60 V | 7.93 V |
| Disconnect on overvoltage | 17.43 V | 18.09 V | 19.00 V |
| Recover from overvoltage | 16.16 V | 16.72 V | 17.45 V |

At 12 V, C13 gives a 6.84–15.16 ms nominal-capacitance ramp sensitivity including ±20% capacitance and slew limits, excluding enable delay. TI Eq. 1 gives 10.38 ms typical. Charging 1.1 µF upstream and 31.4 µF downstream of D12 at +20% and the fastest slope requires up to 68.4 mA in the model. Interpolating the 8 and 12 kΩ rows and applying resistor tolerance gives 1.13–1.27 A for R22. Verify this 10 kΩ point and auto-retry physically.

| 16 V startup sensitivity | Peak demand | Margin to low trip | Rectangular fuse integral |
|---|---:|---:|---:|
| Live capture | 0.310 A | 0.818 A | 0.00196 A²s |
| Stress | 0.627 A | 0.501 A | 0.00798 A²s |
| 700 mA ESP RF allocation | 0.748 A | 0.380 A | 0.01135 A²s |
| Same RF allocation at 70% conversion | 0.884 A | 0.245 A | 0.01583 A²s |

The model applies full loads at 4.75 V and 6.5 V at the converter pins to probe early starts. These points are below their specified minimums. The screen includes bleeders and divider demand, excludes converter internal capacitance, output charging and control loops, and assumes JP4 open. U14 C16/C17 charge on the host side. C18/C19 charge from 3.3 V. Confirm effective capacitances under bias. [F1](https://www.littelfuse.com/~/media/electronics/datasheets/fuses/littelfuse_fuse_468_datasheet.pdf.pdf) is a 2 A slow fuse with 50 A interrupt rating at 63 V DC. Verify source fusing and fault-current coordination.

## Control and branch stress

At 3.1 V VIO a 5.1 kΩ +1% S pull-up with [10 µA input current](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=8) and another assumed 10 µA drain leakage gives 2.997 V, 0.827 V above the high threshold. Check boot, reset, leakage and active-low drive at temperature. U14 PIN tied high has 1.1 V margin at 3.1 V to the [2 V high threshold](https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf#page=3). The host may stay attached across a processor reset.

With JP4 closed, 990 Ω and zero diode drop, grounding LIN at 16 V puts 0.259 W in R406. At −16 V LIN and +16 V VEH_OUT the branch reaches 1.034 W. Combining the 25.61 V pulse below with −16 V LIN gives 1.75 W, above the [FOJAN resistor](https://www.lcsc.com/datasheet/C52175204.pdf) steady derating of 1.65 W at 85 °C. Verify pulse capacity, actual pad temperature and other circuit limits. This corner is outside intended operation.

## Short pulse sensitivity

The midpoint solver compares 4 ns and 2 ns steps. Maximum sampled peak-voltage change was 0.016 V or less. It uses a 1 µH harness, F1 at 32.5 mΩ, C12, the split capacitors, and linearized D2 and D10 knees interpolated to the rated clamps. D1 is a 0.25 V plus 40 mΩ approximation. D12 uses 0.70 V plus 150 mΩ for forward current only. No recovery, parasitic inductance inside the PCB, thermal feedback or converter demand is included. Cases pair nominal capacitance and low breakdown knees, then half capacitance and high knees.

- A 16 V step from zero through 0.25 Ω into nominal C12 alone peaks at 23.13 A with 0.00213 A²s. U13 stays off for this 30 µs model.
- From 14.4 V, 100 µs steps to +24 V through 0.5 Ω and +35 V, +40 V, +60 V or −40 V through 2 Ω give at most 25.61 V on VEH_OUT, 24.09 V on VIN_PROTECTED and 48.77 V absolute differential across U13. D12 peaks at 16.7 A. D1 remains inactive. Worst modeled input fall is 9.54 V/µs against TI's 20 V/µs, compared with 78.9 V/µs for the discarded small-C12 case. Verify ≥2.35 µF effective at C12.
- The model uses an 80 mΩ pass path without current limiting or fast trip until 6 or 12 µs after crossing 19.4 V, or 1.5 µs after −115 mV reverse differential. The actual isolation timing and D12 pulse stress require measurement. The largest fuse integral is 0.01192 A²s against 0.506 A²s nominal melting.
- At a [suppressed 35 V plateau](https://www.ti.com/document-viewer/lit/html/SNOAAA1/GUID-A29F6540-095F-4408-8FD4-388A1740884B), D2 remains below standoff. The disconnected raw input estimate is 0.624 mA. A separate 80 V, 2 Ω, 400 ms example demands about 720 W initially at D2 and 77.54 A²s if intact. A 58.1 V negative clamp with 19 V held at VEH_OUT would put 77.1 V across U13. Exclude both extremes.

Run `python3 -B gen/input_screen.py` to regenerate [all 16 cases and steady checks](input-screen.json). On an isolated, fused, current-limited fixture, test both supply orders, voltage sweeps, hot removal with J1.4 still referenced, open and lightly loaded J1.1, JP5 both ways, USB idle and host power loss. Record J1 voltage and current, VEH_OUT, TP2, 5 V, 3.3 V, VEH_OK, the interlock and bus levels. Keep the vehicle and laptop disconnected from fault testing.
