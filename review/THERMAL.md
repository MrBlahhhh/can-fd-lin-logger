# Rev I electrical demand and heat screening

**Use J1 for capture and leave JP5 open for USB data.** J7 remains fitted and logging is optional. The normal estimate assumes an empty socket. A card draws power whenever 3.3 V is present, even with logging disabled. Measure the chosen card, converter losses, diode heating and radio bursts in the actual enclosure. No safe cabin temperature or immunity rating has been established.

## DC demand

| 12 V allocation | 3.3 V load | 5 V load | J1 current | J1 power | D12 heat |
|---|---:|---:|---:|---:|---:|
| Live, no card | 299.0 mA | 30 mA | 131 mA | 1.568 W | 99 mW |
| Card idle, +5 mA | 304.0 mA | 30 mA | 132 mA | 1.589 W | 100 mW |
| Logging, +60 mA | 359.0 mA | 30 mA | 152 mA | 1.821 W | 116 mW |
| Write, +200 mA | 499.0 mA | 30 mA | 201 mA | 2.414 W | 155 mW |
| Write probe, +450 mA | 749.0 mA | 30 mA | 290 mA | 3.474 W | 226 mW |
| Stress, no card | 604.7 mA | 210 mA | 338 mA | 4.059 W | 261 mW |
| Stress with +200 mA SD | 804.7 mA | 210 mA | 409 mA | 4.911 W | 318 mW |
| RF peak, no card | 804.7 mA | 210 mA | 409 mA | 4.911 W | 318 mW |
| RF peak with +450 mA SD | 1,254.7 mA | 210 mA | 570 mA | 6.835 W | 446 mW |

The [sweep](load-screen.json) checks 9, 12, 14.4 and 16 V at J1. It flags 7 and 20 V outside the nominal cold-start window. At 9 V simultaneous RF and card demand draws 778 mA and dissipates 614 mW in D12. Live, logging and both stress cases are the continuous thermal probes. Keep RF and logging off at startup and stop writes before key-off. See [power loss and inrush](INPUT.md).

- The [DOIT ESPS3-32E-N16R8 manual](https://datasheet.lcsc.com/datasheet/pdf/91526386e499bed82a740e5aa2bd91c0.pdf?productCode=C49164661#page=11) warns that RF calibration may exceed 500 mA. The model uses 200 mA live, 500 mA sustained stress and 700 mA as a peak probe. Measured duration and maximum current are unknown. The ESP budget includes TWAI. Each MCP2518FD has a 20 mA allowance.
- Both [JWT 40 MHz oscillators](https://www.lcsc.com/product-detail/Oscillators_JWT_C2831465.html) receive 10 mA each. U16–U21, timing and interlock pulls receive 5 mA together. LEDs, SD signal pulls, LIN_HOLD steady bias and other small loads share another 20 or 25 mA. These allowances need checking during high SPI activity, SD transfers and TX heartbeat.
- The SD scenarios are allocations. Actual startup, idle, write and background housekeeping vary by card. The [Hirose DM3AT](https://www.hirose.com/en/product/p/CL0609-0031-0-00) lists 0.5 A and 100 mΩ contact resistance. At 450 mA, 100 mΩ each for VDD and VSS adds 90 mV loop drop and 40.5 mW within the card power budget. Measure at J7.4 relative to J7.6. J7.10 belongs to the detect switch. No card power return is assigned to that pin.
- All three CAN enables and both LIN controls are budgeted high. The three S pull-ups, three CAN gate pulldowns, R18 and R403 add 5.23 mA. [TJA1051T/3 Table 7](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=8) supplies 0.25/0.50 mA per VIO and 10/70 mA per VCC for recessive/dominant budgeting. Stress uses continuous dominant demand into 60 Ω. The model deposits even remote load power as heat on the board. There are no local terminators.
- [U8](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf#page=6) draws 0.65 mA recessive or 5 mA dominant from VEH_OUT. JP4 is open. R29/R30 draw about 6 mA at 12 V. R31/R32 add about 63 µA. F1 uses 32.5 mΩ, [U13](https://www.ti.com/lit/ds/symlink/tps2660.pdf) uses 150 mΩ plus 550 µA for itself and the input divider, and D12 drops an assumed 0.8 V.
- [U14](https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf#page=3) contributes 8 mA on each side. An active USB host adds 40 mW plus a separate upper allowance of 4.95 mW for CC. That heat is placed at the isolated end of U14, excluded from the J1 current. Vehicle results use JP5 open. Fitting JP5 while on vehicle power adds U15 losses and R27/R28 demand, about 162 mW of preload alone at 9 V, even if D11 stays off.

## Running from USB alone

This is an **opt-in bench mode**, with JP5 fitted before applying power and J1 absent. U8 has no intended supply, the CAN drivers are held silent and the three 5 V CAN loads use 2.5 mA each. The estimates retain the full gate pull allowance as a guard band. They assume 9 V out of U15, 0.4 V across D11, R27 and R28 present and 84% conversion. VBUS power below excludes CC. The thermal model includes CC separately.

| ESP and SD allocation | U15 output | VBUS power | At 5 V | U15 3 W margin |
|---|---:|---:|---:|---:|
| 200 mA, no card | 1.460 W | 1.778 W | 356 mA | +1.540 W |
| 200 mA + 5 mA idle | 1.480 W | 1.802 W | 361 mA | +1.520 W |
| 200 mA + 60 mA logging | 1.707 W | 2.072 W | 414 mA | +1.293 W |
| 200 mA + 200 mA write | 2.282 W | 2.757 W | 551 mA | +0.718 W |
| 200 mA + 450 mA probe | 3.310 W | 3.980 W | 796 mA | −0.310 W |
| 500 mA, no card | 2.717 W | 3.274 W | 655 mA | +0.283 W |
| 700 mA RF peak, no card | 3.539 W | 4.253 W | 851 mA | −0.539 W |
| 700 mA RF peak + 450 mA SD | 5.389 W | 6.456 W | 1,291 mA | −2.389 W |

Use USB-only power for light bench work with J7 empty, radio off and transmission disabled. A high-current port cannot raise U15's 3 W capacity. The [B0509S-3WR2](https://atta.szlcsc.com/upload/public/pdf/source/20230831/A5AD935DE9A614A425F1B858D17F8F4B.pdf) specifies 4.5–5.5 V input and 34–333 mA output. A 4.5 V connector supply loses further voltage in Q5, the shunt and copper. Its 84% minimum is a full-load figure. Check light-load output, cable drop, repeated connection, and the lowest 3.3 V and 5 V values. U15 derates from 71 °C toward 1.5 W at 85 °C, just 40 mW above the empty-socket estimate.

With JP5 open, U14's maximum upstream idle budget is 2.3 mA. That leaves 0.2 mA for other VBUS leakage within [the 2.5 mA USB suspend budget](https://ww1.microchip.com/downloads/en/AppNotes/AN19.7-Application-Note-DS00002950A.pdf#page=2). Confirm idle and suspend at the actual connector. With JP5 closed, U15's fixed preload alone requires at least 32.4 mA from 5 V under ideal conversion at 9 V output. No circuit reads the CC current advertisement or turns off U15 for suspend. Use an explicitly suitable continuously powered bench source. Keep JP5 open on a standard USB data port.

## Regulator and diode margins

[U1](https://www.lcsc.com/datasheet/C42163271.pdf) specifies 6.8–36 V in and 5 V at 1 A. [U2](https://www.lcsc.com/datasheet/C46641459.pdf) specifies 6–36 V in and 3.3 V at 2 A. The manufacturer's typical full-load efficiency at minimum and maximum input is 93/85% for U1 and 89/85% for U2. Assumed operating efficiencies are 85/84% plus the separate maximum no-load currents of 1.5/1 mA. Real efficiencies, especially at low demand, need measurement.

At 9 V during simultaneous RF and SD peaks, assume 65 mΩ for F1 and 250 mΩ for U13. A 1.10 V drop across [D12](https://www.microdiode.com/file/products/pdf/MDD-S2A%20THRU%20S2M%20SMA%20250415.pdf) leaves 7.64 V at TP2 and 8.74 V on VEH_OUT. A 1.30 V cold sensitivity leaves 7.44 V at TP2, 0.64 V over U1's minimum before downstream copper losses. D12 then sees 0.832 A and 1.081 W. The 1.10 V value is specified at 2 A and 25 °C. The higher drop and combined resistances are hypothetical. The 2 A diode rating requires the specified lead temperature and the manufacturer's 65 °C/W figure assumes 50 × 50 mm copper pad areas. Use actual board temperatures for derating.

For the intended input range U1 starts derating around 80 °C, U2 around 71 °C. U2's still-air curve falls to 0.8 A at 85 °C, about 5 mA below the sustained SD stress case and 455 mA below the combined burst probe. Even 0.6 m/s airflow only gives 1.2 A at 85 °C. Do not infer pulse capability from continuous ratings. Measure local air, case temperatures and burst timing.

[U2's manual, pp. 2–4](https://datasheet.lcsc.com/datasheet/pdf/73f111cb54c6627c4e04adebee24da72.pdf?productCode=C46641459#page=2) allows 180 mV peak-to-peak ripple below 400 mA, including the live and logging estimates. Separately, −4% full-load accuracy gives 3.168 V, below both the 3.189 V worst-case U21 and 3.179 V worst-case U20 rising thresholds. A low unit may keep transmission or LIN inhibited. Check both releases and droop at the supervisors, U3, U14 and J7. A 150 mV negative step from 3.168 V could also cross U14's 3.1 V lower electrical test limit. These sensitivities combine separate test conditions.

## Thermal sensitivity

Peak modeled top-board rise in °C above local air at 12 V. The heat-transfer coefficient applies to each face. The 0% and 25% columns vary effective outer copper fill.

| Operating point | W/(m²·K) per face | 0% outer | 25% outer |
|---|---:|---:|---:|
| Live, no card | 6 | 29.6 | 26.5 |
| | 12 | 19.2 | 16.6 |
| | 20 | 14.5 | 12.4 |
| Logging | 6 | 33.6 | 30.7 |
| | 12 | 21.1 | 18.6 |
| | 20 | 15.6 | 13.5 |
| Stress, no card | 6 | 73.1 | 65.6 |
| | 12 | 47.4 | 41.1 |
| | 20 | 35.8 | 30.5 |
| Stress with SD | 6 | 84.8 | 77.6 |
| | 12 | 53.3 | 47.2 |
| | 20 | 39.2 | 34.1 |

The [solver](../gen/load_screen.py) uses a 92 × 80 mm, 1.6 mm board with two thermal sheets. Each includes 15.2 µm inner copper per [JLC04161H-2116](https://jlcpcb.com/impedance), plus the assumed contribution from 35 µm outer copper. The model reads the USB island outlines from the generator and uses FR-4 conduction across the gap. U14 deposits its heat at separate rows. U15 in bench mode places all loss at the two pin pairs. The air-cooled case and cable heat paths are omitted. USB-only live rise is 24–47 °C near U15 under the modeled cooling.

Conductivities are 385 W/(m·K) for copper and 0.30 for FR-4. U3 pad 41's twelve 0.2 mm barrels with assumed 20 µm plating lower the 6 W/(m²·K), zero outer-fill stress peak by 2.1 °C without a card and 1.4 °C with one. Feeding U3 heat through the perimeter alone gives a 79 °C rise at 25% outer copper and 6 W/(m²·K) in the SD stress case. See the [separate routed-geometry check](THERMAL-AUDIT.md).

Run `OPENBLAS_NUM_THREADS=1 python3 -B gen/load_screen.py` with NumPy. Power balance and the sheet equations are checked. Refining 1 mm cells to 0.5 mm changed distributed vehicle peaks by under 0.13 °C, perimeter results by under 0.39 °C and USB-only peak by under 0.52 °C. This bounds mesh sensitivity in the simplified model. Before use, measure all converters, D12, U3, U13, U14, F1, J7 and the bus interfaces in the intended enclosure through sustained traffic, radio use, resets and source changes.
