# Rev G power and heat screening

**Do not qualify a hot or sealed enclosure from this model.** At 12 V, modeled logging raises the board peak 14–34 °C above local air. Sustained simultaneous stress raises it 37–93 °C. Even the logging case needs measurements inside the intended enclosure. The model predicts board surface rise, which does not establish junction temperature or allowable ambient.

## DC demand

| 12 V case | 3.3 V load | 5 V load | J1 current | J1 power | Nominal 3.3 V margin |
|---|---:|---:|---:|---:|---:|
| Logging | 334.0 mA | 30 mA | 128 mA | 1.54 W | 1.666 A |
| Sustained stress | 779.7 mA | 210 mA | 368 mA | 4.42 W | 1.220 A |
| Stress with 450 mA card | 1,029.7 mA | 210 mA | 451 mA | 5.41 W | 0.970 A |
| 700 mA RF calibration and 450 mA card | 1,229.7 mA | 210 mA | 518 mA | 6.21 W | 0.770 A |

The [DC sweep](load-screen.json) solves at 9, 12, 14.4 and 16 V. The highest requested input is 692 mA at 9 V with RF and card coincident. The 7 V and 20 V cases are outside the nominal cold-start window. [Startup sensitivity](INPUT.md) separately identifies a current-limit risk as the converters start. The last two rows estimate current only because the event durations are unknown.

- The [DOIT ESPS3-32E-N16R8 manual](https://www.lcsc.com/datasheet/C49164661.pdf) states that startup RF calibration can exceed 500 mA. It gives no guaranteed peak. The 700 mA scenario is a test point. Other ESP allocations are 200 mA logging and 500 mA stress, including the TWAI controller. Card allocations are 60 or 200 mA outside bursts. LEDs, other pull-ups and miscellaneous loads receive 20 or 25 mA.
- The [ADuM3160, Table 1](https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf#page=3) contributes up to 8 mA per side at full speed in the stated test. U14 adds 8 mA to the logger’s 3.3 V rail. The host separately supplies 40 mW at 5 V plus a conservative 4.95 mW for one energized CC resistor. This heat is included on the host island and excluded from J1 demand.
- All three CAN enables and both LIN controls are high in the budget. The three S pull-ups, three gate pull-downs, R18 and R403 together add 5.23 mA at 3.3 V using 5.1 kΩ minus 1%. Q2–Q4 conduct the S pull-up current. R25 is a pull-up on a strap input. No CAN terminator is installed on the board.
- U9 and U11 each draw an assumed 20 mA from 3.3 V. The three [TJA1051T/3 transceivers, Table 7](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=8) draw up to 0.25 or 0.50 mA on VIO and 10 or 70 mA on VCC, recessive or dominant, with 60 Ω external bus loading. Sustained dominant current is a budget assumption. TXD timeout, bus shorts and remote dissipation are not simulated.
- The [TLIN1029A-Q1](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf) is allocated 0.65 or 5 mA on protected input. JP4 is open. See the [LIN bias fault calculation](INPUT.md) before fitting it.
- F1 is modeled at 32.5 mΩ cold and [U13](https://www.ti.com/lit/ds/symlink/tps2660.pdf) at 150 mΩ. The eFuse and divider receive a 550 µA allowance. D1 is off in normal operation.

## Running from USB alone

With J1 dead, U15 supplies 9 V through D11 and the protected rail sits near 8.6 V. U15 is rated for 3 W. The table uses its 84% minimum full-load efficiency and the same demand cases as above.

| Case | U15 output | Port power | Port current at 5 V | Within U15's 3 W |
|---|---:|---:|---:|---|
| Logging | 1.75 W | 2.13 W | 0.43 A | Yes |
| Sustained stress | 4.73 W | 5.67 W | 1.13 A | **No** |
| Stress with 450 mA card | 5.76 W | 6.90 W | 1.38 A | **No** |
| 700 mA RF calibration and 450 mA card | 6.58 W | 7.88 W | 1.58 A | **No** |

**Firmware has to hold the load below 3 W on USB alone.** Keep CAN transmit off, defer Wi-Fi or run it at reduced power, and don't overlap radio and card writes. Nothing on the board measures the USB supply or tells the ESP32 which source is live. Logging fits a 500 mA port with about 75 mA spare. Startup RF calibration can briefly ask for more, so check that the 3.3 V rail holds during a cold start from a USB 2.0 port. U15 is unregulated. At 4.5 V in and its low output tolerance the protected rail falls to about 7.1 V, just above U1's 6.8 V minimum.

Putting all of U15's loss into its pins, with no credit for air over its case, gives a 28–57 °C rise at the host-side pins while logging. The [routed copper model](THERMAL-AUDIT.md) gives 40 °C. Both are pessimistic for a tall plastic module. U15 derates from 71 °C ambient to half power at 85 °C, which is below the logging load. Don't log from USB in a cabin near that temperature.

## Regulator limits

The [EVISUN K7805-1000R3](https://www.lcsc.com/datasheet/C42163271.pdf) is specified for 6.8–36 V in and 1 A out. The [EVISUN K7803-2000R3](https://www.lcsc.com/datasheet/C46641459.pdf) is specified for 6–36 V in and 2 A out. Page 2 gives **typical full-load** efficiency at minimum and maximum input. The values are 93/85% and 89/85% respectively. The solver assumes 85% and 84% plus the two no-load maximum currents of 1.5 and 1 mA as extra allowances. Actual light-load efficiency is unknown.

The page 3 curves for the intended input range start reducing U1 output at 80 °C and U2 at 71 °C. U2 has separate still-air and airflow curves. In still air it falls to 40%, or 0.8 A, at 85 °C. That barely covers the 0.780 A stress case. With 0.6 m/s it reaches 60%, or 1.2 A, still below the 1.230 A combined RF and card demand. Check both converter case temperatures and local air.

Capture 3.3 V at U3, U14 and the socket. A 4% low U2 output is 3.168 V before ripple and load steps. A further 150 mV negative transient would cross the 3.1 V lower bound used in U14’s electrical characteristics. This combination is a sensitivity example. The manufacturer tests steady output accuracy and transients under different conditions. Review the 5 V rail similarly at all three transceivers.

## Thermal sensitivity

Peak top PCB rise in °C above local air at 12 V. The columns vary the effective outer copper coverage. The heat transfer coefficient is a boundary condition on each face.

| Cooling per face, W/(m²·K) | Logging, no outer credit | Logging, 25% | Stress, no outer credit | Stress, 25% |
|---:|---:|---:|---:|---:|
| 6 | 34.2 | 30.9 | 92.7 | 84.5 |
| 12 | 21.8 | 19.1 | 58.3 | 51.4 |
| 20 | 16.1 | 13.9 | 42.9 | 37.2 |

The [solver](../gen/load_screen.py) deposits the combined vehicle and USB input power on a 92 × 64 mm board. It uses component placement, EVISUN case offsets and separate U14 lead rows. Two finite-volume sheets each include 15.2 µm inner copper per the [2116 section](https://jlcpcb.com/impedance) and either zero or 25% of 35 µm outer copper. The USB island has two separate inner pours. Its 1 mm gap conducts through FR-4 only. No heat path through the USB cable or isolator package is credited. The model omits other detailed copper cuts, individual traces, enclosure contacts and package junctions.

The 1.6 mm FR-4 stack and U3 pad 41’s twelve 0.2 mm barrels couple the sheets. Assumed conductivity is 385 W/(m·K) for copper and 0.30 for FR-4, with 20 µm barrel plating. The barrels lower modeled stress peak by 1.5–1.7 °C. Moving the same U3 heat entirely to the perimeter lands gives a board peak rise of 31.4 °C logging and 85.0 °C stress at 25% outer coverage and h = 6. This check cannot establish the effect of an unbonded center pad on module temperature or RF performance. Confirm DOIT assembly requirements.

Run `OPENBLAS_NUM_THREADS=1 python3 -B gen/load_screen.py` with Python 3 and NumPy. Both sheet equations and power balance are checked. Refining 1 mm cells to 0.5 mm changed the peak by under 0.1 °C with distributed U3 heat and under 0.2 °C with perimeter-only heat. The USB case, with its small pin areas, changed by up to 0.6 °C. This checks numerical convergence. Before vehicle use, measure local air, U1–U3, U13, U14, F1, card and bus-device temperatures at equilibrium with simultaneous radio, storage and bus traffic.

The [routed copper check](THERMAL-AUDIT.md) uses explicit foil and dielectric layers. The original 17.5 µm sensitivity case gave an 89.1 °C worst rise. Using the thinner specified foil here increases that modeled rise to 92.7 °C.
