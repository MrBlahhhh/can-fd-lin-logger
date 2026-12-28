# Rev H electrical demand and heat screening

**Use J1 for live capture. Leave JP5 open when using USB for data.** The no-card version removes storage demand and uses that space for hardware transmit supervision. Converter losses, the power diode and radio activity still require thermal tests in the actual enclosure. Estimates below are model outputs. No safe cabin temperature or immunity rating has been established.

## DC demand

| 12 V allocation | 3.3 V load | 5 V load | J1 current | J1 power | D12 heat |
|---|---:|---:|---:|---:|---:|
| Live capture | 279.0 mA | 30 mA | 124 mA | 1.483 W | 93 mW |
| Sustained stress | 584.7 mA | 210 mA | 331 mA | 3.974 W | 256 mW |
| RF peak sensitivity | 784.7 mA | 210 mA | 402 mA | 4.826 W | 312 mW |

The [sweep](load-screen.json) checks 9, 12, 14.4 and 16 V at J1. It flags 7 and 20 V outside the nominal cold-start window. At 9 V the RF peak case draws 546 mA and dissipates 428 mW in D12. Only live and stress are used as continuous vehicle loads. See [input startup](INPUT.md) for charging current and load steps.

- The [DOIT ESPS3-32E-N16R8 manual](https://datasheet.lcsc.com/datasheet/pdf/91526386e499bed82a740e5aa2bd91c0.pdf?productCode=C49164661#page=11) warns that RF calibration may exceed 500 mA. The model uses 200 mA live, 500 mA sustained stress and 700 mA as a peak probe. Measured duration and maximum current are unknown. The ESP budget includes TWAI. Each MCP2518FD has a 20 mA allowance.
- U16–U19 and their additional pulls receive 5 mA together. Eight 10 kΩ resistors at 3.3 V and −1% would consume 2.67 mA if all conducting. The balance covers logic and timing currents by assumption. Status LEDs and other small loads receive 20 or 25 mA. Check high SPI activity and TX heartbeat on hardware.
- All three CAN enables and both LIN controls are budgeted high. The three S pull-ups, three CAN gate pulldowns, R18 and R403 add 5.23 mA. [TJA1051T/3 Table 7](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=8) supplies 0.25/0.50 mA per VIO and 10/70 mA per VCC for recessive/dominant budgeting. Stress uses continuous dominant demand into 60 Ω. The model deposits even remote load power as heat on the board. There are no local terminators.
- [U8](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf#page=6) draws 0.65 mA recessive or 5 mA dominant from VEH_OUT. JP4 is open. R29/R30 draw about 6 mA at 12 V. R31/R32 add about 63 µA. F1 uses 32.5 mΩ, [U13](https://www.ti.com/lit/ds/symlink/tps2660.pdf) uses 150 mΩ plus 550 µA for itself and the input divider, and D12 drops an assumed 0.8 V.
- [U14](https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf#page=3) contributes 8 mA on each side. An active USB host adds 40 mW plus a separate upper allowance of 4.95 mW for CC. That heat is placed at the isolated end of U14, excluded from the J1 current. Vehicle results use JP5 open. Fitting JP5 while on vehicle power adds U15 losses and R27/R28 demand, about 162 mW of preload alone at 9 V, even if D11 stays off.

## Running from USB alone

This is an **opt-in bench mode**, with JP5 fitted before applying power and J1 absent. U8 has no intended supply, the CAN drivers are held silent and the three 5 V CAN loads use 2.5 mA each. The estimates retain the full gate pull allowance as a guard band. They assume 9 V out of U15, 0.4 V across D11, R27 and R28 present and 84% conversion. VBUS power below excludes CC. The thermal model includes CC separately.

| ESP allocation | U15 output | VBUS power | At 5 V | U15 3 W margin |
|---|---:|---:|---:|---:|
| 200 mA | 1.378 W | 1.680 W | 336 mA | +1.622 W |
| 500 mA | 2.635 W | 3.177 W | 635 mA | +0.365 W |
| 700 mA RF peak | 3.457 W | 4.155 W | 831 mA | −0.457 W |

Do not initialize the radio or enable transmitting in bench mode. A high-current port cannot raise U15's 3 W capacity. The [B0509S-3WR2](https://atta.szlcsc.com/upload/public/pdf/source/20230831/A5AD935DE9A614A425F1B858D17F8F4B.pdf) specifies 4.5–5.5 V input and 34–333 mA output. A 4.5 V connector supply loses further voltage in Q5, the shunt and copper. Its 84% minimum is a full-load figure. Check light-load output, RF startup, cable drop, repeated connection, and the lowest 3.3 V and 5 V values. U15 derates from 71 °C toward 1.5 W at 85 °C, just 0.12 W above the live estimate.

With JP5 open, U14's maximum upstream idle budget is 2.3 mA. That leaves 0.2 mA for other VBUS leakage within [the 2.5 mA USB suspend budget](https://ww1.microchip.com/downloads/en/AppNotes/AN19.7-Application-Note-DS00002950A.pdf#page=2). Confirm idle and suspend at the actual connector. With JP5 closed, U15's fixed preload alone requires at least 32.4 mA from 5 V under ideal conversion at 9 V output. No circuit reads the CC current advertisement or turns off U15 for suspend. Use an explicitly suitable continuously powered bench source. Keep JP5 open on a standard USB data port.

## Regulator and diode margins

[U1](https://www.lcsc.com/datasheet/C42163271.pdf) specifies 6.8–36 V in and 5 V at 1 A. [U2](https://www.lcsc.com/datasheet/C46641459.pdf) specifies 6–36 V in and 3.3 V at 2 A. The manufacturer's typical full-load efficiency at minimum and maximum input is 93/85% for U1 and 89/85% for U2. Assumed operating efficiencies are 85/84% plus the separate maximum no-load currents of 1.5/1 mA. Real efficiencies, especially at low demand, need measurement.

At 9 V and the RF allocation, assume 65 mΩ for F1 and 250 mΩ for U13. A 1.10 V drop across [D12](https://www.microdiode.com/file/products/pdf/MDD-S2A%20THRU%20S2M%20SMA%20250415.pdf) leaves 7.72 V at TP2 and 8.82 V on VEH_OUT. A 1.30 V cold sensitivity leaves 7.52 V at TP2, 0.72 V over U1's minimum before downstream copper losses. D12 then sees 0.577 A and 0.750 W. The 1.10 V value is specified at 2 A and 25 °C. The higher drop and combined resistances are hypothetical. The 2 A diode rating requires the specified lead temperature and the manufacturer's 65 °C/W figure assumes 50 × 50 mm copper pad areas. Use actual board temperatures for derating.

For the intended input range U1 starts derating around 80 °C, U2 around 71 °C. U2's still-air curve falls to 40% or 0.8 A at 85 °C, only 15 mA above the modeled 700 mA RF case after other loads. At 0.6 m/s the curve reaches 60% or 1.2 A. Measure local air, case temperatures and RF burst timing. U2 at −4% gives 3.168 V before ripple and distribution losses. A further 150 mV negative transient could cross U14's 3.1 V lower electrical test limit. Those are separate test conditions, combined here for sensitivity only.

## Thermal sensitivity

Peak modeled top-board rise in °C above local air at 12 V. The heat-transfer coefficient applies to each face. The 0% and 25% columns vary effective outer copper fill.

| W/(m²·K) | Live, 0% | Live, 25% | Stress, 0% | Stress, 25% |
|---:|---:|---:|---:|---:|
| 6 | 32.4 | 29.4 | 85.1 | 77.2 |
| 12 | 20.7 | 18.1 | 54.4 | 47.6 |
| 20 | 15.5 | 13.2 | 40.6 | 34.8 |

The [solver](../gen/load_screen.py) uses a 92 × 64 mm, 1.6 mm board with two thermal sheets. Each includes 15.2 µm inner copper per [JLC04161H-2116](https://jlcpcb.com/impedance), plus the assumed contribution from 35 µm outer copper. The model reads the USB island outlines from the generator and uses FR-4 conduction across the gap. U14 deposits its heat at separate rows. U15 in bench mode places all loss at the two pin pairs. The air-cooled case and cable heat paths are omitted. USB-only live rise is 23–47 °C near U15 under the modeled cooling.

Conductivities are 385 W/(m·K) for copper and 0.30 for FR-4. U3 pad 41's twelve 0.2 mm barrels with assumed 20 µm plating lower the 6 W/(m²·K) stress peak about 1.5 °C. Feeding U3 heat through the perimeter only raises the board peak about 77 °C above ambient in the 25% outer-copper, 6 W/(m²·K) case. See the [separate routed-geometry check](THERMAL-AUDIT.md).

Run `OPENBLAS_NUM_THREADS=1 python3 -B gen/load_screen.py` with NumPy. Power balance and the sheet equations are checked. Refining 1 mm cells to 0.5 mm changed distributed vehicle peaks by under 0.12 °C, perimeter results by under 0.21 °C and USB-only peak by under 0.49 °C. This bounds mesh sensitivity in the simplified model. Before use, measure all converters, D12, U3, U13, U14, F1 and the bus interfaces in the intended enclosure through sustained traffic, radio use, resets and source changes.
