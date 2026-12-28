# Rev H quote packages

**Superseded by [Rev I](../Rev-I/README.md).** Retained for history. Use the matching Rev H commit for the old checks. Do not order this revision.

**Quotation only. No manufacturing approval.** Start with [full factory assembly](rev-h-full.zip), including U3, C15 and through-hole parts. Request a component-level profile review. Keep JP4 and JP5 open. Loose plugs are separate.

| Package | Catalog codes | Top placements | Paste flashes |
|---|---:|---:|---:|
| [Full](rev-h-full.zip) | 49 | 140 | 454 |
| [Fit U3 and C15 locally](rev-h-fit-U3-C15-yourself.zip) | 47 | 138 | 403 |

Each ZIP contains a nested `Gerbers.zip` and matching `BOM.csv`, `CPL.csv`, notes and cost review. The second option removes all U3 and C15 paste and placements. It preserves both footprints, copper, drills and mask. Leave both components unsoldered in that factory build. Never mix the packages.

- Request JLC04161H-2116, four layers, 1.6 mm. Confirm the fab stack, via processing, position rotations, polarized parts, loose harness and through-hole placement. D12 cathode goes to VIN_PROTECTED. Check U15 pin 1 by J6. U13 pad 17 is EF_RTN with a 3.30 mm square paste aperture for the proposed 0.125 mm stencil. Check the six peripheral thermal vias, actual stencil and void acceptance.
- Three fully assembled with spring plugs are estimated at $210.77 on Economic, conditional on the U3 and C15 part temperatures. Standard at $244.33 is the preferred full-build process for review. Confirm tooling rails for the 64 mm dimension. The self-fit Economic option is estimated at $204.58 including loose parts and spring plugs. Freight, tax and possible rails are extra. See [cost and process limits](../../review/COST.md) and [electrical verification](../../review/VALIDATION.md).
- Run `python3 -B gen/check_release.py` from the repository root to inspect the saved ZIPs. Check the factory previews against [the board](../../bus-logger.kicad_pcb). No substitutions are approved.

## SHA-256 of these archives

- rev-h-fit-U3-C15-yourself.zip — `84c7ff893d627e334681f219268662db7a5e00e838a2c09a0c87355642b64c74`
- rev-h-full.zip — `ab168fb5818b0a56a752cd74adec9d5eb7e59f86a805a29bfd240b14e56287d4`
