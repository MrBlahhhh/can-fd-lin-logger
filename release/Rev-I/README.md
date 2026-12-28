# Rev I quote packages

**For quotation only. Hold the order until the [pre-order checks](../../review/VALIDATION.md#before-ordering) are resolved.** Start with [full Standard assembly](rev-i-full.zip). Both options include the Hirose microSD socket, post-reflow C15 and the remaining through-hole parts. Leave JP4 and JP5 open. Cards, antenna, shunts and loose plugs are separate.

| Package | Catalog codes | Top placements | Paste flashes |
| --- | ---: | ---: | ---: |
| [Full factory assembly](rev-i-full.zip) | 53 | 161 | 511 |
| [Fit U3 locally](rev-i-fit-U3-yourself.zip) | 52 | 160 | 462 |

Use the inner Gerbers.zip with its matching BOM.csv and CPL.csv. The self-fit version leaves U3 completely bare for local installation including its hidden ground joint. It saves an estimated $1.57 over three units. Three full boards with spring plugs are estimated at $266.33 before panel costs, shipping, tax and accessories. Refresh the [costs and stock](../../review/COST.md) before ordering.

- Request JLC04161H-2116, four layers, 1.6 mm, 92 × 80 mm. Check overhang and clearance on both connector edges, rail removal, assembly rotations and fiducials. Confirm component-level profiles for the oscillators, J7 and U3 where fitted. No substitutions approved.
- Confirm the twelve 0.20 mm U3 thermal holes remain covered on both faces between the nine separate windows, plus the six thermal holes around U13’s 3.30 mm square EF_RTN aperture. Check stencil thickness, registration and voids. Review front and rear J6 slots at finished size.
- Confirm pin 1 at the lower left of Y1/Y3 in top view, U15 pin 1 near J6, C15 positive at pad 1, D12 cathode toward VIN_PROTECTED and J7 orientation. J7 placement uses its body excluding the ejected card. Check the supplier preview against [top view](../../review/top.png).
- [Checksums and verification log](../../review/rev-i-validation/checks.txt) cover both packages. Run `python3 -B gen/check_release.py` from the checkout for an independent readback.
