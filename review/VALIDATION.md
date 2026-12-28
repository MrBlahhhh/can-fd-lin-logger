# Rev I verification · 28 December 2026

**Ready to order as a prototype on Standard PCBA.** The [board](../bus-logger.kicad_pcb) passed every digital check, and no known design bug is open. No board has been built or tested, so check JLC's preview and live quote before paying, then follow the bench steps below before a vehicle. Economic PCBA is cheaper but exceeds two parts' peak temperature limits. Use the [Rev I quote files](../release/Rev-I/README.md) as a matched set.

## Fit to the design goals

| Goal | Result |
| --- | --- |
| Two CAN FD taps, one Classical CAN and one LIN at once | Met in hardware. Separate controllers, SPI buses, TWAI and UART. |
| Listen by default, transmit only on purpose | Met in hardware. Vehicle power, 3.3 V, heartbeat and a per-port request are all required. |
| J3 can acknowledge the pressure node | Met. Needs external termination and the pressure profile. |
| USB data isolated from the vehicle, no backfeed into it | Met on paper by U14, U15 and D12. Measure it. |
| Run from USB on the bench | Met for light capture with JP5 fitted, radio off and no card. |
| Optional microSD | Met. Sudden key-off can lose data. |
| Full JLC assembly at the lowest sound price | Met, about $85 each for three. See [cost](COST.md). |
| Working logger out of the box | **Not yet.** The ESP32 application and host software are not written. |

## Results against the Rev H review

| Finding | Rev I change and check |
| --- | --- |
| USB retention | Both [HRO J6](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf?productCode=C165948) front slots measure 0.60 × 1.40 mm in the plated drill export. Lands are 1.00 × 1.80 mm. The two rear slots remain 0.60 × 1.70 mm. JP4 and JP5 use 1.10 mm holes. |
| eFuse | All sixteen U13 prints are 1.50 × 0.45 mm on 5.80 mm row centers per [TI PWP0016A](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=52). The 3.30 mm square exposed-pad print remains on EF_RTN. Six peripheral hole edges clear it by 0.45 mm. |
| ESP32 module | U3 retains continuous copper under nine 0.90 mm square mask windows on 1.40 mm centers. Twelve 0.20 mm holes are outside both mask openings and paste, with 0.15 mm nominal edge clearance. The hand-fit stencil has no U3 apertures. Require confirmation of coverage and registration. |
| Clock startup | Each FD controller has a dedicated powered 40 MHz CMOS oscillator, 100 nF bypass and 33 Ω series resistor to OSC1 over 6.44 mm of F.Cu (0 vias); OSC2 is open per Microchip KB `000015749`. Crystal gain uncertainty is removed, and external-clock tolerance is verified below. |
| Chip selects | U19 is a [74LVC2G14 Schmitt inverter](https://assets.nexperia.com/documents/data-sheet/74LVC2G14.pdf). GPIO8 and GPIO15 request selection high. [Espressif Table 2-2](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf#page=19) lists both polarities of startup glitch on GPIO18, which now carries only SPI B MOSI. Host tests reject SPI above 16 MHz. |
| Clamp and LIN decoupling | Pad-center separation U13.16 to D1.1 fell from 20.52 to 4.05 mm. U8.7 to C10.1 fell from 10.50 to 1.976 mm. U8.5 now has two direct ground vias. The [board check](../gen/verify.py) enforces those limits and the clamp and bypass returns. |
| Rail loss | U21 can withdraw TX permission on low 3.3 V independently of vehicle voltage. U20 qualifies LIN wake and supply. R48, D13 and C30 sustain the recessive TXD pull-up via R404 during mode change. The [35 µs screen](INPUT.md) assumes Q1 open and sufficient charge. Test slow falls, shorts, repeated dips and recovery. |
| C15 profile | Factory installation of the 22 µF 50 V radial capacitor follows SMT. Its two 0.80 mm holes are 2 mm apart with no stencil openings. Confirm positive lead at pad 1 and 12.5 mm height allowance. |
| Storage | J7 fitted on both builds. One-bit SDMMC retains the original data and clock pins. R44 limits contention with the ROM console. D4 reports the switch. [Optional recording](../firmware/README.md#optional-microsd-logging) needs stable J1 power and an orderly stop. |

## Before ordering

1. **Clock limit — Verified for prototype.** [Microchip DS20006027B Table 7-3 (p. 79)](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/External-CAN-FD-Controller-with-SPI-Interface-DS20006027B.pdf#page=79) and [MCP251863 DS20006624B Table 9-4 (p. 86)](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP251863-External-CAN-FD-Controller-with-Integrated-Transceiver-DS20006624.pdf#page=86) list `FOSC1,CLKI` max as 40 MHz nominal, while `FOSC1,40M` characterizes the exact same `OSC1 → SYSCLK` path (Figure 5-1, p. 75) to `40 + 0.5%` (40.200 MHz, +5,000 ppm) over 2.7–5.5 V and −40 to +150 °C. The [JWT tolerance screen](ALTERNATIVES.md) reaches 40.00212 MHz at +53 ppm (94× inside the 40.200 MHz silicon ceiling and 20–40× tighter than CAN FD timing limits). Logic levels (`0.9·VDD`/`0.1·VDD` vs `0.7·VDD`/`0.3·VDD`), edges (≤ 5 ns into ~4–6 pF on 6.44 mm F.Cu traces with 33 Ω series vs 20 ns max), startup (≤ 2 ms vs 3 ms max), floating `OSC2` (Microchip KB `000015749`) and [Errata DS80000789F (Jan 2025)](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/Errata/MCP2518FD-Silicon-Errata-and-Data-Sheet-Clarification-DS80000789.pdf) all pass. Duty cycle is an exact `45%–55%` match on paper (0% guardband), so scope `OSC1` on both receivers across supply and temperature on the pilot.
2. **Assembly and reflow — Standard PCBA verified, Economic over limit.** Request **Standard PCBA** (`240 ± 5 °C`); Economic PCBA (`255 ± 5 °C` fixed) exceeds the 250 °C limit of `U3` and `J7`. JWT's `260 ± 5 °C` curve on PDF page 7 is its J-STD-020 withstand ceiling (confirmed on page 10, Item 5); page 10, Item 4 qualifies solderability at `245 ± 5 °C` (240–250 °C) for 3 s, and SAC305 liquidus is 217 °C. A shared **240–245 °C peak (≤ 250 °C max), 60–80 s above 217 °C, 90–120 s soak (150–200 °C), ≤ 3 °C/s ramp** satisfies `U3` (MSL 3), `J7`, `Y1`/`Y3` and all remaining SMT parts, with `C15` and other THT parts fitted post-reflow. Include that remark on the Standard PCBA order, and have CAM confirm the small plated thermal holes, independent `U3` windows, `U13` stencil, `J6` slots, rotations, overhangs, panel rails, fiducials and [cost and live stock](COST.md), including harness plugs.
3. **Supply margin — Fixed.** U2 may sit at 3.168 V and still be in spec, but the first Rev I supervisors could need up to 3.189 V (U21) and 3.179 V (U20) to release. Such a board would have run with transmission or LIN permanently off. U21 is now a 2.93 V TLV803S and R45 is 62 kΩ, which puts the highest release points at 3.07 V and 3.118 V. The [input screen](../gen/input_screen.py) now fails if either crosses the supply floor or the ripple trough. Copper, placements and pinout are unchanged. Keep JP5 open on normal USB data. The 3 W USB bench path has no allowance for unrestricted radio and storage peaks.
4. **Mechanical fit.** Check the [92 × 80 mm envelope](../mechanical/README.md), cable exit, antenna insulation, J7 ejection, both shunts and enclosure. U15's nominal body gap to C20 is 0.675 mm and to C22 is 0.935 mm using the footprint body outlines. Confirm actual case tolerances and placement allowance.

## Reproducibility

[Raw checks and SHA-256 values](rev-i-validation/checks.txt) · [Build procedure](../README.md#reproduce-the-checks) · [Wiring fault review](FAULTS.md)

| Check | Result |
| --- | --- |
| KiCad 10.0.8 Linux and 10.0.9 Windows | Zero ERC and DRC violations, unconnected items and parity errors, as saved and after zone refill. |
| Rebuild from design and saved session | All 1,341 track segments and vias reproduced, including 243 routed and plane vias. |
| Electrical and reader schematics | 165 components, 532 numbered pins, 36 NC, 103 named nets. All 12 function drawings checked against KiCad. Layout, scrolling, navigation and print checks passed on 13 A3 pages including the overview. |
| USB and SDMMC returns | 5,578 centerline samples over the respective In1.Cu ground planes. Card clock, CMD and DAT0 on F.Cu, lengths within 0.004 mm including R24. |
| Factory package readback | Both ZIPs matched fresh plots, parts, coordinates and notes. The eleven non-stencil files are identical between options. The only paste difference is 49 U3 flashes. |
| [Guide](../mechanical/keying.py) | 5 nominal matches, 20 cross-port and 25 inverted cases blocked as designed. Seven closed STL meshes. Fit and retention still require samples. |
| [Firmware helpers](../firmware/test.cpp) | GCC, Clang and GCC ASan/UBSan passed on the host, including chip select, interlock, rollover, loss accounting and simulated torn sectors. An ESP-IDF application, host transport and physical card testing remain outstanding. |
| [Thermal and DC model](THERMAL-AUDIT.md) | At 25 °C ambient the modeled board peak is 43.7–46.9 °C live, 45.8–49.5 °C logging and up to 87.3 °C in sustained 200 mA card stress. These are board estimates. Check actual junctions, card temperature and enclosure cooling. |
| [RF screening](EMI.md) | 1,040 samples on two meshes. The worst modeled pickup was CS1_N. VEH_OK, TX_PERMIT and TX_HEART change layers and are outside this model. Verify on hardware. |

## Full-speed USB lengths

The [length check](../gen/usb_lengths.py) walks the active Type-C branch for each orientation. Each leg uses the same 0603 package. The figures exclude the component spans. U14 regenerates the signal between independent domains.

| Section | D+ mm | D− mm | Absolute difference mm |
|---|---:|---:|---:|
| J6 A contacts to U14 | 23.668286 | 23.668294 | 0.000008 |
| J6 B contacts to U14 | 20.278601 | 20.278294 | 0.000307 |
| U14 to U3 | 19.553968 | 19.554259 | 0.000291 |

The extra digits distinguish CAD geometry. Confirm [JLC04161H-2116](IMPEDANCE.md), thickness, etch, mask and finished trace geometry. Selected differential sections model at 87.8–92.8 Ω. Check both orientations, power orders, USB resets and sustained load on hardware.

## Before connecting to a vehicle

1. Review the actual factory parts, profile, paste, drills, U3 and U13 exposed pads and component orientation. Check the [harness](../HARNESS.md), insulated shell, antenna and mounting hardware with power removed. An extra return can bypass F1 and U13 under reverse connection.
2. Use isolated, fused, current-limited fixtures. Check J1, VBUS, VEH_OUT, TP2 and both rails through each intended operating mode and loss of either source. Test the interlock as described in [startup acceptance](STARTUP.md#acceptance-on-isolated-fixtures). Avoid fault injection on a vehicle, computer or live network.
3. Capture all four buses simultaneously against a known reference. Include identical IDs across buses, timestamp rollover and drift, stalled host, disconnect, overflow and recovery. Verify no ACK on silent taps and adequate J3 acknowledgement on its own dedicated fixture. Check interrupted LIN frames and echo.
4. Verify startup, enclosure heat, derating, transients, RF and immunity under realistic cabin conditions. Keep the prototype off vehicle networks until these checks and integration are complete.
5. Scope both rails, TX gating, LIN_EN and LIN_TXD with 3.3 V interrupted while VEH_OUT stays live. Verify at least 30 ms of qualified LIN wake time. Confirm no unintended dominant pulse on the isolated fixture.
6. Test J7 empty and inserted, with repeated boots, simulated stalled writes and controlled shutdown. Use a sacrificial card for abrupt key-off tests. Check recovered records and existing data. There is no guaranteed flush interval.
