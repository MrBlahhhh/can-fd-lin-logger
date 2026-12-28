# Rev I USB and microSD impedance screen

Request **JLC04161H-2116**, 1.6 mm overall, with 35 µm outer copper and 116.4 µm between F.Cu and In1.Cu. Ask JLCPCB to confirm the exact stack and finished trace geometry before release. Check availability and cost in the chosen assembly tier. Another four-layer stack can give very different results.

These are modeled cross sections of the routed board. They do not establish radiated or conducted emissions, immunity, USB compliance, signal eye opening or measured impedance.

## Sensitivity to the stack

The comparisons use a 90 Ω differential design target for full-speed USB. USB traces measure 0.20 mm wide. Columns show impedance in Ω, including solder mask.

| JLC04161H suffix | L1 to L2, µm | Dk | Host USB at 0.25 / 0.30 mm gaps | Device USB at 0.45 / 0.472 mm gaps | USB uncoupled limit |
|---|---:|---:|---:|---:|---:|
| 1080 | 76.4 | 3.91 | 72.0 / 72.9 | 74.3 / 74.4 | 75.9 |
| 3313 | 99.4 | 4.10 | 81.7 / 83.1 | 85.3 / 85.5 | 87.9 |
| **2116** | **116.4** | **4.16** | **87.8 / 89.7** | **92.6 / 92.8** | **96.0** |
| 7628 | 210.4 | 4.40 | 107.9 / 111.8 | 119.0 / 119.7 | 129.2 |

**The stack is a preference.** Full-speed USB edges take at least 4 ns and each leg is about 44 mm end to end, so the default 7628 stack works electrically too. Use it if 2116 costs extra or the Economic tier refuses it.

The 2116 result is closest overall. The traces do not have a fixed gap. The far-separated limit is twice the modeled impedance of an isolated 0.20 mm line. It illustrates weaker coupling at the tuning bends. It does not bound the impedance of pads or other discontinuities.

[JLCPCB’s stack table](https://jlcpcb.com/impedance) supplies the copper thickness, dielectric constants and coating values. Its [four-layer comparison](https://jlcpcb.com/blog/pcb-layout-parasitic-capacitance) independently lists the prepreg heights for those suffixes. The current table gives 1.2 mil mask on the laminate and in the gap, 0.6 mil above traces and Dk 3.8. The [older calculator template](https://cart.jlcpcb.com/client/template/placeOrder/impedance.html) instead lists 0.8 and 0.5 mil. This model uses the current values with a rectangular 0.6 mil side coating assumption. Removing mask in the 2116 calculation gives 93.5–98.1 Ω across the selected USB sections. Confirm mask and etch profile with the factory.

## What was checked

The [script](../gen/impedance.py) reads the saved KiCad tracks and filled zones, verifies the USB path lengths and extracts parallel USB segments with at least 0.50 mm overlap and at most 0.80 mm edge gap. It models constant cross sections at those gaps. The host has 1.04 and 1.09 mm overlaps at 0.25 mm. The device has 5.50 and 4.77 mm overlaps at 0.45 and 0.472 mm. All 3,595 USB centerline samples at intervals of at most 25 µm landed over the intended In1.Cu return, USB_GND on the host and GND on the logger. This sampling does not verify the width or inductance of the return path.

The one-bit SDMMC paths use 0.22 mm top copper. The 2116 cross-section estimate is 45.75 Ω single-ended with coating and 48.17 Ω bare. All 1,983 additional card samples hit GND on In1.Cu. Including the 1.650 mm span across R24, the clock path is 16.695 mm. CMD and DAT0 are each 16.698 mm. These pad-center lengths omit package delays, resistor and socket loading and card behavior. Verify the actual clock and data eye with selected cards.

A two-dimensional finite-volume solution of the electrostatic potential uses a grounded reference plane, rectangular conductors and a graded grid. A grounded symmetry boundary represents opposite drive for the pair. A zero-flux symmetry boundary represents half a single line. Charge and field energy independently give capacitance per unit length. The solver repeats each section in vacuum and evaluates `1/(c sqrt(C C_air))`, doubled for differential drive. Reducing the interface mesh from 4 to 2 µm moved results by at most 0.16 Ω. Increasing the air box from 4 to 8 mm moved them by at most 0.08 Ω.

The model omits finite ground shapes, nearby copper, pads, folded stubs, trace taper, roughness, dielectric dispersion, cables, packages and component parasitics. Test both plug orientations and simultaneous bus traffic on hardware. Use a coupon or TDR for actual impedance and separate emissions and immunity tests for EMC.

Run `OPENBLAS_NUM_THREADS=1 python3 -B gen/impedance.py` from the project root with NumPy, SciPy and the KiCad Python wrapper on PATH. Set `KICAD_PYTHON` to a different wrapper if needed. The [saved results](impedance.json) include lengths, overlaps, plane samples and convergence checks.
