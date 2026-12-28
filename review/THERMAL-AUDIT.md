# Rev I routed-board thermal and DC cross-check

**Sustained stress needs a temperature test in the intended enclosure.** With 25 °C ambient and the assumed cooling, the routed model gives 43.7–46.9 °C during live capture, 45.8–49.5 °C during logging, 71.2–78.6 °C under continuous stress without a card and 77.7–87.3 °C under stress with the card. USB-only live operation reaches 56.4–57.8 °C near U15. These estimates describe board surfaces. Measure component temperatures and local air before deciding an operating limit.

## Geometry and method

[KiPI 9cf1fcc](https://github.com/drewsum/KiPI/tree/9cf1fcc) read filled zones, traces, pads, holes and vias from [the routed board](../bus-logger.kicad_pcb), SHA-256 `b66c6be4fe8f04a21dfa8e8d1994c8692e4d5638d986b5735f2c7a5199ad37e6`. The current file (`972ff67e775d…`) differs from it only in the value and part-number text of U16, U20, U21 and R45. Copper is identical. The [driver](../gen/copper_heat.py) inserts the [study stack](../gen/study_stack.py) into a temporary copy. The assumed [JLC04161H-2116 stack](https://jlcpcb.com/impedance) has 35 µm external and 15.2 µm internal copper, 116.4 µm prepreg on each side, and a 1.265 mm core dielectric. Confirm these values with the fabricator.

Put KiPI and its dependencies on the Python path and run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B gen/copper_heat.py` from the repository root. The [results](copper-heat.json) include the input board digest, modeled drops and peak via current for each DC case, and peak board temperatures and locations by thermal grid. All five DC solves completed without KiPI warnings. Use `--jobs 4` to process independent cases and grids in parallel.

## Steady board-temperature comparison

The routed solver shares the [load and package assumptions](THERMAL.md) with the two-sheet model. It independently solves heat spreading on real copper at 25 °C ambient and 10 W/(m²·K) effective heat transfer on each face with no fixed-temperature edges or heatsink. The board receives the distributed [package powers](../gen/load_screen.py), including the host side of U14. Vehicle cases use J1 at 12 V with JP5 open. The USB case uses JP5 closed and J1 absent.

Each pair of columns shows peak board temperature in °C. Area spreads U3 power over the module and edge sends the same heat through its perimeter castellations. Power includes the USB host contribution.

| Case | W | 1 mm area | 1 mm edge | 0.65 mm area | 0.65 mm edge | 0.5 mm area | 0.5 mm edge |
|---|---:|---:|---:|---:|---:|---:|---:|
| Live, no card | 1.613 | 43.8 | 46.1 | 43.7 | 46.9 | 43.8 | 46.5 |
| Logging | 1.866 | 45.9 | 48.8 | 45.8 | 49.5 | 45.9 | 49.2 |
| Stress, no card | 4.104 | 71.3 | 76.7 | 71.2 | 78.6 | 71.4 | 77.8 |
| Stress with SD | 4.956 | 77.9 | 85.6 | 77.7 | 87.3 | 77.9 | 86.2 |
| USB, no card | 1.783 | 57.6 | 57.1 | 56.8 | 56.4 | 57.8 | 57.3 |

The J1 cases peak around U3. The USB case deposits all U15 heat at its two pairs of pins. Loading the SD card deposits 3.3 V times the assigned current across J7. Local contact heating, power dissipated in bus loads off-board, package surfaces, airflow and cable heat paths can shift the peaks. Continuous stress assumes three dominant CAN loads and 500 mA at U3. The RF and write bursts below are instantaneous electrical sensitivities.

## DC voltage loss including local ground

The electrical solve uses two electrothermal iterations with a 0.75 mm maximum electrical mesh edge and a 0.65 mm thermal grid. It applies 12 V at J1.1/4, 32.5 mΩ at F1 and 150 mΩ at U13, plus 0.55 mA for input bias. D12 uses the assumed 0.8 V drop divided by the expected load current for each case. This equivalent resistance approximates a single operating point. See [input protection](INPUT.md) for dynamic and reverse behavior.

Each regulator drives its nominal voltage relative to its own ground. U3 groups its three ground connections. J7 draws from pin 4 and returns exclusively through pin 6. The detect switch and shell are excluded as load returns. Each clock draws 10 mA from pin 4 to pin 2. Drops are at package pads, excluding connector resistance, ripple and regulation error. The oscillator and CAN columns show the largest drops in their groups. Peak via currents use absolute magnitude.

| Case | U1 input V | U2 input V | U3 mV | J7 mV | XO mV | CAN 5 V mV | Peak via mA | Copper + vias mW |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Live, no card | 11.172 | 11.171 | 1.52 | — | 0.63 | 1.97 | 123 | 1.04 |
| Logging | 11.167 | 11.166 | 1.60 | 0.73 | 0.71 | 1.99 | 123 | 1.34 |
| Stress, no card | 11.126 | 11.124 | 3.74 | — | 1.37 | 14.20 | 292 | 8.81 |
| Stress with SD | 11.110 | 11.107 | 4.11 | 2.18 | 1.67 | 14.54 | 292 | 11.77 |
| 9 V cold probe | 7.393 | 7.386 | 6.15 | 4.45 | 2.46 | 15.50 | 450 | 41.10 |

The electrical solve concentrates heat at terminals for resistance feedback. The temperature comparison uses distributed sources. Compare J7's routed drop with the [contact-pair estimate](THERMAL.md#dc-demand) and measure across the actual card.

## Low-input sensitivity

The [9 V cold probe](THERMAL.md#regulator-and-diode-margins) combines 700 mA ESP and 450 mA SD with 65 mΩ F1, 250 mΩ U13 and 1.30 V divided by expected D12 current. KiPI gives **0.593 V of input margin at U1 and 1.386 V at U2**. This checks one high-loss assumption. Dynamic response, harness drop, barrel plating variation and cold-start behavior still need verification.

Before vehicle use, measure load-end rails and converter inputs simultaneously during capture, SD writes, source changes, RF calibration and hot restart. Record local air, U1–U3, U5–U8, U13–U15, D12, F1, J7 and both oscillator temperatures in the intended enclosure. Compare against individual derating curves.
