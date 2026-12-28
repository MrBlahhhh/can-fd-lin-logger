# Rev H routed-board thermal and DC cross-check

**Sustained activity is a heat concern.** At 25 °C ambient the routed-board model gives a peak board temperature of 45.5–49.5 °C during live capture and 78.8–87.3 °C during sustained stress. USB-only live capture reaches 56.7–58.0 °C near U15. These values describe the board under assumed cooling. Junction temperatures, safe cabin temperature and enclosure performance require measurement.

## Geometry and method

[KiPI 9cf1fcc](https://github.com/drewsum/KiPI/tree/9cf1fcc) read filled zones, traces, pads, holes and vias from [the routed board](../bus-logger.kicad_pcb), SHA-256 `271c6d017ec360bb92434104fdc53ceb9593c71c720604630a26ae93daf22887`. The [driver](../gen/copper_heat.py) inserts the [study stack](../gen/study_stack.py) into a temporary copy. The assumed [JLC04161H-2116 stack](https://jlcpcb.com/impedance) has 35 µm external and 15.2 µm internal copper, 116.4 µm prepreg on each side, and a 1.265 mm core dielectric. Confirm these values with the fabricator.

Put KiPI and its dependencies on the Python path and run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B gen/copper_heat.py` from the repository root. The [results](copper-heat.json) include the input board digest, modeled drops and peak via current for each DC case, and peak board temperatures and locations by thermal grid. All three DC solves completed without KiPI warnings.

## Steady board-temperature comparison

The routed solver shares the [load and package assumptions](THERMAL.md) with the two-sheet model. It independently solves heat spreading on real copper. It uses 25 °C ambient, 10 W/(m²·K) effective heat transfer on each face, no fixed-temperature edges and no heatsink. The top sheet receives distributed package heat from [load_screen.py](../gen/load_screen.py), including host-side dissipation. J1 at 12 V with JP5 open gives 1.528 W live and 4.019 W stressed on the board. USB-only live with JP5 closed gives 1.685 W. These are separate supply cases.

| Grid | Live, area | Live, U3 perimeter | Stress, area | Stress, U3 perimeter | USB live, area | USB live, U3 perimeter |
|---|---:|---:|---:|---:|---:|---:|
| 1.00 mm | 45.5 °C | 47.9 °C | 78.8 °C | 85.0 °C | 57.8 °C | 57.5 °C |
| 0.65 mm | 45.7 °C | 49.5 °C | 79.5 °C | 87.3 °C | 57.1 °C | 56.7 °C |
| 0.50 mm | 45.8 °C | 48.8 °C | 79.6 °C | 86.6 °C | 58.0 °C | 57.5 °C |

The 12 V cases peak at U3. Depositing ESP power entirely through its castellations moves the peak to the module edge. At the 0.65 mm grid that changes the stress peak by 7.8 °C. USB-only operation deposits the full U15 loss at its two pairs of pins. Actual lead and pad contact, power dissipated off-board into the buses, component surfaces, air flow and the harness all affect these temperatures. The continuous stress model holds three CAN loads dominant and allocates 500 mA to U3. The higher RF allocation below is a DC sensitivity only.

## DC voltage loss including local ground

The electrical solve uses two electrothermal iterations with a 0.75 mm maximum electrical mesh edge and a 0.65 mm thermal grid. It applies 12 V at J1.1/4, 32.5 mΩ at F1 and 150 mΩ at U13, plus 0.55 mA for input bias. D12 uses the assumed 0.8 V drop divided by the expected load current for each case. This equivalent resistance approximates a single operating point. See [input protection](INPUT.md) for dynamic and reverse behavior.

U1 and U2 deliver 5 V and 3.3 V at modeled efficiencies of 85% and 84%, plus 1.5 mA and 1 mA bias. Auxiliary current and the LIN enable pull are grouped at U3, the gate pulls at U17. Silent pull-ups and both vehicle resistor chains use their own terminals. Drops include local ground return. The host load is isolated and excluded from this DC solve.

| Load | Live current | Stress current | Live drop | Stress drop |
|---|---:|---:|---:|---:|
| U3 and grouped auxiliaries | 220.65 mA | 525.65 mA | 1.59 mV | 4.04 mV |
| U14 device side | 8 mA | 8 mA | 0.52 mV | 1.21 mV |
| U17 and gate pulls | 3.86 mA | 3.86 mA | 0.41 mV | 0.95 mV |
| U5 5 V | 10 mA | 70 mA | 1.00 mV | 7.26 mV |
| U6 5 V | 10 mA | 70 mA | 1.41 mV | 10.13 mV |
| U7 5 V | 10 mA | 70 mA | 1.68 mV | 12.07 mV |
| U8 including F1 and U13 | 0.65 mA | 5 mA | 25.12 mV | 68.29 mV |

The regulator inputs are 11.174 V at U1 and U2 live, and 11.131 V and 11.129 V under stress. Copper and via losses total 0.85 and 7.36 mW. The highest modeled via current flows at X 63.9, Y 15.25 mm, reaching 123 mA live and 292 mA stressed. The electrical solve concentrates heat at terminals for resistance feedback. The temperature comparison above uses distributed sources instead.

## Low-input sensitivity

At 9 V on J1, the [high-loss RF case](THERMAL.md#regulator-and-diode-margins) combines a 700 mA ESP allowance with 65 mΩ F1, 250 mΩ U13 and 1.30 V divided by expected D12 current. KiPI gives **7.495 V at U1 and 7.491 V at U2**, margins of 0.695 V and 1.491 V over their respective minimum inputs. The predicted U3 supply drop is 5.70 mV, U7's 5 V drop is 12.60 mV and peak via current reaches 403 mA. This checks a single high-loss assumption. It excludes dynamic response, harness drop, cold-start guarantees, barrel plating variation and component tolerances beyond those specified in the model.

Before vehicle use, measure regulator and load-end rails simultaneously during real capture, source changes, radio calibration and hot restart. Record local air, U1–U3, U5–U8, U13–U15, D12 and F1 temperatures during sustained simultaneous activity in the intended enclosure. Compare against the individual derating curves.
