# Rev G assembly estimate · 27 December 2026

**Choose full Economic assembly, including U3 and all through-hole parts.** For three assembled boards, budget **$184.65 at JLCPCB** plus **$9.43 for the detachable spring plugs** at LCSC, or **$194.08 total, $64.69 each**. The screw plug option brings that to **$190.20**. USB power accounts for **$8.10** of the batch, or $2.70 a board, almost all of it U15. These are estimates for untested assemblies. No files were uploaded and no inventory was reserved.

The [DOIT ESPS3-32E-N16R8](https://jlcpcb.com/partdetail/DOIT-ESPS3_32EN16R8/C49164661) retains 16 MB flash, 8 MB PSRAM and an external antenna socket. This exact module is listed for Economic assembly. The similarly sized [Espressif WROOM-1U](https://jlcpcb.com/partdetail/3522416-ESP32_S3_WROOM_1UN16R8/C3013946) forces Standard and carries an X-ray flag. On this same design the module change saves about **$44 on three factory builds**. [Selection and electrical checks](ALTERNATIVES.md) cover the differences and remaining test work.

## Full factory assembly

All amounts are USD before shipping, taxes, duties and discounts. Each board gets five loose plugs. Spring is the harness BOM choice. Add one plug column to the JLC subtotal, never both.

| Boards assembled | Bare boards | Economic JLC | Standard JLC | Spring plugs | Screw plugs |
|---:|---:|---:|---:|---:|---:|
| 2 | 5 | 155.55 | 192.21 | 6.29 | 5.14 |
| 3 | 5 | 184.65 | 221.30 | 9.43 | 5.56 |
| 5 | 5 | 239.86 | 276.52 | 13.87 | 7.97 |
| 10 | 10 | 359.67 | 396.34 | 23.23 | 15.11 |

| Boards | Economic + spring, batch / each | Economic + screw, batch / each | Standard + spring, batch / each | Standard + screw, batch / each |
|---:|---:|---:|---:|---:|
| 2 | 161.84 / 80.92 | 160.70 / 80.35 | 198.49 / 99.25 | 197.35 / 98.67 |
| 3 | 194.08 / 64.69 | 190.20 / 63.40 | 230.73 / 76.91 | 226.86 / 75.62 |
| 5 | 253.73 / 50.75 | 247.83 / 49.57 | 290.39 / 58.08 | 284.49 / 56.90 |
| 10 | 382.90 / 38.29 | 374.78 / 37.48 | 419.57 / 41.96 | 411.45 / 41.14 |

**Supply risk at ten.** The four-way spring plug [C441073](https://www.lcsc.com/product-detail/C441073.html) has exactly ten available. There is no spare. Switch J1 to the [four-way screw plug C440849](https://www.lcsc.com/product-detail/C440849.html) if the count drops. A mixed set leaves the other four plugs unchanged. LCSC sells the two- and three-way screw plugs in fives. A three-board order buys 5, 10 and 3 of the two-, three- and four-way screw plugs respectively. Order increments are included. The fitted JLC list covers all four batches, including the listed placement loss and minima. No separate repair stock is assumed.

## What the assembler charges

The [JLC fee schedule](https://jlcpcb.com/help/article/pcb-assembly-price) and [Preferred exemption](https://jlcpcb.com/help/article/pcb-assembly-faqs) give the following breakdown. Fixed costs recur on each new order. Stencil storage and a reused stencil are excluded.

| USD per order | Economic | Standard |
|---|---:|---:|
| Single-side setup | 8.18 | 25.56 |
| Stencil | 1.53 | 8.21 |
| Load SMT feeders | 15 × 3.07 = 46.05 | 38 × 1.53 = 58.14 |
| Hand-solder labor | 3.58 | 3.58 |
| Confirm placements | 0.45 | 0.45 |
| Fixed packing | 0.00 | 0.50 |
| **Fixed total** | **59.79** | **96.44** |

- **Parts** vary with batch quantity. A three-board batch includes $89.95 in fitted parts. Take the greater of the catalog minimum and the fitted quantity plus loss for each code, then use that quantity's price break. Loose lines use LCSC minimums and purchase increments separately.
- **Soldering** adds $1.1356 per full board. Count 392 SMT joints at $0.0016 and 31 manual joints at $0.0164. The latter cover 15 KEFA pins, ten converter leads, two JP4 pins and four USB shell tabs. Thermal vias and the four copper test pads add no placements. The 45 codes on 123 placements include 18 Basic, five Preferred and 15 chargeable Extended SMT codes, plus seven through-hole codes. JLC supports [mixed assembly on both tiers](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). This estimate treats the seven through-hole codes as hand-loaded. If JLC bills feeders on all seven as well, add up to $21.49 Economic or $10.71 Standard per order.
- **Inspection and packing.** No fitted catalog page flagged X-ray. JLC may require it for hidden joints such as U3 or U13. One flagged device per board would add $1.64 per board through ten. Standard adds $0.00003 per cm² of assembled board area. Its $0.48 bulk SMT minimum is already covered by $0.63 of SMT work per board. The $14.93 price difference rule adds nothing here.
- **Bare boards** use budget allowances of $31.50 for five and $38.00 for ten. The former follows the earlier estimate based on [JLC's larger four-layer example](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype). The latter is a planning assumption. Replace those figures with the actual fabrication lines. The [advertised four-layer starting price](https://jlcpcb.com/features/4-layer-pcb) uses a 50 × 50 mm board. This one measures 92 × 64 mm. JLC documents five bare boards and as few as two assembled. Confirm the three-of-five quantity in the quote form.
- **Excluded** are any surcharge for rails, fixtures, via filling, special finishes or process changes, a second shipping charge for loose components, wiring, strain relief, antenna, card, external termination, JP4 shunt, enclosure, programming, functional tests and rework. Each total uses unrounded line amounts, so rounded columns can differ by a cent.

## Hand installation

Keep both ICs on the factory order. Buying U3 separately saves about $3 per **batch** after the loose module. Installing U14 too roughly doubles that saving. The extra assembly effort and inspection risk outweigh the small difference for a first build.

| Boards | Economic with U3 fitted at home, spring plugs included, batch / each | Saving per batch / each | Fit U3 and U14 at home, batch / each | Saving per batch / each |
|---:|---:|---:|---:|---:|
| 2 | 158.74 / 79.37 | 3.10 / 1.55 | 155.75 / 77.87 | 6.09 / 3.04 |
| 3 | 190.96 / 63.65 | 3.11 / 1.04 | 188.01 / 62.67 | 6.07 / 2.02 |
| 5 | 250.59 / 50.12 | 3.14 / 0.63 | 247.71 / 49.54 | 6.02 / 1.20 |
| 10 | 379.61 / 37.96 | 3.29 / 0.33 | 376.85 / 37.68 | 6.05 / 0.61 |

The loose [U3](https://www.lcsc.com/product-detail/C49164661.html) and [U14](https://www.lcsc.com/product-detail/C284149.html) start at $5.1795 and $5.1966 each. Hand estimates assume no extra shipping, labor, spare ICs, tools or soldering supplies. Each omitted component must be absent from the BOM, placements and paste image. U3 has 40 edge pads and a center ground pad. Follow [DOIT sections 8–11](https://datasheet.lcsc.com/datasheet/pdf/91526386e499bed82a740e5aa2bd91c0.pdf?productCode=C49164661#page=13) for temperature, reflow count and moisture handling. Use a controlled paste process, preheat, low-flow air, thermocouple and magnification. U14 adds 16 pins across the USB isolation gap. Check joints and isolation before power. The two-IC omission is a pricing scenario only.

## Checks before requesting a quote

1. Run `python3 -B gen/cost.py` from the repository root to verify the price reports against the current design. `--write` regenerates the two derived reports after a catalog update. Prices and inventory are dated snapshots. The script makes no network requests.
2. Run the project's board checks and quote exporter. Use the full-build set. Check all 45 exact codes and 123 placements against the factory preview, especially U3, U14, the three EVISUN cases, J1–J7, F1, U13, MOSFETs, diodes and polarized C15. Do not silently accept a cross-brand substitute with the same abbreviated model.
3. Request green 1.6 mm JLC04161H-2116 four-layer single-sided assembly on a supported stack-up. Confirm Economic eligibility, tooling edges, header overhang, USB and card access, lead clearances and open thermal vias under U3 and U13. Standard lists a 70 × 70 mm minimum, so the 64 mm side requires additional [edge rails or panel processing](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service). Reprice if the assembler changes the process.
4. Check the [harness instructions](../HARNESS.md) before wiring. JLC installs the headers. Buy the cable plugs separately. The [alternatives review](ALTERNATIVES.md) lists outstanding qualification work. A quote does not establish electrical or thermal safety.

The input files record [JLC exact codes, tiers, prices, loss and links](parts-estimate-rev-g-20261227.csv) and [LCSC loose prices, minimums and links](parts-estimate-rev-g-loose.csv). Use the [purchased quantities per code](parts-estimate-rev-g-quantities.csv) and [batch breakdowns](parts-estimate-rev-g-batches.csv) to reconcile a quote.
