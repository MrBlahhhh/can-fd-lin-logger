# ESP32-S3 CAN FD and LIN logger · Rev E

**Hardware prototype.** This repository contains the routed KiCad project, circuit drawings, parts list and offline design checks. Firmware and physical validation are still pending.

**Use the outer two CAN sockets for CAN FD. The middle socket is Classical CAN only.** All three CAN ports and LIN support transmit and receive with hardware control that keeps every transmitter off at reset. The logger includes microSD, USB-C data and an ESP32-S3 with Wi-Fi and BLE.

Rev E is a cost and sourcing re-spin of Rev D. It replaces every part JLCPCB had run out of and cuts the parts bill for three boards from $172 to $72. The outline, mounting holes, harness pinout and shield are unchanged. **The CAN transmit controls changed polarity, and U2 is now 17.5 mm tall.** The F56 and Bronco installations still require bench and vehicle tests.

[Schematic PDF](review/schematic.pdf) · [Interactive schematic file](review/schematic.html) · [Download the project ZIP](https://github.com/MrBlahhhh/can-fd-lin-logger/archive/refs/heads/main.zip) · [KiCad project](bus-logger.kicad_pro) · [BOM](review/bom.csv) · [Plug and harness guide](HARNESS.md) · [Top view](review/top.png) · [Original Ryan shield on back](review/back.png)

For the interactive view, extract the ZIP and open `review/schematic.html` in a browser. Select a block to trace its circuit. The [A3 PDF](review/schematic.pdf) has the same clickable overview on page 1. Sheets 01–05 cover the input, rails, reset, USB and microSD. Sheets 06–09 each follow one bus from its ESP32 pins to its harness plug. Repeated U3, U9 and U11 symbols identify different pins of the same physical part.

![Rev E board viewed from the five removable harness connections](review/hero.png)

The five headers take removable KEFA KF2EDGK plugs, 3.50 mm pitch, with push-in or screw terminals. The plugs stay wired when pulled, so the board comes out and the harness stays put. The older 5.08 mm plugs will not fit. Provide cable strain relief and remove power before swapping plugs. Measured gaps between adjacent header bodies in CAD are 5.25, 4.60, 4.60 and 1.55 mm. Check access especially between CAN 3 and LIN with actual plugs and the case fitted.

[Input and transient review](review/INPUT.md) · [Cost and U3 options](review/COST.md) · [Checks before building](review/VALIDATION.md)

## Ports

| Connector | Use | Board configuration |
|---|---|---|
| J1 | Fused, switched 12 V input | Four positions, supply and ground at opposite ends. Leave the two middle contacts empty. |
| J2 | FD 1 | Classical CAN or CAN FD via U9 and U5 on SPI A. JP1 connects a 120 Ω termination when fitted. |
| J3 | CAN 2 | **Classical CAN only** via ESP32-S3 TWAI and U6. JP2 controls its own 120 Ω termination. |
| J4 | FD 3 | Classical CAN or CAN FD via U11 and U7 on SPI B. JP3 controls its own 120 Ω termination. |
| J5 | LIN | Bidirectional with UART echo. JP4 enables the 1 kΩ and series diode for a bench commander. |
| J6 | USB-C | Native ESP32-S3 USB data and VBUS sensing. Supply the board through J1. |
| J7 | microSD | One-bit SDMMC with card detection. |

Leave JP1–JP4 open for an initial passive capture on existing vehicle networks. Terminate CAN only where an endpoint requires it. Fit JP4 only on a LIN segment where this board is the sole commander and supplies the pull-up. The [TLIN1029A-Q1 data sheet](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf) describes the built-in responder bias and the extra commander circuit. LIN reception and transmission also require correct UART timing, break generation and protocol handling in firmware.

All ports and USB share ground. There is no galvanic isolation or automatic bus forwarding. CAN plugs interchange, so mark both ends of the harness. The wider power housing reduces mix-ups. Verify indexing, polarity and connector clearance unpowered.

## Electrical design

- U9 and U11 are [MCP2518FD](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/External-CAN-FD-Controller-with-SPI-Interface-DS20006027B.pdf) CAN FD controllers in SOIC-14, each with its own SPI bus, 40 MHz crystal and interrupt. They run on 3.3 V. The crystals are 12 pF parts. Rev D fitted 18 pF crystals with the same 18 pF capacitors, which loads them at about 12 to 13 pF and pulls the frequency high.
- U5, U6 and U7 are all [NXP TJA1051T/3/1J](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=4) transceivers. Pin 3 is 5 V and pin 5 is the 3.3 V logic supply, so the /3 version is required. U6 connects straight to the ESP32 TWAI pins, which limits J3 to Classical CAN whatever the transceiver can do.
- Pin 8 of each transceiver is its silent input. A 10 kΩ pull-up holds it high, so all three CAN ports power up receive-only. The chip's own pull is **down**, toward transmitting, so don't leave those resistors out. Firmware drives the line low to transmit.
- LIN has no silent mode. Q1 sits in series with TXD and only conducts when GPIO2 is high. R404 holds TXD recessive the rest of the time, and LIN keeps receiving.
- Check all four controls through boot, reset and supply ramps on a scope. A pull resistor can't override a GPIO that's actively driven.
- [CAN protection](https://assets.nexperia.com/documents/data-sheet/PESD2CANFD24V-T.pdf) is inline at the headers, and D8 uses one half of the same part on LIN. U4 clamps the USB data lines with two channels each. All CAN pairs, USB data and crystal connections run on the top layer. Inner layers carry ground and 3.3 V.
- The protected input has a 2 A slow fuse, a 36 V bidirectional TVS, a [TPS26600 eFuse](https://www.ti.com/lit/ds/symlink/tps2660.pdf), and D1/D10 output clamps. Its local RTN island must stay separate from ground. TP1–TP4 are ground, protected input, 5 V and 3.3 V. U2 is a 2 A 3.3 V module, U1 supplies 1 A at 5 V. U2 stands 17.5 mm off the board, so check the enclosure. Simultaneous demand is limited by the input circuit.
- Use a fused, surge-suppressed 12 V accessory feed, 9–16 V for normal operation. Supply interruption during cranking or overvoltage can reset the logger. No unsuppressed load dump qualification. Use a dry, ventilated enclosure. The [N16R8 module](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf) needs an external antenna for radio use. Treat 65 °C ambient as the limit unless PSRAM ECC is configured and verified. See [thermal assumptions](review/THERMAL.md).
- GPIO18 is unused. CS3 and IRQ3 are on GPIO48 and GPIO42. A-MOSI moved to GPIO17. R23 isolates bus B MISO from the ESP32 at startup. R24 provides source damping on SD clock. Both status LEDs are now green.

## Controller choice and capture speed

Rev E uses **ESP32-S3-WROOM-1U-N16R8**, with 16 MB flash, 8 MB octal PSRAM and an external antenna socket. Keep DMA buffers in supported memory and use PSRAM for queued records after validating the firmware. The [16 MB PSRAM variant uses 1.8 V on GPIO47/48](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=12). The pull-ups and CAN chip selects here are 3.3 V. Do not substitute N16R16VA.

Each external CAN FD controller has a separate SPI bus, interrupt and clock. The [S3 TWAI peripheral](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/peripherals/twai.html) handles CAN 2 without SPI. This removes shared SPI access between the CAN controllers. The network sets the on-wire bitrate. CPU scheduling, buffer depth, SD write stalls and radio use still affect sustained capture. No throughput or latency has been measured.

For the MINI, suggested assignments are J2 for the existing PT-CAN tap, J4 for the second powertrain tap and J3 for the 500 kbit/s Classical CAN pressure node. Verify the second tap and bitrates on each vehicle. Use J2 or J4 for any network with unknown frame format. Do not put J3 on a bus carrying FD frames.

## Firmware interface

Numbers below are ESP32-S3 GPIOs. The [design manifest](design.json) also gives the module pad numbers. The CAN silent lines are active high: high listens, low lets the port transmit. The LIN enable is active high. Chip selects and interrupt lines are active low.

| Circuit | GPIO |
|---|---|
| SPI A, CAN 1 only | SCK 38, MOSI 17, MISO 39 |
| CAN 1 | CS 47, interrupt 21, silent 12 |
| CAN 2, native TWAI | TX 40, RX 41, silent 13 |
| SPI B, CAN 3 | SCK 16, MOSI 15, MISO 7 |
| CAN 3 | CS 48, interrupt 42, silent 14 |
| LIN | RX 6, TX 1, TX enable 2 |
| SDMMC | CLK 11, CMD 10, DAT0 9, detect 8 |
| USB and status | D− 19, D+ 20, VBUS sense 4, active-low log LED 5, BOOT 0 |

**Rev D firmware would transmit when it meant to be silent.** GPIO12, 13 and 14 were active-high enables there and are active-high silent lines here. Rev C pin assignments are incompatible too. GPIO40 and GPIO41 previously carried CS2 and IRQ2. Keep pad JTAG off these signals. Use the USB debug interface when applicable.

Drive GPIO12, 13 and 14 high, GPIO2 low and both chip selects high before anything else. Start CAN controllers in listen-only mode. For active operation, configure and verify the target port, ensure its driver is recessive, then take only that port's silent line low. Raise it again on stop, reconfiguration and faults. Silent mode blocks ACKs as well as data. Remove pending requests before re-enabling. A hardware transmit path alone does not implement diagnostics.

Follow [Microchip's SPI errata](https://www.microchip.com/en-us/product/mcp2518fd). Start slowly. At a 40 MHz system clock keep SPI at or below 16 MHz for the first qualification runs. Use a different general-purpose SPI host for each MCP2518FD. Measure FIFO overflow, per-bus drops, timestamp skew and SD stalls under simultaneous traffic before claiming a sustained capture rate. Preserve port, direction, frame format, time and payload in each event. Align the MCP timestamps to the logger clock and characterize the software timestamp delay for TWAI separately.

## Verification and limits

[Rev E checks](review/VALIDATION.md) cover the part changes, layout, calculation assumptions and open bench tests.

The checked board passed KiCad 10.0.8 ERC and DRC, both saved and refilled zones, with zero reported violations, unconnected pads or schematic parity issues. The independent [board checks](gen/verify.py) covered 112 references and 367 pin assignments including four test pads, port ordering, transmit controls, bypass returns and CAN/USB layer use. The saved routing session reproduced all 885 segments and vias. The component list uses exact parts or electrical specifications. It includes the cable plugs and excludes the external antenna, cable assembly, card and optional shunts.

No board has been ordered or tested. No logger firmware, vehicle writes or app changes are included. Before a vehicle trial, check component packages and fit, current draw, logic levels and silent startup on a current-limited bench supply. Test each port with a known peer. Verify bidirectional Classical CAN traffic on all three ports, FD traffic on J2 and J4, independent TX disable, LIN responder and commander modes, and no unintended traffic on the other ports. Exercise USB insertion/removal, card stalls, resets and concurrent traffic with an independent reference logger.

## Reproduce the checks

Run these commands from the repository root on Linux. The project was checked with Python 3.11 and KiCad 10.0.8 with the standard footprint libraries. The scripts expect `kicad-cli` and `kicad-python` on PATH. The latter is a launcher for a Python interpreter that can import KiCad’s `pcbnew` module, with `KICAD10_FOOTPRINT_DIR` set to the directory containing the standard `.pretty` libraries. The load estimates also need NumPy.

The first command checks the saved project and refreshes the BOM. The second creates a temporary build and compares the new routing against the saved PCB. It preserves edits to the project.

```bash
bash gen/check.sh
bash gen/rebuild.sh
```

Expect zero ERC/DRC violations and the message confirming 885 segments and vias. For a new layout, edit [gen/design.py](gen/design.py) and [gen/board.py](gen/board.py) and run `bash gen/rebuild.sh reroute`. That optional command uses Xvfb, Java 17 and Freerouting 1.9.0 and can produce different copper. Review the result before replacing any saved files. Set `JAVA` and `ROUTER` to the Java executable and Freerouting JAR paths for a new route.

### Schematic drawings

Keep the [KiCad electrical source](bus-logger.kicad_sch) for netlist export, ERC and PCB parity. Publish the function drawings in [HTML](review/schematic.html) and [PDF](review/schematic.pdf). Draw the actual circuit with its wires, pin numbers, values and jumpers on a sheet for each function. Update [power](gen/power_sheets.py), [host](gen/host_sheets.py) and [bus](gen/bus_sheets.py) locations by hand when changing a circuit.

From this directory, run the following commands with Python 3.10+, KiCad CLI, Node.js, Playwright, Chrome or Chromium and Poppler’s `pdfinfo` installed. Install Playwright locally with `npm install --no-save --package-lock=false playwright` if necessary. Set `CHROME_BIN` to use a different Chromium executable.

```bash
python3 -B gen/sheets.py
node gen/proof_sheets.cjs --screenshots
```

The first command writes the offline HTML and checks all 112 parts, 367 pins and 73 named nets against a fresh KiCad export. The second checks the drawings for clipping and text collisions, tests navigation and phone scrolling, and writes ten linked A3 pages. Inspect the proofs under `.build/sheets/` and the printed PDF after edits. To check the saved HTML independently, run `python3 -B gen/check_sheets.py`.

### Board views and estimates

Run `python3 -B gen/render.py review` to regenerate the three views. This downloads only the listed, hash-checked component models. The mask color is illustrative, the button, U2 and header models are stand-ins for the parts actually specified and model dimensions must be checked against manufacturer drawings. The four edge footprints derive from the [KiCad footprint library](https://gitlab.com/kicad/libraries/kicad-footprints) under the [KiCad library license](https://www.kicad.org/libraries/license/). They trim the silkscreen for the outline and pin labels. The connector variants also have 1.4 mm holes so either KEFA or Phoenix pins fit. See [assembly checks](review/COST.md).

Reproduce the input, heat and three-board quote options with the following commands.

```bash
python3 -B gen/input_screen.py
OPENBLAS_NUM_THREADS=1 python3 -B gen/load_screen.py
kicad-python gen/quote.py
```

Use [the cost and hand-assembly guide](review/COST.md) to review the two archives in `.build`. Both use the same PCB. The self-fit set omits U3 from factory placement and paste. Check sourcing and factory stencil processing before approving manufacture.
