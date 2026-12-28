# Rev H assembly estimate · 27 December 2026

**Full assembly with detachable spring plugs for three costs an estimated $210.77 ($70.26 each) on Economic, subject to thermal approval.** This includes $201.33 at JLCPCB and $9.43 for the loose cable plugs. Full Standard with the same plugs is **$244.33 ($81.44 each)** before any required tooling edges. Request a process review and favor the cheaper tier only if it satisfies the following limits. None of these figures is a binding quote. Nothing has been ordered.

- [JLCPCB](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) lists 255 ± 5 °C fixed for Economic and 240 ± 5 °C for Standard. Check the temperature **at the components**, solder time, paste, voiding, via treatment and any second heat exposure. The oven setting alone cannot qualify the board.
- [DOIT U3, section 8](https://datasheet.lcsc.com/datasheet/pdf/91526386e499bed82a740e5aa2bd91c0.pdf?productCode=C49164661#page=13) recommends a 240–250 °C peak and a maximum of two reflows. [Panasonic C15, FK table](https://industrial.panasonic.com/cdbs/www-data/pdf/RDE0000/ABA0000C1181.pdf#page=4) specifies [profile 1](https://industrial.panasonic.com/cdbs/www-data/pdf/RDE0000/DME0000COL48.pdf) with a case-top peak of 250 °C, 5 s at peak, 60 s at or above 200 °C and one cycle. J7 and the entire SD circuit have been removed.
- Standard is the better starting profile for a full factory build. Verify that U3 reaches the specified range and C15 stays within its limits. A 92 × 64 mm board falls below Standard’s 70 × 70 mm single-board minimum. Confirm added rails or panel processing and reprice. No tier has been cleared for manufacture.
- If full Economic fails the thermal review, fitting **both U3 and C15** at home brings the same three builds to **$204.58**, saving about **$39.76 per batch or $13.25 each** versus Standard. Standard remains preferable for a full factory build if process and tooling are approved. Hand-fitting saves only $6.19 per batch against full Economic if that option is approved.

## Factory assembly

All prices are USD before shipping, duties, tax and temporary promotions. Bare boards, fabricated parts, soldering, setup and tooling allowances are included in each JLC subtotal. Add one loose plug set column. The spring version preserves tool-free wire insertion. The screw version has a different housing and requires a fit check with the keying guide.

| Assembled | Bare | Economic JLC | Standard JLC | Loose spring | Loose screw |
|---:|---:|---:|---:|---:|---:|
| 2 | 5 | 173.15 | 206.71 | 6.29 | 5.14 |
| 3 | 5 | 201.33 | 234.90 | 9.43 | 5.56 |
| 5 | 5 | 255.09 | 288.66 | 13.87 | 7.97 |
| 10 | 10 | 380.06 | 413.64 | 23.23 | 15.11 |

| Assembled | Economic + spring, batch / each | Economic + screw | Standard + spring | Standard + screw |
|---:|---:|---:|---:|---:|
| 2 | 179.44 / 89.72 | 178.29 / 89.15 | 213.00 / 106.50 | 211.85 / 105.93 |
| 3 | 210.77 / 70.26 | 206.89 / 68.96 | 244.33 / 81.44 | 240.46 / 80.15 |
| 5 | 268.97 / 53.79 | 263.07 / 52.61 | 302.53 / 60.51 | 296.63 / 59.33 |
| 10 | 403.29 / 40.33 | 395.17 / 39.52 | 436.86 / 43.69 | 428.74 / 42.87 |

The [four-way spring plug](https://www.lcsc.com/product-detail/C441073.html) has just 10 pieces available. There is no allowance for spares at ten builds. If that supply runs short, price the [four-way screw version](https://www.lcsc.com/product-detail/C440849.html) or wait for stock. The other four plugs can remain spring types. Labels and unpowered physical fit checks still apply.

## Cost basis

The [JLC fee schedule](https://jlcpcb.com/help/article/pcb-assembly-price) supplies the unit rates. The [Preferred exemption](https://jlcpcb.com/help/article/pcb-assembly-faqs) applies to Economic. Where the FAQ quotes different solder rates, the model uses the dedicated price table. Fees recur per order.

| Fixed USD per full order | Economic | Standard |
|---|---:|---:|
| Single-side setup | 8.18 | 25.56 |
| Stencil | 1.53 | 8.21 |
| SMT feeders | 18 × 3.07 = 55.26 | 42 × 1.53 = 64.26 |
| Manual solder setup | 3.58 | 3.58 |
| Placement review | 0.45 | 0.45 |
| Fixed packing | 0.00 | 0.50 |
| **Total** | **69.00** | **102.56** |

- **Parts** cost $97.09 for three including placement loss and minimums. The model takes the larger of the order minimum and fitted count plus per-code loss, rounds loose lines up to purchase increments, and prices that quantity. It includes no separate repair reserve. The 49 codes for 140 placements comprise 17 Basic, seven Preferred and 18 Extended SMT lines plus seven through-hole lines.
- **Soldering** adds $1.2484 per board. Count 442 physical SMT joints at $0.0016 and 33 manual joints at $0.0164. The latter cover 15 KEFA contacts, 10 converter pins, four jumper pins and four USB shell tabs. J6 shares four lands across eight logical power and ground pins. Paste subdivisions and thermal vias add no placements. If JLC bills feeders on seven manually loaded codes as well, add $21.49 Economic or $10.71 Standard per order.
- **Inspection and packing** use zero flagged X-ray devices in the listing snapshot. If the factory requires X-ray on a concealed pad, a single such device per board adds $1.64 per board through ten. Check the actual stepped fee for multiple devices. Standard adds $0.00003 per cm² and the $0.48 SMT floor is covered by the joint charge.
- **Bare boards** use $31.50 for five and $38.00 for ten as planning allowances, carried from the same-size Rev G model. [JLC’s four-layer starting price](https://jlcpcb.com/features/4-layer-pcb) covers a smaller board. Confirm the 2116 stack, the three-of-five option, rails and quoted fabrication charges. Totals use unrounded costs, so rounded columns can differ by one cent.
- **Excluded** are surcharges for panel edges, fixtures, special surface treatment, filled vias or process changes, tools, repair parts, wiring, antenna, terminations, optional JP4 and JP5 shunts, keying, enclosure, programming, functional tests and rework. The through-hole parts are budgeted for factory installation. None has confirmed factory acceptance.

## Selective hand installation

The hand-fit archive removes U3 and C15 from placement, BOM and stencil. All other parts including through-hole parts stay with the factory. The one- and three-part omissions below are sensitivity calculations only. Omitting U3 alone leaves the C15 issue. Removing U14 too saves only about $3 more on three and adds soldering across the isolation boundary.

| Assembled | U3 only, spring batch / each | U3 + C15, spring batch / each | Saving vs full Standard, batch / each | U3 + C15 + U14, spring batch / each |
|---:|---:|---:|---:|---:|
| 2 | 176.33 / 88.17 | 173.26 / 86.63 | 39.74 / 19.87 | 170.23 / 85.12 |
| 3 | 207.65 / 69.22 | 204.58 / 68.19 | 39.76 / 13.25 | 201.56 / 67.19 |
| 5 | 265.82 / 53.16 | 262.74 / 52.55 | 39.80 / 7.96 | 259.76 / 51.95 |
| 10 | 399.99 / 40.00 | 396.90 / 39.69 | 39.97 / 4.00 | 393.96 / 39.40 |

For three, allow $178.65 at JLC plus $16.49 for three [U3 modules](https://www.lcsc.com/product-detail/C49164661.html) and five [C15 capacitors](https://www.lcsc.com/product-detail/C128458.html), then $9.43 for plugs. The module has 40 edge pads and a central ground pad. Use a controlled paste application, preheat, local heat with a thermocouple and magnification. Inspect the center joint and install C15 last with correct polarity, avoiding another reflow over the board. Account for the time, risk of poor ground soldering, heat damage and any second shipping charge before taking the saving.

## Checks before requesting a quote

1. Run `python3 -B gen/cost.py` from the repository root to check the price snapshots against the generated and routed BOM. Use `--write` after review to regenerate the two derived reports. The script works offline.
2. Refresh [JLC quantities, prices and tiers](parts-estimate-rev-h-20261227.csv) and [LCSC loose parts](parts-estimate-rev-h-loose.csv). Check the [quantity breakdown](parts-estimate-rev-h-quantities.csv) and [all batch scenarios](parts-estimate-rev-h-batches.csv). Confirm no substitutions without reviewing the [alternatives](ALTERNATIVES.md).
3. Request the appropriate top-only assembly package for green, 1.6 mm JLC04161H-2116. Check all parts, polarity, package origins, U13 thermal pad and paste, U3 ground, USB shell, switch access and J1–J5 overhang in the factory preview. Check [harness fit](../HARNESS.md). The two archives have different paste images. Keep each with its own BOM and placement file.
