# Rev D power and heat screening

The 2 A regulator provides nominal 3.3 V headroom in all three load cases. **A sealed, hot enclosure remains unqualified.** Use a vented case with space on both faces for the prototype and measure the temperatures under the actual workload.

## DC demand

| 12 V case | 3.3 V load | 5 V load | Input | Input power | 3.3 V headroom before derating |
|---|---:|---:|---:|---:|---:|
| Logging | 321.25 mA | 20 mA | 116 mA | 1.40 W | 1.68 A |
| Sustained stress | 766.5 mA | 210 mA | 360 mA | 4.32 W | 1.23 A |
| Stress with hypothetical 450 mA card burst | 1,016.5 mA | 210 mA | 443 mA | 5.32 W | 0.98 A |

Rev D uses the ESP32-S3 TWAI controller for CAN 2. Replacing the third external controller reduces modeled 3.3 V demand by 20.25 mA while logging and by 20 mA in both stress cases. The new transceiver adds 5 mA to the 5 V logging load. The ESP allocation includes the on-chip CAN work. Measure the change in CPU load and radio duty cycle in the final firmware.

The [TRACO TSR 2-2433](https://www.tracopower.com/sites/default/files/products/datasheets/tsr2_datasheet.pdf) and [TSR 1-2450](https://www.tracopower.com/sites/default/files/products/datasheets/tsr1_datasheet.pdf) run at assumed efficiencies of 84% and 86%, respectively. Actual efficiency, temperature derating, wiring loss, load steps and simultaneous input limits determine available current.

The [DC sweep](load-screen.json) covers 9, 12, 14.4 and 16 V. Peak requested input is 592 mA at 9 V in the card case. The 7 and 20 V cases lie outside the nominal cold-start window, so the solver skips them. See [input analysis](../gen/input_screen.py) for threshold, startup and fault sensitivity. DC inputs include a cold 32.5 mΩ fuse, [TPS26600](https://www.ti.com/lit/ds/symlink/tps2660.pdf) at 150 mΩ with a nominal 1.2 A limit, and 550 µA for its supply and bias networks. D1 has no forward drop in normal operation. Jumpers are open.

- ESP, card and miscellaneous 3.3 V allocations are 200, 60, 20 mA logging and 500, 200, 25 mA stress. The 500 mA supply allowance and continuously dominant transceivers are artificial simultaneous stress loads. The card burst tests available current only.
- CAN 1 and CAN 3 each use one [MCP251863](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP251863-External-CAN-FD-Controller-with-Integrated-Transceiver-DS20006624.pdf) drawing 20.5 mA logic plus 5 or 70 mA on 5 V.
- CAN 2 uses [NXP TJA1051T/3/1J, Table 7](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=8). Pin 8 is grounded for normal mode even when U10 disables transmission. The recessive and dominant maxima are 0.25 and 0.50 mA on pin 5 (3.3 V VIO), plus 10 and 70 mA on pin 3 (5 V VCC), for the specified 60 Ω load. The stress case holds the dominant current as a budgeting assumption. A stuck-low TXD triggers the device's dominant timeout. A shorted bus is outside this calculation.
- [TLIN1029A-Q1](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf) uses 0.65 or 5 mA on protected input.

## Thermal sensitivity

Peak modeled **top PCB rise above local air** near U3, in °C at 12 V. The two columns per load vary the effective contribution of outer copper. No measured airflow or copper coverage is assumed.

| Cooling per face, W/(m²·K) | Logging, no outer credit | Logging, 25% | Stress, no outer credit | Stress, 25% |
|---:|---:|---:|---:|---:|
| 6 | 29.4 | 26.8 | 85.8 | 79.1 |
| 12 | 18.8 | 16.5 | 53.3 | 47.6 |
| 20 | 14.1 | 12.1 | 39.2 | 34.3 |

The 92 × 64 mm board retains Rev C’s limited heat-spreading area. With 6 W/(m²·K) per face and 25% copper credit, the earlier three-controller layout gave a 27.5 °C logging rise and 80.2 °C stress rise. Rev D lowers both peaks by about 1 °C. Avoid unventilated hot installations until tested. Check sustained writes with Wi-Fi active and simultaneous traffic. Evaluate a heat path to the enclosure or forced airflow if measurements warrant it.

The [solver](../gen/load_screen.py) deposits all input power in approximate top-side component areas. Two finite-volume sheets each include 17.5 µm inner copper and either zero or 25% of 35 µm outer copper for lateral conduction. A 1.6 mm FR-4 layer and U3 pad 41's twelve 0.2 mm barrels couple the sheets. Assumed conductivities are 385 W/(m·K) for copper and 0.30 for FR-4, with 20 µm barrel plating. U3 barrels lower the modeled stress peak by about 1.1–1.3 °C against the same model with those barrels removed. No ground spreading credit is taken for U13's isolated EF_RTN pad. Discrete pour geometry, device junctions, interfaces and enclosure air are unresolved.

Use local air measurements and [Espressif's module limits, p. 3](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf). U3 is rated for 65 °C ambient by default. For the 85 °C option configure octal PSRAM with [CONFIG_SPIRAM_ECC_ENABLE](https://docs.espressif.com/projects/esp-idf/en/v6.0.2/esp32s3/api-reference/kconfig-reference.html#config-spiram-ecc-enable), leaving 7.5 MiB before other reservations. Verify the running build and memory capacity. Firmware is pending. A PCB surface temperature cannot establish module ambient or junction temperature. Check case and air temperatures at U1–U3, F1, U13, card and CAN devices at equilibrium, and scope supply minima during simultaneous writes, radio traffic and bus load.

## Optional perimeter-only soldering

[Espressif p. 41](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=41) permits leaving U3’s exposed pad unsoldered. The alternate model puts the same heat through the 40 perimeter lands, retaining the PCB’s actual via array. With 25% effective outer copper and h = 6, the board peak rises 26.6 °C logging and 79.0 °C stress. The distributed heat source gives similar board temperatures even though module-to-board contact is different. It cannot predict the extra module temperature rise from losing the center bond. Prefer bonding pad 41 when the reflow process can be controlled. Recheck module and board together at equilibrium.

Run `OPENBLAS_NUM_THREADS=1 python3 -B gen/load_screen.py` in `hardware/bus-logger` with Python 3 and NumPy. Check the resulting JSON against Git. The solver checks both sheet equations, power balance and grid convergence. Refining 1 mm cells to 0.5 mm changed the modeled peak by under 0.09 °C for the default case and under 0.16 °C for the perimeter case. This verifies numerical consistency only.
