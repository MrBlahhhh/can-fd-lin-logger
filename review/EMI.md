# Rev H electromagnetic field screen

**Check the transmit interlock under RF exposure.** Of the traces in this study, TX_HEART has the largest sampled pickup into the reference loads, 176 µV per V/m at 2.6 GHz. USB common-mode drive produces much more field than differential drive in the modeled pair. The numbers depend on the assumed port impedances. They do not establish a false-enable threshold, immunity or emissions compliance.

## Results

Each entry is the largest sample on the finer mesh over both endpoints, direction and frequency, including incident linear polarization for pickup. Radiation is distance times far electric field per volt of source excitation. Pickup is RMS microvolts across a reference load for an incident RMS V/m. All sampled radiation peaks occurred at 2600 MHz.

| Selected path | Peak pickup µV/(V/m) | Pickup frequency MHz | Peak rE µV/V |
|---|---:|---:|---:|
| TX_HEART, U3 to U18 | 176.12 | 2600 | 5756 |
| VEH_OK, U16 to U18 | 80.22 | 1900 | 2319 |
| WD_RC1, U18 to R39 | 45.80 | 2600 | 1497 |
| WD_RC2, U18 to R42 | 43.76 | 2600 | 1430 |
| OSC1_IN, U9 to Y1 | 57.94 | 2600 | 1893 |
| OSC3_IN, U11 to Y3 | 57.95 | 2600 | 1893 |
| CAN 1 silent control | 51.54 | 2600 | 1684 |
| CAN 2 silent control | 51.41 | 2600 | 1680 |
| CAN 3 silent control | 51.41 | 2600 | 1680 |
| USB device differential | 9.22 | 2600 | 156 |
| USB device common mode | 87.85 | 2600 | 5741 |

[All 676 port and mode rows](field-screen.csv) cover 80, 120, 240, 480, 700, 900, 1200, 1600, 1900, 2100, 2400, 2450 and 2600 MHz. Comparing 0.45 mm and 0.30 mm mesh settings against the finer result, the largest change in the sampled USB differential responses is 2.46% or less. All other changes are below 0.42%. Sparse sampling can miss resonances and the upper end of the sweep need not be the true peak.

## Method and limits

Run `python3 -B gen/field_screen.py` with NumPy and kicad2ems 0.4.0.dev0 including its compiled mom25d core. The [driver](../gen/field_screen.py) reads [the routed board](../bus-logger.kicad_pcb), SHA-256 `271c6d017ec360bb92434104fdc53ceb9593c71c720604630a26ae93daf22887`, and inserts a [study stack](../gen/study_stack.py) in a temporary copy. Five separate simulations cover top-side copper for the two crystal inputs, heartbeat and supervisor output, both timing nodes, the three CAN silent inputs and the device-side USB traces between U3 and the series resistors. Each simulation includes only its own group of selected nets. Both SPI clocks and TX_PERMIT change layers and lie outside this top-layer study.

The method of moments calculation uses a uniform ideal conductor at In1, 116.4 µm upper dielectric, relative permittivity 4.16, assumed loss tangent 0.018 and a nominal 10° angular grid in the upper hemisphere. The solver applies a 1 V Thevenin source with 50 Ω ports at each end and derives receive voltage by reciprocity. USB differential drive uses ±0.5 V and pickup is the difference. Common drive uses 1 V on each line and pickup is the average.

Actual crystal, timer and GPIO impedances can differ greatly from 50 Ω. The model retains branch pads and omits component loads, including the timing capacitors. It excludes operating spectra, converters and conducted noise, plane apertures, cables, host-side USB, LIN and CAN wiring, radio, antenna and enclosure. See also the [stack and impedance study](IMPEDANCE.md).

On an isolated bench network, compare idle, live traffic and simultaneous radio activity in both USB orientations. Compare J1 power to USB-only operation with the radio off. Probe TX_HEART and VEH_OK at U18, both one-shot outputs, actual gate states, switcher rails and cable returns. Watch for spurious edges, unintended dominant states, resets, bus errors and dropped frames during controlled RF exposure with representative cables and enclosure. Use a qualified lab for conducted and radiated measurements before claiming compliance.
