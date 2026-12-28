# Rev I assembly estimate · 28 December 2026

**Budget $245.89 at JLCPCB to assemble three complete boards on Standard.** With five detachable plugs per board, that is **$251.45 ($83.82 each)** for screw terminals or **$255.32 ($85.11 each)** for the tool-free spring set. Keep the spring set for the existing harness unless the screw housings pass the fit check. Standard includes fitting the radial C15 and the other through-hole parts after SMT. Installing U3 yourself saves only $1.58 across three. That is $11.01 less than the first Rev I BOM, from the U16, U20 and U21 changes.

These are estimates before rails, any special processing, shipping and taxes. No order, price reservation or assembly approval is implied. **Order Standard PCBA.** Economic is $35.09 cheaper for three boards, and JLC lists every fitted part as eligible for it. It runs hotter than U3 and J7 are rated for, so that saving is at your own risk. The new 92 × 80 mm outline meets Standard's single-board minimum. The board still needs tooling edges and fiducials agreed with JLC.

## Process review

[JLCPCB capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) list 255 ± 5 °C fixed for Economic and 240 ± 5 °C for Standard. Economic is **over the published limits**, including the hand-fit option, because both U3 and J7 cap peak reflow at 250 °C (and J7 stays in the oven even with U3 omitted). **Standard PCBA overlaps every SMT part on the board** when held in the upper half of its 240 ± 5 °C window: **240–245 °C peak (≤ 250 °C max), 60–80 s above 217 °C, 90–120 s soak (150–200 °C) and ≤ 3 °C/s ramp.**

- [DOIT U3, section 8 & 12](https://datasheet.lcsc.com/datasheet/pdf/91526386e499bed82a740e5aa2bd91c0.pdf?productCode=C49164661#page=13) specifies 240–250 °C peak, 60–120 s above 217 °C, 60–120 s soak (150–180 °C), ±3 °C/s max slope, at most two reflows and **MSL 3** (168 h floor life; bake if exceeded). Verify wetting and the concealed ground joint.
- [Hirose J7, page 11](https://datasheet.lcsc.com/datasheet/pdf/ed7c38214cbd45158a701879217600e9.pdf?productCode=C114218#page=11) specifies 90–120 s preheat (150–200 °C), 230 °C min soldering (~50 s) and **250 °C maximum** (at most two cycles, tested with SAC305). A 240–245 °C peak leaves 5–10 °C margin below max.
- [JWT Y1/Y3, PDF pages 7 and 10](https://datasheet.lcsc.com/datasheet/pdf/41fbc54e19cdf342bd08307e0e826d54.pdf?productCode=C2831465#page=7): the 260 ± 5 °C (10 s max) curve on page 7 is the J-STD-020 thermal withstand ceiling (confirmed on page 10, Item 5, Resistance to Soldering Heat). Page 10, Item 4 (Solderability) explicitly qualifies wetting at **245 ± 5 °C (240–250 °C)** for 3 s, and page 7 requires ≥ 60 s above SAC305 liquidus (217 °C). All remaining SMT parts (`J6`, `D3`/`D4`, `SW1`/`SW2`, `F1`, ICs and passives) are rated ≤ 250–260 °C max and reflow cleanly at 240–245 °C.
- [Rubycon C15](https://datasheet.lcsc.com/datasheet/pdf/a54885e1d9b389f1a3c2897018605990.pdf?productCode=C432311) is a polarized radial part. Confirm factory insertion, lead forming and manual soldering after reflow. Check positive pad 1, clearance, support and proximity to the converters. This removes the prior SMD electrolytic from the shared reflow profile.
- **Recommended Standard PCBA order remark:** `Standard PCBA SAC305 reflow: target 240-245 C peak (strictly <=250 C max for U3 and J7), 60-80 s above 217 C, 90-120 s soak (150-200 C), <=3 C/s ramp. U3 is MSL 3 (bake if floor life exceeded). Fit radial C15 (pad 1 = +) and other THT parts post-reflow.`

## Factory assembly

All values are USD. JLC subtotals include the bare-board budget, parts and assembly. Add one plug set column. Each set includes one 2-way, three 3-way and one 4-way plug per board.

| Assembled | Bare | Standard JLC | Economic JLC, over limit | Loose spring | Loose screw |
|---:|---:|---:|---:|---:|---:|
| 2 | 5 | 215.56 | 180.47 | 6.29 | 5.14 |
| 3 | 5 | 245.89 | 210.80 | 9.43 | 5.56 |
| 5 | 5 | 304.25 | 269.16 | 13.87 | 7.97 |
| 10 | 10 | 434.22 | 399.11 | 23.23 | 15.11 |

| Assembled | Standard + spring, batch / each | Standard + screw | Economic + spring, over limit | Economic + screw, over limit |
|---:|---:|---:|---:|---:|
| 2 | 221.85 / 110.92 | 220.70 / 110.35 | 186.76 / 93.38 | 185.62 / 92.81 |
| 3 | 255.32 / 85.11 | 251.45 / 83.82 | 220.23 / 73.41 | 216.36 / 72.12 |
| 5 | 318.12 / 63.62 | 312.22 / 62.44 | 283.03 / 56.61 | 277.13 / 55.43 |
| 10 | 457.44 / 45.74 | 449.32 / 44.93 | 422.34 / 42.23 | 414.22 / 41.42 |

The [four-way spring plug](https://www.lcsc.com/product-detail/C441073.html) showed exactly ten available, leaving no spare at ten builds. If stock falls short, verify the [four-way screw version](https://www.lcsc.com/product-detail/C440849.html) against the guide and strain relief or wait for stock. The other four plugs may remain spring types.

## Cost basis

The [JLC assembly fee schedule](https://jlcpcb.com/help/article/pcb-assembly-price) supplies the rates. The [Preferred exemption](https://jlcpcb.com/help/article/pcb-assembly-faqs) applies only to Economic. Where the FAQ quotes different solder rates, the dedicated price table takes precedence here. Fees recur per order.

| Fixed USD per full order | Standard | Economic |
|---|---:|---:|
| Single-side setup | 25.56 | 8.18 |
| Stencil | 8.21 | 1.53 |
| SMT feeders | 45 × 1.53 = 68.85 | 19 × 3.07 = 58.33 |
| Manual solder setup | 3.58 | 3.58 |
| Placement review | 0.45 | 0.45 |
| Fixed packing | 0.50 | 0.00 |
| **Total** | **107.15** | **72.07** |

- **Components** cost $95.24 at three. The 161 placements use 53 codes, with 18 Basic, eight Preferred and 19 Extended SMT lines plus eight manually loaded codes. Use the larger of the order minimum and fitted count plus per-code placement loss. Round loose quantities to purchase increments. Apply the price break at that quantity. There is no separate repair reserve. The [independent Preferred index](https://lrks.github.io/jlcpcb-economic-parts/active.html) agrees with the previous seven fee exemptions. Verify in the quote, since the public detail pages group these with Extended. Losing all eight exemptions adds $24.56 to Economic before any adjustment to the Standard price floor.
- **Soldering** adds $1.3724 per board. There are 499 SMT joints at $0.0016 and 35 manual joints at $0.0164. Manual work covers 15 KEFA contacts, ten converter pins, four jumper pins, four USB shell tabs and two C15 leads. J6 shares four lands across eight power and ground pins. J7 has four separate shield lands. Paste subdivisions and thermal vias add no placements. If JLC bills feeders for the eight manually loaded codes too, add $12.24 Standard or $24.56 Economic per batch.
- **Inspection and packing** use no mandatory X-ray flags in the component listings. One inspected part per board adds $1.64 per board through ten, with stepped pricing for more. Confirm inspection of U3 and U13. Standard adds $0.00003/cm². Its $0.48 SMT minimum per board and the $14.93 minimum difference between eligible tiers are exceeded by the calculated fees in every modeled case.
- **Bare boards** use $39.38 for five and $47.50 for ten. This scales the Rev H planning allowances by 80/64 for the larger outline. [JLC's advertised four-layer starting price](https://jlcpcb.com/features/4-layer-pcb) is for a smaller board. This is the least certain line and only the live quote settles it. JLC charges extra for 0.20 mm holes only on vias under 0.45 mm diameter. Every 0.20 mm hole here has a pad of at least 0.50 mm, and all other vias are 0.30 mm. Select the 2116 stack if it adds nothing. Otherwise take the default 7628, which is [fine for full-speed USB](IMPEDANCE.md). Do not buy epoxy-filled vias. The twelve U3 holes sit outside its solder openings. J7's page shows a minimum of seven when bought ahead into a parts library ($9.71). If the order applies that too, add $5.55. Totals use unrounded amounts and may differ by a cent from rounded columns.
- **Excluded** are extra rails, fixtures, surface treatment, via fill, process changes, shipping, tax, duty, coupons, tools, spares, wiring, antenna, microSD cards, external terminations, optional JP4/JP5 shunts, keying, enclosure, programming, functional tests and rework. Factory acceptance of the through-hole work remains open.

## Selective hand installation

The hand-fit package omits U3 alone from placement, BOM and paste. All other parts stay with JLC. Omitting U14 as well is a calculation only. The extra saving of about $1.48 on three adds a 16-pin soldering operation across the isolation boundary.

| Assembled | Standard, fit U3, spring batch / each | Saving vs full Standard, batch / each | Standard, fit U3 + U14 | Economic, fit U3, over limit |
|---:|---:|---:|---:|---:|
| 2 | 220.29 / 110.14 | 1.56 / 0.78 | 218.79 / 109.40 | 183.66 / 91.83 |
| 3 | 253.74 / 84.58 | 1.58 / 0.53 | 252.27 / 84.09 | 217.12 / 72.37 |
| 5 | 316.51 / 63.30 | 1.61 / 0.32 | 315.08 / 63.02 | 279.88 / 55.98 |
| 10 | 455.68 / 45.57 | 1.76 / 0.18 | 454.28 / 45.43 | 419.04 / 41.90 |

For three, allow $228.77 at JLC plus $15.54 for three [U3 modules](https://www.lcsc.com/product-detail/C49164661.html) and $9.43 for the spring plugs. U3 has 40 edge pads and a concealed ground pad. Budget controlled paste application, preheat, local heat with a thermocouple, shielding, magnification and center-joint inspection for each board. The time, rework risk, possible damage to adjacent parts and an extra shipment can outweigh the saving.

## Before requesting a quote

1. Run `python -B gen/cost.py` to check the dated [JLC catalog](parts-estimate-rev-i-20261228.csv), [LCSC loose parts](parts-estimate-rev-i-loose.csv) and generated reports against the design and routed BOM. After reviewing changes, use `--write` to refresh the [quantities](parts-estimate-rev-i-quantities.csv) and [all batch scenarios](parts-estimate-rev-i-batches.csv).
2. Refresh exact stock, part tiers, minimums and price breaks before ordering. Review [alternatives](ALTERNATIVES.md) for shortages. Confirm lead forming, heat limits, concealed pads and quotes for rails and tooling.
3. Use top-only green, 1.6 mm, JLC04161H-2116 or the default 7628. Match each archive to its own paste artwork, BOM and placement file. Check all pin-one marks, polarity, U3 and U13 ground/thermal lands, orientations of Y1/Y3, card travel, J6 shell, switch access and header overhang in the factory preview. Check [harness fit](../HARNESS.md).
