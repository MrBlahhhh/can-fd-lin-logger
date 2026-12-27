# Rev D · pricing two assembled boards · 27 December 2026

**Quote only.** Budget for five 92 × 64 mm four-layer boards and top-side assembly on two. Three spares stay bare. No quote submitted, parts reserved or order placed. Three sourcing shortfalls and an assembly review remain.

| USD for the batch | All parts at JLC, Standard | Fit U3 yourself, Economic if eligible |
|---|---:|---:|
| Bare PCB estimate | 31.50 | 31.50 |
| Parts at JLC | 116.67 | 105.01 |
| Assembly and inspection | 100.50 | 80.39 |
| Estimated JLC total | **248.67** | **216.90** |
| Two loose modules | — | 13.80 |
| Total for two populated boards | **248.67** | **230.70** |
| Cost per populated board | 124.34 | 115.35 |

The estimated difference is **$17.97** before additional shipping, tax, duties, tools and rework. It depends on eligibility for Economic assembly. If both builds require Standard, the modeled savings shrink to about $2.80 including the loose modules. Excludes special via processing, fixtures, panel rails, sourcing fees, plugs, wiring, antenna, microSD card, enclosure, firmware and test. No functional result is implied.

## What changed on CAN 2

**J3 is Classical CAN only.** The [ESP32-S3 TWAI peripheral](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/peripherals/twai.html) controls this port. U6, the [NXP TJA1051T/3/1J](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf), is the transceiver. Its CAN FD speed rating does not give the ESP32-S3 controller FD support. Use J2 or J4 for a network carrying FD frames. Each has a [Microchip MCP251863](https://www.microchip.com/en-us/product/mcp251863) with an SPI controller and transceiver for Classical CAN and CAN FD.

For the same two boards and PCB allowance, Rev D saves **$12.33 on Standard** or **$10.79 on Economic** versus Rev C with three CAN FD ports. These figures use unrounded costs and exclude possible VQFN inspection. Both builds include two factory-fitted [C38695 transceivers](https://jlcpcb.com/partdetail/NXPSemicon-TJA1051T_31J/C38695) at $0.5409 each. The catalog showed 135,515 available.

| Two-board change from Rev C | USD |
|---|---:|
| Replace two MCP251863s with two TJA1051T/3/1J transceivers | −12.55 |
| Omit Y2 on each board | −1.16 |
| Omit C202, C205, C206, R201 and R202 on each board | −0.04 |
| Reduce SMT joint count by 68 across both boards | −0.11 |
| Add one feeder | +1.53 Standard or +3.07 Economic |

Retain the **/3** variant. Pin 5 uses 3.3 V logic power with C201. Pin 3 uses 5 V with C203 and C204. Other TJA1051 versions use pin 5 differently. The four remaining 18 pF capacitors per board still trigger the catalog minimum of 20 pieces for two boards. The five omitted passive positions and the crystal share part codes with the other channels, so their removal frees no feeders.

## Loader fees

[JLCPCB's fee schedule](https://jlcpcb.com/help/article/pcb-assembly-price) charges Standard for **every** SMT feeder, including Basic. Economic waives Basic and [Preferred Extended](https://jlcpcb.com/help/article/pcb-assembly-faqs). The [U3 catalog listing](https://jlcpcb.com/partdetail/3522416-ESP32_S3_WROOM_1UN16R8/C3013946) calls for Standard and X-ray. Other parts' catalog eligibility does not guarantee an Economic order.

- The [catalog snapshot](parts-estimate-20261227.csv) lists 43 part codes across 117 placements. The 37 SMT codes comprise 13 Basic, two Preferred and 22 other Extended. Six more are through-hole. Basic and Preferred account for 70 placements. Standard loading costs $56.61 at $1.53 per SMT type. U6 is Extended, with a feeder fee on both tiers.
- The Economic estimate removes only U3. The remaining 21 chargeable SMT types cost $64.47 at $3.07 each. Lower setup, stencil and inspection charges account for the overall savings. Through-hole parts are budgeted as manual work. Confirm actual billing for connectors and mixed-mount USB.
- The [four-layer benchmark](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) uses a 140 × 75 mm board. Retain its $25 engineering plus $6.50 for five as a conservative allowance for this smaller board. Standard setup/stencil are $25.56/$8.21, Economic $8.18/$1.53. Both include $3.58 labor and $0.45 placement confirmation. Standard adds about $0.50 packing and two $1.64 U3 inspections.
- Budget 384 SMT joints per full board and 343 without U3 at $0.0016 each, plus 33 hand joints including four USB shell tabs at $0.0164. Count soldered exposed pads once and omit thermal vias. U5 and U7 each have 28 perimeter lands with no optional center land. U6 has eight leads. For each line, use the greater of the placement minimum and the quantity for two boards plus the catalog loss allowance. Totals use unrounded prices. Prices for short lines are placeholders. The December 26 snapshot applies only to Rev A.

## Sourcing before approval

| Positions | Specified part | Needed incl. spares | Catalog stock |
|---|---|---:|---:|
| U5, U7 | MCP251863T-E/9PX · C20295647 | 4 | 0 |
| U1 | TRACO TSR 1-2450 · C6886877 | 2 | 0 |
| U9–U12 | SN74LVC1G126DBVR · C7834 | 12 | 9 |

Confirm availability and [sourcing](https://jlcpcb.com/features/global-sourcing-parts) before paying. The [5 × 5 mm MCP251863T-E/9PX](https://jlcpcb.com/partdetail/MicrochipTech-MCP251863T_E9PX/C20295647) is budgeted at $6.8182 per chip despite zero stock. Use the VQFN-28 suffix in both quotes. Rev B’s SSOP has a different land pattern and pin assignment.

The JLC listing for the VQFN supports both assembly tiers and did not flag X-ray. The general fee schedule includes QFN inspection. If JLC charges $1.64 each for all four VQFN controllers, add **$6.56** to either total, bringing the estimates to $255.23 or $237.26. Confirm inspection and the intentional omission of the optional center land with assembly engineering.

**Assembly hold.** Keep the centers of U5 and U7 insulated and free of solder. There are six tented vias under each exposed center. Obtain confirmation of dielectric coverage for every via beneath these packages and quote plugging if needed.

## Removable connectors

Both estimates include the board headers. The 3.50 mm Phoenix [1844236](https://jlcpcb.com/partdetail/PhoenixContact-1844236/C480590), [1844223](https://jlcpcb.com/partdetail/PhoenixContact-1844223/C3580576) and [1844210](https://jlcpcb.com/partdetail/PhoenixContact-1844210/C3584780) had 1,573, 801 and 305 pieces available respectively. Two boards need two, six and two pieces.

The five removable [harness plugs](../HARNESS.md) cost **$16.63 per set** or **$33.26 for two sets** at DigiKey US reference prices. All three FMC 1,5 models showed stock. Recheck before ordering.

| Port | Phoenix push-in plug | Quantity per set | Unit USD | Line USD |
|---|---|---:|---:|---:|
| J1 power | [1952283](https://www.digikey.com/en/products/detail/phoenix-contact/1952283/2526261) | 1 | 4.44 | 4.44 |
| J2–J4 CAN | [1952270](https://www.digikey.com/en/products/detail/phoenix-contact/1952270/1650103) | 3 | 3.32 | 9.96 |
| J5 LIN | [1952267](https://www.digikey.com/en/products/detail/phoenix-contact/1952267/2071461) | 1 | 2.23 | 2.23 |

## Fitting U3 at home

Use the bare **Espressif ESP32-S3-WROOM-1U-N16R8** module with 16 MB flash, 8 MB octal PSRAM and external antenna socket. [Mouser](https://www.mouser.com/en/ProductDetail/Espressif-Systems/ESP32-S3-WROOM-1U-N16R8?qs=Li%252BoUPsLEns6V0Pr5KRJtw%3D%3D) listed $6.90 each. A DevKit carrier will not fit. Keep the exact N16R8. [Espressif pp. 4 and 12](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=12) identify the 1.8 V GPIO47/48 issue on N16R16VA. These lines are pulled up to 3.3 V on this board. With the five harness sockets at the bottom, pad 1 is at the upper right of U3 and its antenna connector is at the lower right. Verify against the [module drawing](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=41) and PCB marker.

1. Request the self-fit build with **no paste or solder on U3**, including ground pad 41. Check the factory's own stencil plan. Dry-fit the module with power, USB, card, cable plugs and antenna disconnected.
2. For easy inspection, tack opposite corners, check alignment and solder all 40 perimeter castellations with flux and an iron. Espressif permits leaving pad 41 bare. Bonding it helps heat transfer. Check module temperature under load either way.
3. For a center bond, use a controlled amount of paste before placing the module. Excess can float the module and open edge joints. Support the PCB above a dedicated preheater with clearance under the through-hole tails. Keep the board stable and protect plastic connectors and nearby passives. Use local low-flow hot air and measure the joint region with a thermocouple. Follow the paste profile, moisture handling and [Espressif single-reflow guidance, p. 47](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=47). Air and hot-plate dial settings cannot establish joint temperature. Avoid reflowing the whole assembled board again.
4. For Sn63/Pb37 the 183 °C melting point is not a tool setting. Confirm paste storage, expiry and its own process window before use. The Espressif lead-free profile is for a different alloy. Use [fume extraction and lead hygiene](https://makerspaces.northeastern.edu/create/library/soldering-iron-user-guide/), keep equipment away from food and wash hands.
5. Let the assembly cool undisturbed. Inspect all perimeter pads under magnification, check for bridges and rail shorts, then verify 3.3 V at TP4 and boot on a current-limited supply with no vehicle attached. Visual inspection cannot verify the hidden bond.

## Quote file checks

From the logger folder run `bash gen/check.sh` then `kicad-python gen/quote.py`. Unpack either `rev-d-full.zip` or `rev-d-fit-U3-yourself.zip` and use its inner Gerbers.zip, BOM.csv and CPL.csv together. Both packages share copper, drills, outline, legend and solder mask. Expect 43 BOM lines and 117 placements for the full build or 42 lines and 116 placements for self-fit. The self-fit set removes only U3 and its 49 top paste openings, including nine center windows. JLC generates its own stencil. Confirm the U3 exclusion explicitly.

Check the placement preview for rotations, centers, polarity and pin 1, especially J1–J7, JP1–JP4, U1–U3, U5–U7, U13, D1–D10 and C15. KiCad rotations have not been verified against JLC's library. Confirm THT assembly, board edge overhang, panel clearances and [via-in-pad treatment](https://jlcpcb.com/help/article/via-in-pad-pofv-guide). U13 has a 3 × 3 mm mask opening, 12 paste windows and 15 vias on isolated RTN. [TI's example, pp. 53–54](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=53) shows a 3.3 mm square aperture for a 0.125 mm stencil. Have assembly engineering review solder volume, via filling and voiding before release. Keep RTN isolated from board ground.
