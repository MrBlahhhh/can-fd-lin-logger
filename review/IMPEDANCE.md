# Rev G USB and microSD impedance screen

Request **JLC04161H-2116**, 1.6 mm overall, with 35 µm outer copper and 116.4 µm between F.Cu and In1.Cu. Ask JLCPCB to confirm the exact stack and finished trace geometry before release. Check availability and cost in the chosen assembly tier. Another four-layer stack can give very different results.

These are modeled cross sections of the routed board. They do not establish radiated or conducted emissions, immunity, USB compliance, signal eye opening or measured impedance.

## Sensitivity to the stack

The comparisons use a 90 Ω differential design target for full-speed USB and 50 Ω single-ended as an SD routing reference. USB traces measure 0.20 mm wide and the active SD lines measure 0.22 mm. Columns show impedance in Ω, including solder mask.

| JLC04161H suffix | L1 to L2, µm | Dk | Host USB at 0.25 / 0.30 mm gaps | Device USB at 0.45 / 0.472 mm gaps | USB uncoupled limit | SD |
|---|---:|---:|---:|---:|---:|---:|
| 1080 | 76.4 | 3.91 | 72.0 / 72.9 | 74.3 / 74.4 | 75.9 | 35.9 |
| 3313 | 99.4 | 4.10 | 81.7 / 83.1 | 85.3 / 85.5 | 87.9 | 41.8 |
| **2116** | **116.4** | **4.16** | **87.8 / 89.7** | **92.6 / 92.8** | **96.0** | **45.7** |
| 7628 | 210.4 | 4.40 | 107.9 / 111.8 | 119.0 / 119.7 | 129.2 | 62.1 |

The 2116 result is closest overall. The SD line is about 8.5% below 50 Ω. Confirm with the fabricator before deciding whether to narrow it. The traces do not have a fixed gap. The far-separated limit is twice the modeled impedance of an isolated 0.20 mm line. It illustrates weaker coupling at the tuning bends. It does not bound the impedance of pads or other discontinuities.

[JLCPCB’s stack table](https://jlcpcb.com/impedance) supplies the copper thickness, dielectric constants and coating values. Its [four-layer comparison](https://jlcpcb.com/blog/pcb-layout-parasitic-capacitance) independently lists the prepreg heights for those suffixes. The current table gives 1.2 mil mask on the laminate and in the gap, 0.6 mil above traces and Dk 3.8. The [older calculator template](https://cart.jlcpcb.com/client/template/placeOrder/impedance.html) instead lists 0.8 and 0.5 mil. This model uses the current values with a rectangular 0.6 mil side coating assumption. Removing mask in the 2116 calculation gives 93.5–98.1 Ω across the selected USB sections and 48.2 Ω for SD. Confirm mask and etch profile with the factory.

## What was checked

The [script](../gen/impedance.py) reads the saved KiCad tracks and filled zones, verifies the USB and SD path lengths and extracts parallel USB segments with at least 0.50 mm overlap and at most 0.80 mm edge gap. It models constant cross sections at those gaps. The host has 1.04 and 1.09 mm overlaps at 0.25 mm. The device has 5.50 and 4.77 mm overlaps at 0.45 and 0.472 mm. All 5,578 centerline samples at intervals of at most 25 µm landed over the intended In1.Cu return, USB_GND on the host and GND on the logger. This sampling does not verify the width or inductance of the return path.

A two-dimensional finite-volume solution of the electrostatic potential uses a grounded reference plane, rectangular conductors and a graded grid. A grounded symmetry boundary represents opposite drive for the pair. A zero-flux symmetry boundary represents half a single line. Charge and field energy independently give capacitance per unit length. The solver repeats each section in vacuum and evaluates `1/(c sqrt(C C_air))`, doubled for differential drive. Reducing the interface mesh from 4 to 2 µm moved results by at most 0.16 Ω. Increasing the air box from 4 to 8 mm moved them by at most 0.08 Ω.

The model omits finite ground shapes, nearby copper, pads, folded stubs, trace taper, roughness, dielectric dispersion, cables, packages and component parasitics. Test both plug orientations, SD writes and simultaneous bus traffic on hardware. Use a coupon or TDR for actual impedance and separate emissions and immunity tests for EMC.

Run `OPENBLAS_NUM_THREADS=1 python3 -B gen/impedance.py` from the project root with NumPy, SciPy and the KiCad Python wrapper on PATH. Set `KICAD_PYTHON` to a different wrapper if needed. The [saved results](impedance.json) include lengths, overlaps, plane samples and convergence checks.
