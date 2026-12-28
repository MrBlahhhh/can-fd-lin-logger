# Rev I wiring fault review

**Arbitrary miswiring can still damage the board, wiring or another node.** J1.4 connects directly to logger ground. A positive lead there and any other conductive return to chassis form a short outside both F1 and U13. Fuse the positive feed at its source. Keep the enclosure, antenna hardware and the USB shell isolated from unintended returns. Leave JP4 open on a vehicle network. Check the [wire map](../HARNESS.md) and continuity before powering anything.

This is a static review of the saved Rev I board. Reproduce with `kicad-python gen/fault_screen.py`. The script compares all numbered pads and component values to the design manifest, then independently checks port assignments, bus loads, return paths, bias and USB domains. It also rejects routed tracks or zones assigned to named no-connects. It cannot detect every unintended physical connection. Run copper and schematic checks separately and verify an assembled sample. No live faults or environmental tests have been performed.

## Transmit interlock

The independent pad contract and [Nexperia table 3](https://assets.nexperia.com/documents/data-sheet/74HC_HCT123.pdf#page=5) edge simulation exercise both static heartbeat states on release, a 3 ms heartbeat, all 16 request masks, lost edges and asynchronous clear. A constant GPIO does not sustain TX_PERMIT. A high retained through reset followed by a falling edge can produce one window. Hold all requests low until an operator arms the intended channels. See [startup](STARTUP.md) for timing assumptions and failure cases.

## Reversed battery and alternate returns

The input path is J1.1 → F1 → VBAT_FUSED → U13 → VEH_OUT → D12 → VIN_PROTECTED. The [TPS26600 data sheet, §§9.3.3 and 9.3.5](https://www.ti.com/lit/ds/symlink/tps2660.pdf) describes reverse blocking. RTN and its exposed pad must stay separate from GND. D2 is bidirectional and C12 is nonpolar on the fused side. This protects the downstream supply path when J1 is reversed. It cannot disconnect J1.4.

With +16 V accidentally on J1.4 and chassis on J1.1, logger GND rises to **+16 V relative to chassis** if there is no second hard return. A vehicle line at 0 to 16 V then presents −16 to 0 V to the logger. One line at 2.5 V appears at −13.5 V. The shift alone leaves a pair's differential voltage unchanged. A second independent −16 V source relative to chassis can instead put −32 V across a line protector, beyond its standoff.

The 256 cases below combine all connected/disconnected subsets of J2–J5, USB present or absent, JP5 open or closed, JP4 open or closed and an extra chassis bond present or absent. Connected plugs use the intended wire order. In 64 cases USB and JP5 keep the logic and CAN powered. After discharge, U16 should clear both heartbeat stages and disable every transmitter. This truth-table screen assumes valid logic rails and a discharged VEH_OUT. It cannot establish leakage, delays, behavior during a ground shift or survival.

| Highest-priority path with J1 reversed | Cases | Consequence |
| --- | ---: | --- |
| Extra hard return | 128 | Direct positive-to-chassis short through logger ground regardless of USB state. |
| LIN present, JP4 closed, no extra bond | 32 | A low external LIN line can draw current through D1, D9 and R406 even if U13 is off. CAN lines can be connected too. |
| Signal lines present, no external bias path or extra bond | 88 | No dedicated signal-ground wire. Off-state transceiver currents, protection devices and remote nodes still couple the two systems. |
| J2–J5 absent and no extra bond | 8 | U13 should block the reversed input. USB should not complete the return, even while it powers the logger. |

- **USB**. J6 ground contacts and shell are on USB_GND. Two components span USB and logger nets, the [ADuM3160](https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf) for data and the isolated converter U15 for power. This checks logical separation only. Chassis contact between USB and logger GND, for example, defeats the separation. Normal cable reversal uses duplicated D+/D− contacts. Battery on USB contacts, a custom miswired cable or reversed VBUS is outside this protection.
- **USB supply**. JP5 open disconnects Q5 from VBUS. Closing it connects the isolated supply to VIN_PROTECTED through D11. D12 blocks the forward path from this shared rail back to U13 even if the eFuse remains on. The [input screen](INPUT.md) covers stored charge and diode leakage. Test both connection orders, host turn-off and light-load handover with an isolated fixture.
- **LIN**. U8 and JP4 take vehicle power before D12. Check injection via U8 signal pins when the processor is USB powered. Keep GPIO4 and all requests low, GPIO1 high impedance and JP4 open with J1 absent. There is no bench LIN supply from USB.
- **Other returns**. TP1, ESP32 ground and all four bus transceivers share GND. Treat the [external antenna connector](https://datasheet.lcsc.com/datasheet/pdf/91526386e499bed82a740e5aa2bd91c0.pdf?productCode=C49164661) outer conductor, coax and mounting nut as potential GND paths and measure the installed assembly. Isolate mounting hardware, casework and cable shields. A grounded probe can create the same fault. The PCB mounting holes have no assigned net. Test points do not tolerate automotive supply miswiring by design.
- **Absent J1.4**. An alternate return can carry operating current through an unintended cable or mounted part. Floating signal leakage can also shift the reference. No CAN or LIN port has a dedicated return. These ports require an existing shared vehicle reference through J1.4 and have no galvanic isolation from each other.

## Every detachable terminal

J1 has positive and return with two blanks, J2–J4 each have L and H with a blank, and J5 has LIN with a blank. A blank is an empty cavity. Six board NC positions have no intended current path. Never land spare supply wires there. Older harness grounds must be removed. A misplaced ground can still clamp an active line.

- Exhaustive permutations **within each plug** give 5,184 simultaneous assignments, counting identical blanks once. J1 is forward in 432, reversed in 432, and missing at least one power contact in 4,320. Only one assignment matches every labelled lead. Exchanging entire CAN pairs adds six possible channel orders including the correct one. Swapped L/H breaks signaling and attempted transmission can disrupt the network. J3 is Classical CAN only. A reversed J5 lands LIN on NC and leaves the bus disconnected.
- Before allowing for physical keying, 250 single-plug alignments cover all 25 ordered port pairings, both pin orders and every integer pitch offset with at least one overlapping position. Of these, 14 place positive on a signal, 2 place positive on GND and 28 land a signal on J1.1 or J1.4. This deliberately includes alignments the real shells may already block. The [printed keying](../mechanical/README.md) needs a physical fit test.
- Across plugs, **210 ordered power-lead placements** cover every pair of distinct terminals. Each leaves 8,648,640 assignments of seven individually labelled signals and six indistinguishable blanks. That covers 1,816,214,400 wire orders by grouping equivalent power placements, without simulating the circuits. Rows are where the positive wire lands. Columns are where the return lands.

| Positive / return | VBAT_IN | GND | CAN | LIN | NC |
| --- | ---: | ---: | ---: | ---: | ---: |
| VBAT_IN | 0 | 1 | 6 | 1 | 6 |
| GND | 1 | 0 | 6 | 1 | 6 |
| CAN | 6 | 6 | 30 | 6 | 36 |
| LIN | 1 | 1 | 6 | 0 | 6 |
| NC | 6 | 6 | 36 | 6 | 30 |

Only VBAT_IN / GND supplies the correct two contacts. The reverse pair is covered above. Power on a signal bypasses F1 and U13. A return on a signal can short the remote driver. A signal on J1.4 can carry board return current or be grounded through a second bond. A signal on J1.1 sees the input capacitance, protection and possible startup load. Even with both power leads correct, displaced signal wires can join unrelated networks through remote wiring or transmit onto the wrong bus. No claim is made for shorts between strands, multiple wires per contact or an arbitrary external source impedance.

## Applied signal faults

These stress comparisons use **logger GND** as zero. A 0 V test point is a forced low, distinct from an open lead. Sweeping −16, 0 and +16 V independently on all seven lines and both JP4 states gives 4,374 combinations. In 2,316 at least one CAN pair exceeds its differential limit. The rest still require current, temperature and external-node checks.

| Fault | Static result and residual risk |
| --- | --- |
| Either CAN line at +16 or −16 V, mate at 0 V | 16 V differential. Below the TJA1051 absolute voltage limits. No local 120 Ω resistor or termination jumper is present. A remote 120 Ω termination with 16 V across it would dissipate 2.13 W. |
| Both CAN lines at the same ±16 V | Zero differential but displaced common mode. Neither valid signaling nor continuous fault survival follows. |
| CAN pair at opposite +16 and −16 V | **32 V differential exceeds the 27 V limit.** Both line-to-ground voltages can remain below protector standoff. |
| LIN at +16 V | Below U8's positive pin limit. Driver contention during dominant transmission can still dissipate substantial heat. The external bias diode blocks the reverse path toward a lower protected supply except for leakage. |
| LIN at −16 V | Outside normal operation, inside the pin stress rating. With bias enabled see the branch below. U8 and the protector remain attached with JP4 open. |

The [TJA1051, Tables 5 and 7](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf) specifies ±58 V per line and ±27 V between lines as limiting values. The dominant short-circuit current test starts at −15 V, so it does not characterize −16 V. The unpowered leakage test at both lines +5 V does not establish negative-fault leakage. The [TLIN1029A-Q1, §§7.1, 7.5–7.6](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf) lists ±45 V LIN stress, 0 to 36 V recommended bus input and up to 200 mA in its specified 18 V dominant current-limit test. Do not extrapolate that test to continuous operation. The [CAN and LIN gates](STARTUP.md) reduce startup contention. They cannot protect against miswiring during transmission. [PESD2CANFD24V-T](https://assets.nexperia.com/documents/data-sheet/PESD2CANFD24V-T.pdf) is a 24 V standoff transient protector. No sustained fault energy dissipation is credited to it.

### LIN bias and heat

**JP4 open** breaks the external pull-up path. U8 retains its internal pull-up in normal and standby modes. **JP4 closed** connects VEH_OUT → [D9](https://assets.nexperia.com/documents/data-sheet/BAV70.pdf) → R406 → LIN. R406 is specified as 1k 1% 2W 2512. The numbers below bound only resistor current and heat with 990 Ω minimum, zero forward drop and fixed endpoint voltages. They exclude the on-chip driver, source transients and any stored charge.

| Assumption | External bias branch when closed |
| --- | --- |
| +16 V rail and +16 V LIN | No forward voltage available |
| +16 V rail and grounded LIN | 16.16 mA, 0.259 W |
| +16 V rail and −16 V LIN, independent sources | 32.32 mA, 1.034 W |
| Reversed J1, logger ground at +16 V relative to grounded LIN, discharged rail | Up to 16.16 mA, 0.259 W through the [D1](https://www.vishay.com/docs/88751/ss32.pdf) ground-to-rail clamp and D9 |

The opposing-source case needs more than 1 W of **derated** capability at the actual pad temperature. Verify exact fitted rating, copper area and temperature rise. Hot plugging, stored rail energy and arbitrary chained faults can exceed these assumptions. The reversed-battery bias path can disturb another node even if R406 survives.

### Remaining validation

Keep the card out during power-fault tests. A falling VEH_OK inhibits transmission and requests a stop. There is no guaranteed write time after power loss.

Inspect the assembled insulation and connector polarity with every harness disconnected. Check continuity to chassis, antenna, mounting hardware and USB shell with the enclosure closed. Use isolated, current-limited dummy loads and instrumentation for subsequent bench characterization. Verify startup and off-state leakage, source fuse coordination, transceiver and resistor temperatures, alternate returns, repeat mating and recovery. Never perform fault injection on a vehicle, a host computer or a connected network. Exclude combinations beyond device limits from powered tests.
