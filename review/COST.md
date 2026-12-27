# Rev E · pricing three assembled boards · 27 December 2026

**The cheapest way to get three is to let JLCPCB build everything except U3, on Economic assembly, and solder the three ESP32 modules yourself.** About $157 all in, against $205 with U3 fitted at the factory. Estimate only. No quote submitted, parts reserved or order placed.

| USD for three boards | U3 fitted by JLC, Standard | Fit U3 yourself, Economic |
|---|---:|---:|
| Five bare PCBs, allowance | 31.50 | 31.50 |
| Parts at JLC | 71.57 | 54.09 |
| Assembly fees | 101.47 | 50.57 |
| JLC total | **204.54** | **136.16** |
| Three loose modules | in the parts line | 20.70 |
| Total for three boards | **204.54** | **156.86** |
| Each | 68.18 | 52.29 |

Rev D for the same three boards prices at $308.11 and $288.07, using placeholder prices for three parts that were out of stock. Shipping, tax, duty, coupons, plugs, wiring, antennas, cards and enclosures are extra in every column.

Two figures need the live quote. The PCB allowance comes from [JLC's own example](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) of a larger 140 × 75 mm board. This board is under 100 × 100 mm, where JLC advertises much lower prototype pricing, so the real number is probably lower. JLC's pages also don't say whether three out of five boards can be assembled, so check the PCBA quantity box accepts 3.

## What Rev E changed to get here

| Change | Rev D | Rev E | Effect for three boards |
|---|---|---|---|
| 3.3 V 2 A module, U2 | TSR 2-2433, $17.80 | K7803-2000R3, $2.88 | about −$45 |
| CAN FD, two channels | MCP251863, none in stock | MCP2518FD plus the TJA1051 already used on CAN 2 | about −$29 |
| 5 V 1 A module, U1 | TSR 1-2450, none in stock | K7805-1000R3, $2.35 | about −$9 |
| Transmit gates | Four SN74LVC1G126, 3 in stock | CAN uses the transceiver silent pin, LIN uses one Basic MOSFET | one fewer feeder, sourcing hold gone |
| Board headers | Phoenix MC 1,5 | KEFA KF2EDGR on the same land pattern | about −$11 |
| Chargeable Extended SMT types, without U3 | 21 | 11 | −$30.70 on Economic |

No part on the list is short for three boards. [Every line](parts-estimate-rev-e-20261227.csv) was priced from the live catalog.

**Thin stock.** U2 has 59 pieces under C5379717. YLPTEC C18212378 at about $3.17 is sold as the same module with 345 in stock, but its datasheet wasn't available, so check its pinout and height before using it. U8, the LIN transceiver, has 416.

## Fees used

From [JLC's fee schedule](https://jlcpcb.com/help/article/pcb-assembly-price). Economic setup is $8.18, stencil $1.53 and each Extended SMT type $3.07. Basic and [Preferred](https://jlcpcb.com/help/article/pcb-assembly-faqs) types load free. Standard setup is $25.56, stencil $8.21 and **every** SMT type costs $1.53, Basic included, plus $0.48 a board and about $0.50 packing. Both add $3.58 hand-solder labor and $0.45 placement confirmation.

- The full build has 41 part codes on 108 placements. Six codes are through-hole and 35 are SMT: 18 Basic, five Preferred and 12 other Extended including U3.
- Joints per board: 340 SMT at $0.0016 and 33 by hand at $0.0164, counting the four USB shell tabs. U3 is 41 of the SMT joints.
- The [U3 listing](https://jlcpcb.com/partdetail/3522416-ESP32_S3_WROOM_1UN16R8/C3013946) is Standard only and flagged for X-ray, budgeted at $1.64 each. It's the only part here that forces Standard. Every other code is listed for both tiers.
- Quantities are three boards plus the catalog's loss allowance, or its minimum if larger.

An 8 MB flash module, ESP32-S3-WROOM-1U-N8R8 (C2980300, $5.08), drops into the same pads and wasn't flagged for X-ray. It saves roughly $2 to $7 on three factory-fitted boards. The logger records to microSD, so the flash only holds firmware.

## Cable plugs

The plugs aren't soldered, so they're bought loose and aren't in the totals. KEFA plugs made for the fitted headers:

| Port | Push-in spring | Unit USD | Screw | Unit USD |
|---|---|---:|---|---:|
| J1 power | KF2EDGKD-3.5-4P · C441073 | 0.848 | C440849 | 0.409 |
| J2–J4 CAN, three | KF2EDGKD-3.5-3P · C441072 | 0.608 | C440848 | 0.314 |
| J5 LIN | KF2EDGKD-3.5-2P · C441071 | 0.446 | C440847 | 0.225 |
| Set of five | | **3.12** | | **1.58** |

The 4-way push-in plug had only 10 in stock. The Phoenix set for Rev D was $16.63. The enlarged holes also take the Phoenix headers if you'd rather fit those. Phoenix plugs in KEFA headers haven't been checked.

## Fitting U3 at home

Use the bare **ESP32-S3-WROOM-1U-N16R8**. [Mouser](https://www.mouser.com/en/ProductDetail/Espressif-Systems/ESP32-S3-WROOM-1U-N16R8?qs=Li%252BoUPsLEns6V0Pr5KRJtw%3D%3D) listed it at $6.90. A DevKit won't fit. Don't substitute N16R16VA, which runs GPIO47 and GPIO48 at 1.8 V. With the harness connectors at the bottom, pad 1 is at the upper right of U3 and its antenna socket is at the lower right. Check against the [module drawing](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=41).

1. Order with **no paste or solder on U3**, including ground pad 41. Dry-fit the module first with everything unplugged.
2. Tack opposite corners, check alignment, then solder all 40 edge pads with flux and an iron. Espressif permits leaving pad 41 bare. Soldering it helps the heat out.
3. To bond pad 41, put a controlled amount of paste down before placing the module. Too much floats it. Preheat the board from below, use low-flow hot air, and measure the joint area with a thermocouple. Follow the paste profile and [Espressif's reflow guidance, p. 47](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=47). Don't reflow the whole assembled board again.
4. Inspect every edge pad under magnification and check the rails for shorts. Then power it from a current-limited supply with no vehicle connected and look for 3.3 V at TP4.

## Before paying

Run `bash gen/check.sh`, then `kicad-python gen/quote.py`. It writes `rev-e-full.zip` and `rev-e-fit-U3-yourself.zip` to `.build`. Unpack one and upload its inner Gerbers.zip, BOM.csv and CPL.csv. Expect 41 lines, 108 placements and 359 paste flashes, or 40, 107 and 310 for self-fit.

- Choose Economic, five PCBs, assemble three, top side.
- Go through the placement preview part by part. KiCad's rotations haven't been checked against JLC's library. Look hardest at U1, U2, U4–U9, U11, U13, Q1, D1–D10, C15 and J1–J7.
- J1–J5 sit slightly past the lower board edge. Confirm that's acceptable.
- U13 has 15 open vias in its thermal pad on the isolated RTN island. Ask about [via-in-pad treatment](https://jlcpcb.com/help/article/via-in-pad-pofv-guide) if they raise it, and keep RTN separate from ground.
- Refuse substitutions without asking. The TJA1051T needs the /3 suffix.
