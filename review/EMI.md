# Rev G electromagnetic field screen

**This is a normalized trace study.** It tests coupling to and from selected copper under defined loads. It cannot say whether a running logger passes automotive immunity or emissions limits. No prototype, harness or chamber measurements exist.

The largest sampled pickup in these reference loads was on SD command at 2.6 GHz. USB common-mode excitation produced a much larger field than differential excitation. Pay particular attention to SD traffic and USB cable common mode during bench scans. The silent-input results do not establish a false-enable threshold.

## Results

The table uses the finer mesh. Each entry is the largest sample over both endpoints, direction, frequency and, for pickup, incident linear polarization. The radiation column is distance times the magnitude of the far electric field per volt of source excitation. Pickup is RMS microvolts across a reference load per RMS V/m of incident field.

| Selected traces | Peak pickup µV/(V/m) | Pickup frequency MHz | Peak rE µV/V |
|---|---:|---:|---:|
| SPI B clock | 93.06 | 1900 | 2712 |
| SD clock after R24, with CMD and DAT0 | 67.03 | 2600 | 2190 |
| SD CMD | 94.74 | 2600 | 3096 |
| SD DAT0 | 78.09 | 2600 | 2552 |
| CAN 1 silent control | 51.54 | 2600 | 1684 |
| CAN 2 silent control | 51.41 | 2600 | 1680 |
| CAN 3 silent control | 51.41 | 2600 | 1680 |
| USB device differential | 9.22 | 2600 | 156 |
| USB device common mode | 87.85 | 2600 | 5741 |

[All 624 port and mode rows](field-screen.csv) cover 80, 120, 240, 480, 700, 900, 1200, 1600, 1900, 2100, 2400, 2450 and 2600 MHz. The 0.45 and 0.30 mm mesh settings disagree by up to 2.45% on sampled USB differential pickup and under 0.3% on the other sampled responses. This checks mesh sensitivity within the model. Sparse frequencies can miss resonances. Several maxima occur at the upper end of the sweep.

## Method and limits

Run `python3 -B gen/field_screen.py` with NumPy and kicad2ems 0.4.0.dev0 including its compiled mom25d core. The [driver](../gen/field_screen.py) reads the [verified PCB](VALIDATION.md), inserts a [study stack](../gen/study_stack.py) in a temporary copy and extracts four groups of top-layer nets. The groups are the two clocks, the three CAN silent inputs, the three one-bit card paths after R24, and the device side between U3 and the USB resistors. The two clock scenarios use different neighboring conductors. The solver includes only the selected copper within each group.

The method of moments calculation uses a uniform ideal conductor at In1, a 116.4 µm upper dielectric, relative permittivity 4.16, assumed loss tangent 0.018 and a nominal 10° angular grid in the upper hemisphere. It uses 50 Ω ports at each end. The solver applies a 1 V Thevenin source at each port and derives receive voltage by reciprocity. USB differential drive is ±0.5 V and pickup is the difference. Common drive is 1 V on each line and pickup is the average.

The reference loads differ from real GPIOs, including high-impedance silent controls. There is no operating spectrum, IC package, component or cable model. The study excludes other copper, the real plane apertures, power converters, including U15 and its roughly 250 kHz switching noise on the USB cable, LIN, CAN wiring, host-side USB, radio, antenna, case and conducted interference. It does not qualify the board's own radio immunity. See also the [stack and impedance study](IMPEDANCE.md).

On hardware, compare idle, continuous traffic, SD writes, simultaneous Wi-Fi transmission and both USB orientations. Compare J1 power with USB-only power. Probe the switcher inputs and outputs, cards, oscillators and cable returns. Record field strength, supply noise, error counters, unintended dominant states, resets and dropped frames with a representative enclosure and cable set. Run conducted and radiated measurements and controlled immunity tests at an equipped lab before claiming compliance.
