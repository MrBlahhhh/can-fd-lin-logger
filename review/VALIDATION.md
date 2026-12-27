# Rev G verification · 27 December 2026

**Quote prototype only.** These are design checks and numerical models. There is no physical board, firmware acceptance, operating temperature rating, immunity result or vehicle qualification. The main remaining risks are additional chassis connections, startup and recovery, hot operation, and actual RF performance.

See the [independent Rev G review](rev-g-validation/README.md) for source handover, USB current, powered wiring faults, dual-source heat and factory reflow limits.

## Reproducibility

The checked PCB SHA-256 is `645ebc9941f9c1e535205d7c6f031a5f5d49d1409d6b2b9f65584405f9d29cc4`. Use the [rebuild instructions](../README.md#reproduce-the-checks) with KiCad 10.0.8. Design changes belong in the generators as well as the editable files.

| Check | Result on the saved board |
|---|---|
| Electrical rules, layout and fresh zone refill | 0 ERC, 0 DRC, 0 unrouted connections and 0 schematic parity issues |
| Independent part and pad checks | 127 references, 417 logical pins, including 4 bare test points and 31 unused pins |
| Functional drawings | 82 named nets traced against KiCad and their drawn wires. Browser clipping, overlap, mobile navigation and linked 11-page A3 PDF checks passed |
| Saved route replay | 1,012 segments and vias reproduced with the same nets, layers, widths, drills and endpoints |
| USB separation | All seven zone boundaries, pad boxes, tracks and via disks checked against separate copper regions. 0.8 mm exclusion around the host region in this geometry. Functional isolation only |
| USB supply | VBUS reaches the logger only through Q5, U15 and D11, by exact net membership. D11's feed to U1 and U2 measures about 64 and 71 mΩ in copper. Logging draws 1.75 W of U15's 3 W in the load model. No bench test |
| Plane coverage | 5,578 centerline samples on the three active card paths and both USB pairs at intervals ≤25 µm all have the intended In1 ground below them |
| Mechanical coding | CAD accepts 5 intended mates and blocks 20 wrong positions and 25 inversions. Seven closed STL meshes. Housing tolerances, adhesive and printed fit need samples |
| [Wiring faults](FAULTS.md) | Static connector, bias and extra-return checks. Counts include 5,184 within-plug permutations. Passing the topology assertions does not mean every fault is safe |
| [Input](INPUT.md) and [thermal](THERMAL.md) | 16 transient cases plus DC and thermal sweeps. Coincident RF and card startup, sealed enclosures and high ambient are unqualified |
| [Copper heating](THERMAL-AUDIT.md) | KiPI DC voltage losses and heat spreading with 3 thermal grids and 2 module heat distributions. Sustained operation requires bench validation |
| [RF screen](EMI.md) | 624 normalized port and mode samples over 13 frequencies at two mesh settings. No EMC pass inferred |
| [Sourcing](ALTERNATIVES.md) | 45 unique fitted codes, 123 placements. Catalog and arithmetic checks are separate from factory approval |

## Routed signal paths

The [USB check](../gen/usb_lengths.py) walks pad-center paths on the actual saved board. It takes the active Type-C branch for each orientation. Both legs of each independent pair use the same 0603 resistor package, so both component spans are excluded. The ADuM3160 regenerates USB between the two domains.

| Full-speed section | D+ mm | D− mm | Absolute skew mm |
|---|---:|---:|---:|
| J6 A contacts to U14 | 23.668286 | 23.668294 | 0.000008 |
| J6 B contacts to U14 | 20.278601 | 20.278294 | 0.000307 |
| U14 to U3 | 19.553968 | 19.554259 | 0.000291 |

The [one-bit SDMMC check](../gen/sd_f.py) measures each pad-to-pad run. The clock has 2.7250 mm from the module to R24, 1.6500 mm of component pad span and 12.3198 mm onward to the socket. The resulting 16.6948 mm path compares with 16.6984 mm for CMD and 16.6977 mm for DAT0. The pull-up lands are inline. DAT1–3 and card detect have no synchronous payload timing role. All measured paths are locked on F.Cu without vias. The extra decimal places identify CAD differences only. Resistor delay, package routing and connector contacts are outside the length check.

Use [Espressif's S3 guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html) as the layout target. The [SDMMC GPIO matrix](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/peripherals/sdmmc_host.html) permits the GPIO10/11 exchange. Request [JLC04161H-2116](IMPEDANCE.md), confirm actual dielectric, copper, etch and mask with the fabricator and recheck before changing stack. An electrical-length match, eye opening and impedance tolerance have not been measured.

## Physical acceptance still required

1. Verify loaded parts, via treatment, orientation and plating. Check U3 center-pad wetting, U13's isolated RTN, converter clearances, SD insertion, U.FL cable exit and the mechanical guide. Insulate the USB shell from the case.
2. Check each [harness](../HARNESS.md) with power removed. Use appropriate fused, current-limited fixtures with no vehicle attached. Check for additional returns before energizing. Never deliberately apply a fault above component limits.
3. Scope the three S pins, TXD, two LIN controls, EN and rails through cold startup, slow ramps, watchdog, warm reset, ROM boot and power loss. Verify no dominant pulses with independent instruments. Follow the [startup plan](STARTUP.md). Never use a Rev E firmware image.
4. Check cold start, repeated inrush, rail overshoot, hot components, case temperatures, regulator derating and coincident radio and SD writes. Test with the intended enclosure and airflow. Treat the sustained stress model as a reason to stop short of production.
5. Exercise USB-C in both orientations, independent host/board power order and download recovery. Check SD timing and long writes with several cards. Count losses and latency during simultaneous bus load, including FD on J2/J4, Classical on J3, and LIN echo and bias. Establish listen-only operation before enabling one isolated bench channel at a time.
6. Test the USB supply on the bench before any vehicle. With J1 at 12 V and nothing plugged into J6, confirm VBUS stays at zero. With USB on and J1 open, confirm J1 stays near zero. Swap sources under load both ways. Measure U15's case, the port current while logging, and the 3.3 V rail through a USB-only cold start.
7. Measure conducted and radiated emissions, immunity, transients and ESD using the intended harness, case, antenna and loads. Test vibration, plug retention and strain relief. No road use follows from a simulated pass.
