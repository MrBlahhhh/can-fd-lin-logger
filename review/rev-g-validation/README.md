# Rev G CAN FD and LIN logger validation

**Historical evidence.** Use the pinned Rev G commit below when following code references or replaying these scripts. The current [Rev H checks](../VALIDATION.md) use different hardware and generators.

27 December 2026 · [Reviewed hardware and manufacturing files](https://github.com/MrBlahhhh/can-fd-lin-logger/tree/d2948412595bce38c9d3246c414e46b62b821c71) · public main at d294841

**Decision — hold the assembly order.** The board has the intended architecture and can be reproduced. The new USB supply creates unresolved vehicle-feed, host-current and powered-wiring faults. Resolve those before treating the design as suitable for general laptop or vehicle use. No hardware measurements, firmware tests or orders were made.

## Decisions before release

1. Check the powered disconnect first. A light load can leave J1 near 8.7 V in the simplified model. Design for blocking at low reverse current if the input must go dead.
2. Define the USB host and permitted modes. The preload alone exceeds standard USB suspend current. A 200 mA card allocation pushes even the silent estimate above 500 mA.
3. Address the powered miswire case. A reversed vehicle feed no longer guarantees that the bus drivers have lost power.
4. Confirm reflow limits at J7 and U3. The factory estimate depends on them.
5. Test startup, simultaneous logging, enclosure temperatures and emissions on a protected bench before use in either vehicle.

## What passed

| Intent | Result on this revision |
|---|---|
| Logging and controlled TX on four networks | J2 and J4 have independent MCP2518FD controllers and SPI buses. J3 uses the S3's Classical CAN peripheral. All three have TJA1051T/3 transceivers with separate silent control. J5 has LIN RX, TX and wake with the TLIN1029A. Hardware supports both directions. Actual simultaneous throughput, timestamps, drops, echo and commanded transmission remain open. |
| Compact build and harness | Four layers, 92 × 64 mm, original Ryan shield on the back, five removable spring plugs, U.FL antenna, one-bit microSD. Header gaps are 5.25, 4.60, 4.60 and 1.55 mm. Optional guide CAD accepted all five intended plugs and blocked 20 cross-port and 25 inverted placements. Without it the three CAN plugs interchange. Check printed guide, button and antenna access, retention, tall converters and cable clearance physically. |
| ESP32 and default states | DOIT ESPS3-32E-N16R8 specifies 16 MB flash and 8 MB PSRAM. Reserved memory lines are unused. GPIO12–14 gate pulldowns and S pull-ups default CAN to silent when the ESP releases those pins. GPIO4 and GPIO2 separately allow LIN operation and TX. Confirm GPIO47/48 voltage on the actual module. A retained high bypasses these passive defaults. |
| Schematic and routing | 127 references in the electrical manifest, 417 pins, 82 nets, 10 functional drawings plus overview. Layout and navigation checks passed. ERC, DRC before and after fill, unrouted connections and parity errors all zero. Rebuild reproduced all 1,012 route segments and vias. Original logo geometry passed. |
| USB and SD | USB pad-center skew of 0.000008 and 0.000307 mm at J6, 0.000291 mm on the regenerated device pair. CLK, CMD and DAT0 span 16.6948–16.6984 mm including R24 pad span. No missing references among 5,578 ground samples. On JLC04161H-2116 the modeled coupled USB sections are 87.8–92.8 Ω differential and SD is 45.7 Ω single-ended. Confirm stack, impedance, both plug orientations, USB recovery and card timing on hardware. |
| Factory data | Both quote ZIPs matched regenerated BOM, placement, notes and 12 CAM files each after ignoring KiCad creation timestamps. Full build has 45 codes and 123 placements. The hand-fit option omits only U3 and its paste apertures. All 29 files in the review directory agreed with the source after rerunning the generators and simulations. |

## 1. USB takeover can leave the vehicle input energized

**Laptop (J6).** The [pad and net checks](../../gen/verify.py#L90) show no sustained DC path from the vehicle to the laptop's VBUS in the intended wiring. U14 isolates data, U15 isolates power and D11 blocks the vehicle rail from U15's output. On the host side, C20 can discharge back toward VBUS through [Q5](https://www.aosmd.com/res/datasheets/AO3401A.pdf#page=2) as VBUS falls. This charge comes from USB. Measure the transient with the cable connected while switching host power off.

**Vehicle input (J1).** The possible reverse feed goes from USB through the logger to the vehicle connector. It depends on U13's previous state. See [input circuit](../../gen/design.py#L68), [USB circuit](../../gen/usb_f.py#L60) and [source claims](../INPUT.md#L34).

At cold USB startup with J1 absent, U13 should be off. Start from 12 V and then open the positive lead with USB present and U13 is already on. At about 8.6 V after D11, the rail is still above the modeled 7.93 V maximum falling undervoltage threshold. The [TI TPS26600 table and Fig. 65](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=8) give a 5–15 mV reverse trip and hysteresis. At 150 mΩ, a 300 µA bias plus the 152 kΩ divider produces only about 0.054 mV. This can leave the pass FETs on.

The [two-step-size RC sensitivity](handover.py) predicts **8.68 V open and 8.66 V with a 1 kΩ test load** on the fused input 2 ms after removing 12 V. The 100 Ω case trips. [Raw results](handover.txt) include two switch assumptions. This simplified calculation identifies a possible failure. It uses a linearized USB source, simplified switch and diode, and nominal capacitors. Hardware may behave differently. Ripple, contact bounce, active regulation and the actual harness can change the outcome.

**How to clear it.** On an isolated, fused, current-limited fixture, compare cold USB-only startup with USB already connected and a live J1 subsequently opened. Leave J1.4 referenced. Log J1.1, U13 IN and OUT, current direction and rail minima through open circuit, light loads, both source orders and a slow sweep across crossover. Verify the host side separately with J1 live and VBUS unpowered. If J1 must always be dead after disconnect, ensure hardware blocks reverse current at light load even after prior forward conduction. Recheck the 9 V input margin, transient ratings and heat after any change.

## 2. Standard USB power and logging load

The two 5.1 kΩ CC resistors identify a sink. No circuit reads available current or gives the processor independent vehicle power-good. Q5 is enabled by a passive network. At nominal output R27 and R28 draw 18 mA at 9 V even if J1 carries the whole board. That alone needs **at least 32.4 mA at 5 V** with ideal conversion. A standard USB 2.0 host allows 2.5 mA average in suspend, 100 mA before configuration and up to 500 mA after grant. See [Microchip AN19.7, Table 2-2](https://ww1.microchip.com/downloads/en/AppNotes/AN19.7-Application-Note-DS00002950A.pdf#page=2). A higher-current source can change the available budget. The design cannot sense such an advertisement. The 3 W converter ceiling remains.

I varied only the card demand with a 200 mA ESP allocation in the [original model](../../gen/load_screen.py#L66). The separate silent estimate allows 2.5 mA per CAN VCC instead of 10 mA, removes seven gate-current allowances and excludes CC dissipation from VBUS. See [NXP Table 7](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=8), [load results](usb_check.txt) and [silent sensitivity](passive.txt).

| Card allocation | Original model at 5 V | U15 output | Silent estimate at 5 V | U15 output, silent |
|---|---:|---:|---:|---:|
| 60 mA | 425 mA | 1.75 W | 387 mA | 1.59 W |
| 200 mA | 562 mA | 2.32 W | 524 mA | 2.17 W |
| 450 mA | 807 mA | 3.35 W | 769 mA | 3.19 W |

These are demand estimates. Only measurements can establish burst duration and whether stored energy bridges the deficit. With no card demand and 500 mA allocated to the ESP, the original model still asks for 660 mA at 5 V. The combined sustained stress case needs 4.73 W out of U15. Automatic crossover can occur with transmit, radio or a card write already active.

[EVISUN B0509S-3WR2, pp. 1–5](https://atta.szlcsc.com/upload/public/pdf/source/20230831/A5AD935DE9A614A425F1B858D17F8F4B.pdf) lists 4.5–5.5 V in and 34–333 mA out for its characterized range. The 18 mA preload meets the suggested 5–10% dummy-load guidance but falls below the 10% regulation curve. J1 priority at 9 V and uninterrupted cranking remain unverified. A 4.5 V connector input leaves U15 below its minimum after Q5 and trace loss. The 10 ms RC controls the gate. With a 5 V step [Q5's threshold range](https://www.aosmd.com/res/datasheets/AO3401A.pdf#page=2) is reached after roughly 1–3 ms. The actual switch-output rise time and peak inrush need measurement. The module does not specify hot-plug support.

**How to clear it.** Define which ports support data only, reduced logging and full operation. Provide hardware control of the isolated supply for default-current startup and suspend, source detection and a defined response to loss of J1. Characterize low VBUS, cable drop, repeated hot-plug, suspend, SD writes, radio initialization and source changes under load. If full four-channel operation from USB is required, size both the negotiated input and converter for that load, or limit the exposed operating modes. Preserve USB ground separation.

## 3. Wiring faults, reset and transmission

The [reverse-wiring test](../../gen/fault_screen.py#L198) uses USB presence only to index counters and then asserts equal totals. It counts combinations successfully. It never changes the electrical state of the powered transceivers. U15 feeds the logger downstream of U13, so losing or reversing J1 can leave the ESP, CAN and LIN powered even while U13 protects its own input.

For example, place vehicle +16 V on J1.4 and assume USB maintains 8.6 V relative to that local ground. With JP4 closed and LIN at chassis potential, the external bias branch sees 24.6 V before D9's drop. At 990 Ω this is up to **24.85 mA and 0.61 W**. That is below R406's nominal 2 W but is an unintended feed into another circuit. JP4 open removes that branch. [U8 still has internal LIN bias in normal and standby modes](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf#page=8).

A more serious separate risk remains. With positive on J1.4 a second chassis connection, including grounded antenna hardware or test gear, can short around both F1 and U13. The isolated USB shell normally avoids that second return. Use the [fused, single-return harness](../../HARNESS.md) and keep JP4 open on an existing network. USB-only bench power does not establish a common reference with an external vehicle bus. Physical keying helps with plug placement. Wires can still be reversed inside a plug.

**How to clear it.** Separate powered and unpowered fault cases in the tests. For the desired fail-silent behavior, independently inhibit TX if the intended reference or power is invalid. Scope S, TXD, LIN EN, gate signals and bus levels through cold start, reset during active TX, ROM boot, partial rail loss and source transfers. Look for unintended ACKs, error frames or LIN dominant pulses. Use isolated fixtures, never the vehicle for fault injection. Do not reuse Rev E firmware. Its CAN enable polarity is reversed. Confirm the actual module's memory and [GPIO47/48 voltage domain](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf#page=18) before using 3.3 V pull-ups. Check USB re-enumeration after reset because U14 PIN tracks VDD2 independently of EN.

## 4. Heat, input protection and EMI

The standard [input model](../INPUT.md) reran 16 cases. At 16 V the combined RF and card sensitivity has just 36 mA modeled startup margin, becoming a 168 mA deficit at 70% converter efficiency. The USB-only startup path bypasses that modeled eFuse ramp. The negative-clamp extreme with 19 V held on the output exceeds U13's differential limit. Stay within the suppressed accessory-feed assumptions. No raw-battery, automotive pulse or load-dump qualification follows.

| Condition in 25 °C air | Modeled peak PCB temperature | Scope |
|---|---:|---|
| Vehicle logging | 46–50 °C | Original routed model and both module heat distributions |
| Sustained vehicle stress | 83–91 °C | Same. High thermal risk even before a hot enclosure |
| USB logging | 64.5–65.5 °C | Three grids, distributed U3 heat. Peak near U15's host pins |
| Vehicle logging with USB attached | 48–52 °C | Additional sensitivity using distributed U3 heat, 9 V preload and 60% or 84% U15 efficiency |
| Vehicle stress with USB attached | 85–86 °C | Same added loads and distributed U3 heat. The original perimeter-only case can be hotter |

The vehicle model includes U14 host demand but omits R27/R28 and unloaded U15 loss. The added sweep includes 162 mW of bleeders plus a range of conversion losses, with D11 off. U15 light-load efficiency is unknown. These are steady PCB temperatures from heat-spreading models with 10 W/(m²·K) on each face. Component temperatures, actual workload duration and enclosure air need measurements. [Additional results](usb_check.txt) include top-copper temperatures near selected pads. [Original solver output](copper.txt) covers actual routing and DC loss. At 85 °C ambient U15 derates to 1.5 W, below the 1.75 W logging estimate. The [HRO J6 drawing](https://www.lcsc.com/datasheet/lcsc_datasheet_2205251630_Korean-Hroparts-Elec-TYPE-C-31-M-12_C165948.pdf) and [Hirose J7 specification](https://www.lcsc.com/datasheet/lcsc_datasheet_2410121938_HRS-Hirose-DM3AT-SF-PEJM5_C114218.pdf) give an overlapping operating range of only −25 to +80 °C before other parts, self-heating or margin.

The [field screen](../EMI.md) reproduced 624 normalized samples on two meshes from 80 MHz to 2.6 GHz. SD CMD showed the largest sampled pickup and common-mode USB the strongest normalized radiation. It excludes U15 switching, conducted noise, the actual harness, both external bus types, the host USB cable and the radio. Check the converter input filter against EVISUN's example and measure actual cable common-mode current, conducted noise, immunity and emissions. No EMC certification is implied.

## 5. Factory fit and cost

The catalog check found enough stock for ten builds across all 45 fitted codes at review time. The removable four-way spring plug had exactly ten, with no spare. The cost model requires at least three alternatives per fitted and spring-plug code. Its 16 assembly scenarios reran successfully. U15's drawing, KiCad pads and CPL orientation agree. Confirm physical enclosure clearance and through-hole processing.

Full Economic assembly including through-hole parts with loose spring plugs estimates **$161.84 for two, $194.08 for three, $253.73 for five and $382.90 for ten**. At three, JLCPCB accounts for $184.65, the plugs $9.43. Hand-fitting U3 alone saves just $3.12 for the batch. The modeled Standard alternative with plugs is $230.73 for three before possible rails. The 64 mm side is below Standard's 70 mm single-board minimum. Check tooling edges. Shipping, taxes, special fabrication and test are outside these estimates. See [cost breakdown](../COST.md) and [rerun](cost.txt).

**Confirm the assembly profile before ordering.** [JLCPCB](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) lists a fixed 255 ± 5 °C Economic profile. [Hirose J7](https://www.hirose.com/product/download/?distributor=chip1&lang=en&num=DM3AT-SF-PEJM5&type=2d#page=2) recommends a peak no higher than 250 °C and [DOIT U3](https://datasheet.lcsc.com/datasheet/pdf/91526386e499bed82a740e5aa2bd91c0.pdf?productCode=C49164661#page=13) recommends 240–250 °C. Verify temperatures at the actual parts. The oven setting alone cannot prove damage or compatibility. Hand-fitting only U3 leaves the J7 question. J6 has four shared USB pads, so 392 nominal SMT joints represent 388 distinct lands. Billing by physical land would change three-board totals by about two cents.

## Evidence and reproduction

Tests ran from a clean archive, leaving the tracked board, schematic and releases untouched. The [reference checksums](checksums.txt) cover the pinned Rev G board, schematic, manifest, both manufacturing archives and all 29 original review files. See the [KiCad results](kicad.txt), [routed thermal output](copper.txt), [impedance](impedance.txt), [field results](../field-screen.csv), [guide test](mechanical.txt) and [release comparison](release_check.txt).

### Reproduce the review

From a full Git clone containing the reviewed commit, install the [project dependencies](../../README.md#reproduce-the-checks). The reference run used KiCad 10.0.8, NumPy, SciPy, [KiPI 9cf1fcc](../THERMAL-AUDIT.md), [kicad2ems 0.4.0.dev0](../EMI.md) with its compiled solver, and the project's Playwright setup. Run from the repository root on Linux.

```bash
bash review/rev-g-validation/recheck.sh
```

The [script](recheck.sh) uses python3 unless IMPEDANCE_PYTHON, KIPI_PYTHON or FIELD_PYTHON point to separate interpreters. KIPI_PATH and FIELD_PATH can add directories to the corresponding Python import paths. Set NODE_PATH if Playwright is installed outside the repository.

The script exports the reviewed commit to a fresh temporary folder, checks the original files, reruns the generators and solvers, then compares the results. Look for 624 field samples and a successful exit. The printed folder contains the logs under .build. Exact comparisons can reflect differences in tool versions, floating-point output, installed fonts or PDF rendering. The script uses the frozen catalog snapshot and does not contact a vehicle or factory.

The next evidence needed is measured hot-disconnect current, USB startup and suspend current, 3.3 V rail minimum during card and RF bursts, reset waveforms, controlled four-bus captures with sequence and loss counts, and component temperatures inside the enclosure. Confirm wiring, network rates and decoding on each target vehicle separately. The logger alone cannot create additional ECU telemetry.
