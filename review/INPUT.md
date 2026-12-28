# Rev I input protection and source transfer

**Use a switched, fused, surge-suppressed 9–16 V feed at J1 in a dry, ventilated cabin. Leave JP5 open for ordinary laptop data and JP4 open on existing LIN networks.** The interlock supervises VEH_OUT, reset and 3.3 V. It cannot detect loss of 5 V alone. Battery-direct operation, uninterrupted crank, surge compliance and arbitrary wiring faults remain outside the model.

## What changed at the power boundary

J1.1 feeds F1 and U13. The eFuse output **VEH_OUT** supplies U8, the optional JP4 bias, two 1 kΩ series bleeders and U16's divider. D12 passes vehicle current from that node to **VIN_PROTECTED**, the converter input at TP2. U15 can feed TP2 through D11 only with JP5 fitted. U14 provides full-speed USB data with JP5 open or closed.

- **Vehicle disconnected, USB connected.** D12 puts a physical rectifier between TP2 and U13's output. The earlier [Rev G failure mechanism](rev-g-validation/README.md) required U13 to detect a few millivolts of reverse drop. D12 opposes that sustained path even with U13 on. No path through D12 requires firmware to switch off.
- **Laptop side.** U14 and U15 keep the grounds separate. D11 opposes vehicle current into U15's secondary. U15 has a transformer boundary. With JP5 closed, Q5 can still return C20 charge to a falling USB supply. Measure that transient separately. Prevent extra bonds via antenna hardware, test equipment, cable shields or the case. Reversing J1 with a second ground can bypass the input protection altogether.
- **USB bench power.** Change JP5 only when both supplies are disconnected. Closing JP5 allows Q5, U15 and the preload to run continuously from VBUS. The gate time constant R26 × C21 is 10 ms. This is neither a negotiated power contract nor a guaranteed inrush limit. With D11 off R27 and R28 draw 18 mA at 9 V, below the [converter's characterized 34 mA minimum load](https://atta.szlcsc.com/upload/public/pdf/source/20230831/A5AD935DE9A614A425F1B858D17F8F4B.pdf). The light-load output and crossover are uncertain. At nominal drops the vehicle takes over near 9.4 V. A valid VEH_OK does not prove which source is carrying the load. See the [bench budget](THERMAL.md#running-from-usb-alone).
- **LIN.** U8 and the JP4 supply sit upstream of D12. Keep LIN_WAKE low and GPIO1 high impedance without vehicle power. R17, D13/R404 and the Q1 body diode can still apply logic voltage to an unpowered U8. [TI §7.6](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf#page=7) specifies 5 µA bus leakage with LIN at 18 V and VSUP grounded. This does not bound MCU-side injection into a floating VSUP. Measure VEH_OUT and J1 with all pin states, both cable orders and both JP4 states on isolated fixtures.

## Residual voltage and transmit release

The [MDD SMA S2M](https://www.microdiode.com/file/products/pdf/MDD-S2A%20THRU%20S2M%20SMA%20250415.pdf) specifies reverse leakage at its rated blocking voltage of 5 µA at 25 °C and 100 µA at 125 °C. Applied to 2.02 kΩ (R29 plus R30, +1%), those currents alone produce **10.1 mV and 202 mV** respectively on VEH_OUT after discharge. This excludes other leakage and external sources. Neither value is a universal J1 limit. At 16 V each bleed resistor dissipates up to about 65 mW including tolerance, rising to 91 mW at 19 V.

For comparison with Rev G, the [input model](../gen/input_screen.py) opens a 12 V source and leaves 1 kΩ across the input. It assumes U13 stays on, a continuous 100 µA contribution, 2.02 kΩ bleeders and 6.96 µF from C12, C14 and C10 at +20%. With no external capacitance it predicts 7.83 V after 2 ms, 1.46 V after 10 ms, 86 mV after 30 ms and 67 mV steady. The first milliseconds can still contain charge. If U13 opens, C12 discharges separately through the harness, divider and eFuse. An open cable can retain voltage longer. Check loaded current as well as voltage. The model excludes D12 recovery, cable capacitance, contact bounce and alternate injection.

U16 monitors VEH_OUT through R31 and R32. The [TECH PUBLIC TPS3808G01, page 4](https://datasheet.lcsc.com/datasheet/pdf/7a5630d438498c2ace6ee7a43391840c.pdf?productCode=C42394092#page=4) has a nominal 405 mV falling trip. Applying ±2%, ±25 nA sense current, 1% divider extremes and 0/1.5/3% hysteresis gives the following estimates. Zero is used where no minimum hysteresis is specified.

| VEH_OUT event | Low | Typical | High |
|---|---:|---:|---:|
| Falling trip | 7.395 V | 7.695 V | 8.004 V |
| Rising threshold | 7.395 V | 7.810 V | 8.244 V |

[U21 TLV803SDBZR, §§7.5–7.6](https://www.ti.com/lit/ds/symlink/tlv803.pdf#page=6) shares the open-drain VEH_OK line with U16. Its 3.3 V falling trip is 2.87–2.99 V (2.93 nominal) over temperature. TI lists 40 mV typical hysteresis with no maximum, so this screen budgets 80 mV and takes 3.07 V as the highest release point, followed by 120–280 ms. That sits below U2's 3.168 V floor. A 10 µs typical pulse from 1.08 to 0.92 times the threshold is enough to trip it. There is no maximum. A slow dip, fast collapse or heavy loading can behave differently.

GPIO44 observes VEH_OK through R43. Keep it input-only without pulls. If driven high against reset, R43 and R33 together demand at most 0.728 mA at 3.6 V, within U16's 1 mA low-level test above 1.8 V. At 2 V the same fault demands about 0.40 mA against U21's 0.5 mA low-level test. A forced low with both devices released puts the node near mid-rail. Scope it through startup, UART boot, slow edges and partial power.

U16 pin 3 (MR) follows U3 EN. Its [internal 90 kΩ typical pull-up](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=6) is in parallel with R2. With nominal C7, the reset time constant is 9 ms and an ideal 3.3 V step reaches the 0.7 VDD MR high level in 10.84 ms. These exclude rail slew, U3 loading and component tolerance. With CT open, U16 releases 12–28 ms after both MR and VEH_OUT become valid. VEH_OK waits for the later of U16 and U21. The two 180 kΩ / 100 nF timing networks at U18 control the subsequent heartbeat timeout independently.

With just the bleeders, C12 plus C14 and C10 at +20%, U13 held on and 100 µA assumed, decay from 16 V to the lowest falling trip takes about **11.1 ms**. This estimates stored charge only. Harness capacitance can extend it. Measure supervisor delays, watchdog clearing, 3.3 V brownout, 5 V regulation and the individual transmitter enables. A slow fall can take U1 below its 6.8 V input minimum before the lowest vehicle trip. See [startup and interlock checks](STARTUP.md).

## LIN receiver during a logic brownout

U20 monitors 3.3 V through R45/R46 and requires LIN_WAKE high on its manual reset input. R18 holds the undriven request near 0.069 VDD with a 70 kΩ internal pull-up. With the same divider tolerances as U16, U20 trips at 2.807–3.028 V (2.916 nominal) and rearms at 2.807–3.118 V (2.960 nominal) after 12–28 ms. Allow for [U8 mode initialization, §7.8](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf#page=10) as well. The U20 and U21 ranges overlap. Neither is guaranteed to operate first.

In receive mode Q1 must stay open. R48/D13 charge C30 separately so R404 can keep TXD high while LIN_EN falls. The model tests a 35 µs interruption, combining the [20 µs SENSE test step](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7) with U8's 15 µs maximum sleep transition. It starts at the low trip, budgets 0.60 V for D13 and the R48 drop at 1.66 mA prior dominant load, then retains that load throughout the interruption. For 5 µF effective C30 the starting hold voltage is 2.152 V. With R404 at +1%, 125 kΩ U8 pulldown and an extra 15 µA TXD leakage allowance, 2.069 V is needed at C30 to maintain the 2 V TXD high threshold.

| D13 reverse leakage probe | TXD after 15 µs | TXD after 35 µs | TXD after 65 µs | Time to 2 V |
|---|---:|---:|---:|---:|
| 1 mA | 2.074 V | 2.064 V | 2.048 V | 157 µs |
| 5 mA | 2.062 V | 2.036 V | 1.997 V | 63 µs |
| 10 mA | 2.047 V | 2.002 V | 1.933 V | 36 µs |

The 10 mA row passes 35 µs by 2 mV. It stacks ten times D13's 25 °C, 40 V leakage limit on a forward drop specified at 1 A, when the real charging current is under 2 mA.

[D13](https://datasheet.lcsc.com/datasheet/pdf/4ac2c059be7c462694ab0715ce987a85.pdf?productCode=C8598) specifies 0.60 V at 1 A and 1 mA reverse leakage at 40 V at 25 °C. Characterize the actual hot leakage, cold forward drop and biased C30. An ideal 3.6 V step with no diode drop gives 110 mA and 397 mW initially in R48 with up to 78 µJ per charge at +20% capacitance. Five RC time constants take 2 ms. Verify resistor pulse capability and repeated starts.

Check slow and abrupt 3.3 V falls with vehicle voltage held high, including short dips followed by recovery. Capture LIN_WAKE, LIN_EN, LIN_HOLD, Q1 gate, TXD and LIN. Repeat with a transmit request active. The calculation assumes Q1 already isolates GPIO1, so it provides no protection estimate for a conducting gate, a reset glitch, an unsettled TXD edge or an out-of-spec supervisor supply.

## SD writes and loss of power

**Stop logging and wait for confirmed completion before removing power or the card.** J7 has permanent 3.3 V while the board runs. The [SD physical layer, write timeout](https://www.sdcard.org/cms/wp-content/themes/sdcard-org/dl.php?f=Part1_Physical_Layer_Simplified_Specification_Ver7.10.pdf#page=93) allows hundreds of milliseconds of busy time, including up to 500 ms in specified SDXC/SDUC cases. VEH_OK is an inhibit signal. It cannot guarantee time to finish a sector or filesystem update.

For a 200 mA card write, the [energy calculation](load-screen.json) gives about 147, 568 and 1,328 µs respectively from a 9, 12 or 16 V feed to the 6.8 V U1 input floor. It uses the energy difference ½C(Vstart² − Vend²) in the 31.4 µF nominal C1/C3/C15 bank at TP2 with JP5 open and constant converter input power. At 12 V, 500 ms would require about 27,600 µF even under these assumptions. If TP2 follows VEH_OUT minus 0.8 V on a slow fall, the nominal U16 trip leaves 9.5 µs and its low trip leaves none. U2 may continue regulating longer. Wiring, U13, D12, converter shutdown, effective capacitance and rail loads change the timing.

With U2 abruptly off and only the nominal 57.5 µF on 3.3 V carrying the write load, 3.3 to 3.0 V takes 35 µs. From U21's lowest trip to the CAN transceivers' 2.8 V VIO minimum takes 8.1 µs. Measure actual time to gate isolation, use recoverable records and check existing data after random power cuts. A supervisor cannot guarantee flash integrity during an interrupted write.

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
| Live capture, empty J7 | 0.327 A | 0.802 A | 0.00217 A²s |
| Card idle, +5 mA | 0.331 A | 0.798 A | 0.00223 A²s |
| Logging, +60 mA | 0.377 A | 0.752 A | 0.00288 A²s |
| Write, +200 mA | 0.492 A | 0.636 A | 0.00492 A²s |
| Write probe, +450 mA | 0.699 A | 0.430 A | 0.00991 A²s |
| 500 mA ESP, no card, buses dominant | 0.640 A | 0.489 A | 0.00829 A²s |
| 500 mA ESP + 200 mA SD or 700 mA ESP alone, buses dominant | 0.760 A | 0.368 A | 0.01172 A²s |
| 700 mA ESP alone, buses dominant, 70% conversion | 0.898 A | 0.230 A | 0.01635 A²s |
| 700 mA ESP + 450 mA SD, buses dominant | 1.122 A | 0.007 A | 0.02548 A²s |
| Same combined probe at 70% conversion | 1.329 A | −0.201 A | 0.03577 A²s |

Keep transmissions, logging and RF off at startup. Wait for stable rails and verified interlock release before enabling loads. The combined probe leaves only 7 mA at nominal efficiency and exceeds the low current limit at 70%. The fuse integral is a demand estimate with no credit for current limiting. On the bench, check for auto-retry, reset loops and card power-up current even if logging stays off.

The model applies full loads at 4.75 V and 6.5 V at the converter pins to probe early starts. These points are below their specified minimums. The screen includes bleeders and divider demand, excludes converter internal capacitance, output charging and control loops, and assumes JP4 open. U14 C16/C17 charge on the host side. C18/C19 charge from 3.3 V. Confirm effective capacitances under bias. [F1](https://www.littelfuse.com/~/media/electronics/datasheets/fuses/littelfuse_fuse_468_datasheet.pdf.pdf) is a 2 A slow fuse with 50 A interrupt rating at 63 V DC. Verify source fusing and fault-current coordination.

C15 is the [Rubycon 50YXF22MEFCT15X11](https://www.digikey.com/en/products/detail/rubycon/50YXF22MEFCT15X11/3567105) 22 µF, 50 V radial. Its 100 kHz ripple rating is 150 mA at 105 °C. Verify the ripple through that capacitor, converter input bypassing and core temperature under the actual switching spectra. The model treats capacitance as ideal and omits ESR and current sharing.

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
