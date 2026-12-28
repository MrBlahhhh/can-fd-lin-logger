# Rev I quote packages

**Prototype quote packages — oscillator tolerance and Standard PCBA reflow profile verified** ([details](../../review/VALIDATION.md#before-ordering)). Start with [full Standard assembly](rev-i-full.zip); Economic PCBA (`255 ± 5 °C` fixed) is over the `U3` and `J7` 250 °C limits. Both options include the Hirose microSD socket, post-reflow C15 and the remaining through-hole parts. Leave JP4 and JP5 open. Cards, antenna, shunts and loose plugs are separate.

| Package | Catalog codes | Top placements | Paste flashes |
| --- | ---: | ---: | ---: |
| [Full factory assembly](rev-i-full.zip) | 53 | 161 | 511 |
| [Fit U3 locally](rev-i-fit-U3-yourself.zip) | 52 | 160 | 462 |

**BOM revised 28 December.** U16/U20 are now C42394092, U21 is C132016 and R45 is C23221. The Gerbers and placements are unchanged. Discard any earlier download of these ZIPs.

Use the inner Gerbers.zip with its matching BOM.csv and CPL.csv. The self-fit version leaves U3 completely bare for local installation including its hidden ground joint. It saves an estimated $1.58 over three units. Three full boards with spring plugs are estimated at $255.32 before panel costs, shipping, tax and accessories. Refresh the [costs and stock](../../review/COST.md) before ordering.

- Request **Standard PCBA** with four layers, JLC04161H-2116 (the default 7628 is fine if 2116 costs extra), 1.6 mm, 92 × 80 mm. Add assembly remark: `Standard PCBA SAC305 reflow: target 240-245 C peak (strictly <=250 C max for U3 and J7), 60-80 s above 217 C, 90-120 s soak (150-200 C), <=3 C/s ramp. U3 is MSL 3 (bake if floor life exceeded). Fit radial C15 (pad 1 = +) and other THT parts post-reflow.` Check overhang and clearance on both connector edges, rail removal, assembly rotations and fiducials. No substitutions approved.
- Confirm the twelve 0.20 mm U3 thermal holes remain covered on both faces between the nine separate windows, plus the six thermal holes around U13’s 3.30 mm square EF_RTN aperture. Check stencil thickness, registration and voids. Review front and rear J6 slots at finished size.
- Confirm pin 1 at the lower left of Y1/Y3 in top view, U15 pin 1 near J6, C15 positive at pad 1, D12 cathode toward VIN_PROTECTED and J7 orientation. J7 placement uses its body excluding the ejected card. Check the supplier preview against [top view](../../review/top.png).
- [Checksums and verification log](../../review/rev-i-validation/checks.txt) cover both packages. Run `python3 -B gen/check_release.py` from the checkout for an independent readback.
