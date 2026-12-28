# Rev I electromagnetic field screen

**Check transmit inhibition and card reliability during RF exposure.** Among the selected traces, CS1_N has the largest sampled pickup into the reference loads at 96.2 µV per V/m at 2600 MHz. USB common-mode drive produces much more field than differential drive in the modeled pair. The results depend on the assumed port impedances. They do not establish a false-enable threshold, immunity or emissions compliance.

## Results

Each entry is the largest sample on the finer mesh over both endpoints, direction and frequency, including incident linear polarization for pickup. Radiation is distance times far electric field per volt of source excitation. Pickup is RMS microvolts across a reference load for an incident RMS V/m.

| Selected path | Pickup µV/(V/m) | MHz | Peak rE µV/V | MHz |
|---|---:|---:|---:|---:|
| CS1_N, U19 to U9 | 96.21 | 2600 | 3144 | 2600 |
| SD_CMD, U3 to J7 | 94.74 | 2600 | 3096 | 2600 |
| A_SCK, U3 to U9 | 94.34 | 2600 | 3082 | 2600 |
| USB device common mode | 87.85 | 2600 | 5741 | 2600 |
| LIN_EN, U20 to U8 | 85.90 | 1600 | 2915 | 2600 |
| LIN_TXD, R404 to U8 | 80.23 | 2600 | 2621 | 2600 |
| SD_D0, U3 to J7 | 78.09 | 2600 | 2552 | 2600 |
| SD_CLK, R24 to J7 | 67.03 | 2600 | 2190 | 2600 |
| VEH_MON, R43 to U3 | 57.10 | 2600 | 1866 | 2600 |
| CAN 1 silent control | 51.41 | 2600 | 1680 | 2600 |
| CAN 2 silent control | 51.41 | 2600 | 1680 | 2600 |
| CAN 3 silent control | 51.06 | 2600 | 1668 | 2600 |
| WD_RC1, U18 to R39 | 45.80 | 2600 | 1497 | 2600 |
| WD_ARM, U18.13 to U18.10 | 43.63 | 2600 | 1426 | 2600 |
| WD_RC2, U18 to R42 | 43.22 | 2600 | 1412 | 2600 |
| OSC1_IN, R105 to U9 | 39.87 | 2600 | 1303 | 2600 |
| OSC3_IN, R305 to U11 | 39.87 | 2600 | 1303 | 2600 |
| USB device differential | 9.22 | 2600 | 156 | 2600 |

[All 1,040 port and mode rows](field-screen.csv) cover 80, 120, 240, 480, 700, 900, 1200, 1600, 1900, 2100, 2400, 2450 and 2600 MHz. Comparing 0.45 mm and 0.30 mm settings against matching fine samples, the largest changes are at most 2.46% for USB differential and 0.32% elsewhere. Sparse sampling can miss resonances and the upper end of the sweep need not be the true peak.

## Method and limits

Run `python3 -B gen/field_screen.py` with NumPy and kicad2ems 0.4.0.dev0 including its compiled mom25d core. The [driver](../gen/field_screen.py) reads [the routed board](../bus-logger.kicad_pcb), SHA-256 `b66c6be4fe8f04a21dfa8e8d1994c8692e4d5638d986b5735f2c7a5199ad37e6`, and inserts a [study stack](../gen/study_stack.py) in a temporary copy. Eight groups cover the two clock inputs downstream of R105/R305, SD data/command/clock, watchdog arm and monitor, SPI A clock and select, LIN enable and TXD, timer nodes, CAN silent controls and the device-side USB pair. Each calculation includes only its own selected nets.

The driver checks endpoint labels and rejects any selected route that leaves F.Cu. TX_HEART, TX_PERMIT, VEH_OK and B_SCK all change layers on this layout and remain outside the model. VEH_MON samples the GPIO side of R43. Its result cannot establish pickup on the shared U16/U21 reset line.

The method of moments calculation uses a uniform ideal conductor at In1, 116.4 µm upper dielectric, relative permittivity 4.16, assumed loss tangent 0.018 and a nominal 10° angular grid in the upper hemisphere. The solver applies a 1 V Thevenin source with 50 Ω ports at each end and derives receive voltage by reciprocity. USB differential drive uses ±0.5 V and pickup is the difference. Common drive uses 1 V on each line and pickup is the average.

Actual oscillator, card, timer and GPIO impedances can differ greatly from 50 Ω. The model retains branch pads and omits component loads, including the timing capacitors. It excludes operating spectra, converters and conducted noise, plane apertures, cables, host-side USB, LIN and CAN wiring, radio, antenna and enclosure. See also the [stack and impedance study](IMPEDANCE.md).

On an isolated bench network, compare idle, live traffic and simultaneous radio activity in both USB orientations. Compare J1 power to USB-only operation with the radio off. Probe TX_HEART and VEH_OK at U18, WD_ARM, TX_PERMIT, VEH_MON, LIN_EN, TXD, actual gate states, switcher rails and cable returns. Include SD writes and simultaneous CAN FD traffic in the powered tests. Watch for spurious edges, unintended dominant states, resets, bus errors and dropped frames during controlled RF exposure with representative cables and enclosure. Use a qualified lab for conducted and radiated measurements before claiming compliance.
