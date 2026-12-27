# Rev G routed-board thermal and DC cross-check

**Sustained stress is a heat concern even at 25 °C ambient.** Using the actual saved copper and distributed component power, the model places peak board temperature around 83–91 °C during simultaneous sustained stress. Logging is around 47–50 °C under the same cooling assumptions. These results do not establish safe operating temperature, junction temperature or enclosure performance.

## Layout and assumptions

The board read by [KiPI 9cf1fcc](https://github.com/drewsum/KiPI/tree/9cf1fcc) had SHA-256 `645ebc9941f9c1e535205d7c6f031a5f5d49d1409d6b2b9f65584405f9d29cc4`. The reader used actual filled zones, traces, pads, holes and vias. The [solver driver](../gen/copper_heat.py) inserts a [study stack](../gen/study_stack.py) into a temporary copy. [JLC04161H-2116](https://jlcpcb.com/impedance) specifies 35 µm external and 15.2 µm internal copper with 116.4 µm prepreg on each side and 1.265 mm core dielectric. The stack has a nominal 1.6 mm thickness. The actual fabricated stack still needs confirmation.

On Rev F an initial generic 17.5 µm inner foil and equal 0.498 mm gaps yielded 47–53 °C logging and 91–99 °C stress. The results below replace those estimates. Two things change in the new stack. The inner foils are thinner but much closer to the surface heat sources. The [simpler model](THERMAL.md) changes only foil thickness and sweeps airflow assumptions. These figures should not be combined into a single temperature rating.

To repeat, put KiPI 9cf1fcc on PYTHONPATH with its Python dependencies installed and run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B gen/copper_heat.py` in the repository root. The [result file](copper-heat.json) records voltage drops, via limits of the simulated loads, and surface peaks by grid size. KiPI returned no solver warnings in these cases.

The separate [kicad-happy 6b9767e](https://github.com/aklofas/kicad-happy/tree/6b9767e) schematic and board analyzers ran. Their thermal estimator returned **SKIPPED** with no dissipation estimates for U1 and U2 and no output-voltage estimate for U13. Its zero findings give no thermal clearance.

## Steady board-temperature comparison

Use KiPI's file reader and `BoardThermalModel` with 25 °C ambient, 10 W/(m²·K) effective heat transfer on each face, no fixed-temperature edges and no heatsink. For each grid below, feed the top sheet with `sources(heat, x, y, step, perimeter)` from [load_screen.py](../gen/load_screen.py), using the KiPI grid centres and `heat` from `loads(case, 12)`. Leave other source sheets zero and solve for peak temperature across all layers. The independent part of this check is the heat-spreading solver and geometry. It shares the [original power assumptions](THERMAL.md), including USB host heating. Total deposited power is 1.581 W logging and 4.464 W stress.

| Grid | Logging, case areas | Logging, U3 perimeter | Stress, case areas | Stress, U3 perimeter |
| --- | ---: | ---: | ---: | ---: |
| 1.00 mm | 46.5 °C | 49.0 °C | 83.1 °C | 89.0 °C |
| 0.65 mm | 46.6 °C | 49.7 °C | 83.5 °C | 90.9 °C |
| 0.50 mm | 46.4 °C | 49.4 °C | 83.1 °C | 89.5 °C |

Feeding the same model with the [USB-only logging heat](THERMAL.md), 2.13 W in all, puts the peak at U15's host-side pins at 65 °C on all three grids. That places all of U15's loss in its pins, so expect less on hardware.

Both distributed cases peak near U3. Routing all U3 power through its castellations moves the stress peak to the module edge. These are sensitivity cases. Actual module construction, pad contact, heat leaving through component surfaces and harnesses, enclosure airflow and remote bus dissipation require measurements. The roughly 6 °C stress spread across grids limits numerical precision.

## DC voltage loss including local ground

KiPI's two-iteration electrothermal solve used a 0.75 mm maximum electrical mesh edge and 0.65 mm thermal grid. Model J1.1/4 as a 12 V source, F1 as 32.5 mΩ, U13 as 150 mΩ plus 0.55 mA fused-side load, U1/U2 as 5/3.3 V switchers at 85/84% efficiency plus 1.5/1 mA. Use the [logging and stress budgets](THERMAL.md) with auxiliary and control currents grouped at U3. Ground returns are on each device's ground pins, with J7.6/10 used for the card. USB host-side demand is excluded from this electrical solve.

| Load | Logging current | Stress current | Logging drop | Stress drop |
| --- | ---: | ---: | ---: | ---: |
| U3 and grouped auxiliaries | 225.23 mA | 530.23 mA | 1.57 mV | 4.10 mV |
| J7 card | 60 mA | 200 mA | 0.63 mV | 1.90 mV |
| U14 device side | 8 mA | 8 mA | 0.53 mV | 1.35 mV |
| U5 5 V | 10 mA | 70 mA | 0.93 mV | 6.90 mV |
| U6 5 V | 10 mA | 70 mA | 1.66 mV | 12.25 mV |
| U7 5 V | 10 mA | 70 mA | 1.86 mV | 13.69 mV |
| U8 protected input, including fuse and switch | 0.65 mA | 5 mA | 25.60 mV | 74.65 mV |

Copper and barrel losses total 0.91 mW logging and 8.58 mW stress. The highest modeled via current was on V3V3 at X 63.9, Y 15.25 mm, 0.30 mm drill, with 126 mA logging and 296 mA stress. No production plating measurement or fault-current rating is implied.

The electrical solver's default load heat uses individual terminal locations. In the original equal-gap sensitivity run on Rev F, its stress hot spot near U7 changed from 197 °C to 161 °C when refining the 1.2/1.0 mm electrical/thermal grids to 0.75/0.65 mm. That local peak is highly sensitive to point placement and omits package spreading. Use the area comparison above for board screening. U7 stress drop changed by less than 0.03 mV across these two settings. Converter accuracy, rail sequencing, card surges and RF bursts can dominate these DC drops.

Before vehicle use, instrument U3, U6/U7, U1/U2, U13, F1 and local air in the intended housing. Measure regulator and load-end rails simultaneously during real logging, storage and radio peaks, then test sustained simultaneous activity and hot restart. Compare against the individual device and converter derating limits before choosing an ambient rating.
