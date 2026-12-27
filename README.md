# ESP32-S3 CAN FD and LIN logger · Rev G

A 92 × 64 mm four-layer prototype for simultaneous logging and controlled transmission on two CAN FD channels, one Classical CAN channel and one LIN bus. Storage is one-bit microSD. USB-C provides isolated full-speed data and can power the board by itself. The circuit isolates the laptop from vehicle power.

**Review before ordering.** The [Rev G validation report](review/rev-g-validation/README.md) identifies a possible USB feed to the vehicle input after J1 is disconnected, USB current limits and assembly temperature questions. The predicted 8.7 V is at J1. The laptop port has no identified sustained vehicle-power path. Both directions need bench tests.

**Do not use Rev E firmware or wire the connectors from a Rev E drawing.** The old CAN listen setting now enables all three transmitters. The extra bus returns are gone. This revision has passed offline checks only. This repository contains hardware and design tools. No firmware or measured road performance is included.

[Schematic PDF](review/schematic.pdf) · [Interactive schematic file](review/schematic.html) · [Download the project ZIP](https://github.com/MrBlahhhh/can-fd-lin-logger/archive/refs/heads/main.zip) · [KiCad project](bus-logger.kicad_pro) · [BOM](review/bom.csv) · [Plug and harness guide](HARNESS.md) · [Top view](review/top.png) · [Original Ryan shield on back](review/back.png)

For the interactive view, extract the ZIP and open `review/schematic.html` in a browser. Select a block to trace its circuit. The [A3 PDF](review/schematic.pdf) has the same clickable overview on page 1. Sheets 01–05 cover the input, rails, reset, USB and microSD. Sheets 06–09 each follow one bus from its ESP32 pins to its harness plug. Sheet 10 is the USB supply. Repeated U3, U9 and U11 symbols identify different pins of the same physical part.

![Rev G board viewed from the five removable harness connections](review/hero.png)

## What changed

- **USB powers the logger.** Q5 soft-starts VBUS into U15, an isolated 5 V to 9 V converter, and D11 feeds that into the protected rail. A nominal 12 V vehicle supply normally carries the load. U15's transformer and D11 isolate VBUS from vehicle power. U13 may stay on at light reverse current when the vehicle supply is removed. The two grounds stay separate.
- **USB alone is limited to 3 W.** Logging draws about 0.43 A from the port. Wi-Fi, CAN transmit and heavy card writes together exceed the limit, so firmware must hold them back. See the [USB load table](review/THERMAL.md#running-from-usb-alone).
- J1.4 is the only intended vehicle return. CAN and LIN have no ground wire at the logger plugs. The ADuM3160 keeps the USB host and its shield off the logger ground. [Fault analysis](review/FAULTS.md) covers remaining risks, including a second chassis connection.
- Each CAN transmit enable now has an inverting MOSFET and a gate pulldown. Power-up low pulses on GPIO12–14 keep the TJA1051 silent. LIN needs separate wake and transmit commands. The [startup review](review/STARTUP.md) covers boot straps, memory pins, reset and retained states.
- A DOIT ESPS3-32E-N16R8 module retains 16 MB flash, 8 MB PSRAM and an external antenna connector. Confirm the exact memory interface and 3.3 V GPIO47/48 domain on samples. The footprint and render use the WROOM-1U land pattern and visual proxy. Order the exact BOM code.
- Two EVISUN switching modules supply 5 V and 3.3 V. U2 is 17.5 mm tall. USB moved toward the upper right, next to RESET and BOOT. Recheck enclosure openings.
- D+/D− match independently on both sides of the isolator. The SD clock and command pins exchanged places for direct top-layer routing. [Verification](review/VALIDATION.md) gives actual lengths, measurement conventions and remaining tests.

## Ports

Read the [harness drawing and pin order](HARNESS.md) before wiring. With the parts up and the detachable headers facing you, pin 1 is on the left. Leave all NC positions empty.

| Port | Connection in pin order | Function |
|---|---|---|
| J1 | +12 V · NC · NC · negative | Switched, fused and surge-suppressed accessory feed |
| J2 | L · H · NC | Classical CAN or CAN FD via SPI A, U9 and U5 |
| J3 | L · H · NC | **Classical CAN only** via ESP32-S3 TWAI and U6 |
| J4 | L · H · NC | Classical CAN or CAN FD via SPI B, U11 and U7 |
| J5 | LIN · NC | TLIN1029A-Q1 with UART echo |
| J6 | USB-C | Full-speed device data and isolated power for the logger, 3 W maximum |
| J7 | microSD | One-bit SDMMC with card detect |

Use the same negative reference for the accessory feed and the vehicle networks. Keep antenna hardware, microSD shell, test equipment and enclosure from creating extra returns. The bus transceivers share logger ground. The USB boundary provides functional isolation only. There is no mains insulation rating.

The five KEFA 3.50 mm spring plugs stay wired for removal. The three CAN plugs still interchange without the optional [keyed guide](mechanical/README.md). Nominal gaps using the wider header model are 5.25, 4.60, 4.60 and 1.55 mm. Measure the actual housings and test the guide coupon before depending on its fit.

Keep JP4 open on existing LIN networks. It adds a diode and 1 kΩ, 2 W bias resistor only for a bench commander. CAN termination is external. Removing the three onboard loads eliminates a fault path that would dissipate over 2 W per 120 Ω resistor at 16 V. Add termination only at actual cable ends.

## Electrical limits

The intended environment is a dry, ventilated vehicle cabin with a suppressed 9–16 V accessory supply. F1, a bidirectional TVS, the [TPS26600](https://www.ti.com/lit/ds/symlink/tps2660.pdf) and output clamps address input faults. Preserve the separate EF_RTN copper. A reversed J1 with an additional hard ground can still short around both F1 and U13. Use a fuse at the source. Read [input screening](review/INPUT.md) and [load and heat screening](review/THERMAL.md). The [routed copper model](review/THERMAL-AUDIT.md) predicts a PCB hot spot of 46–50 °C logging and 83–91 °C under sustained stress in 25 °C air with the modeled cooling. The [electromagnetic screen](review/EMI.md) covers selected traces with idealized loads. Neither hot-cabin performance nor automotive EMC or surge survival has been qualified.

- U9 and U11 are [MCP2518FD](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/External-CAN-FD-Controller-with-SPI-Interface-DS20006027B.pdf) CAN FD controllers in SOIC-14, each with its own SPI bus, 40 MHz crystal and interrupt. They run on 3.3 V. The crystals are 12 pF parts. Rev D fitted 18 pF crystals with the same 18 pF capacitors, which loads them at about 12 to 13 pF and pulls the frequency high.
- U5, U6 and U7 are all [NXP TJA1051T/3/1J](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=4) transceivers. Pin 3 is 5 V and pin 5 is the 3.3 V logic supply, so the /3 version is required. U6 connects straight to the ESP32 TWAI pins, which limits J3 to Classical CAN whatever the transceiver can do.

The on-wire rate comes from each network. Independent SPI buses avoid CAN-controller sharing, but SD stalls, radio use and interrupt latency still affect capture. For a MINI, J2 and J4 are the candidate powertrain taps and J3 can serve a dedicated Classical CAN node. Check network type and bit rate on each vehicle. Keep J3 off networks with FD frames.

## Firmware interface

Numbers are GPIOs. The [manifest](design.json) gives module pad numbers. CS and interrupt lines are active low. TX enables are active high.

| Circuit | GPIO |
|---|---|
| SPI A | SCK 38, MOSI 17, MISO 39 |
| CAN 1 | CS 47, interrupt 21, TX enable 12 |
| CAN 2 | TWAI TX 40, RX 41, TX enable 13 |
| SPI B | SCK 16, MOSI 15, MISO 7 via 220 Ω |
| CAN 3 | CS 48, interrupt 42, TX enable 14 |
| LIN | RX 6, TX 1, wake 4, TX enable 2 |
| SDMMC | CLK 10 via 33 Ω, CMD 11, DAT0 9, detect 8 |
| USB and status | D− 19, D+ 20, active-low log LED 5, BOOT 0 |

Preload GPIO2, 4 and 12–14 low and both CS outputs high before enabling outputs. Keep pad JTAG disabled and leave memory pins untouched. Start CAN in listen-only mode. For LIN, establish UART idle high, keep GPIO2 low, then raise GPIO4 for receive. Assert only the requested TX enable after checking that controller's settings and recessive output. Clear enables before reconfiguration or reset. Never retain a transmit enable across sleep. The circuit cannot force a GPIO actively held high to release. Test every reset path.

There is no VBUS sensing, so firmware can't tell which supply is live. U14 PIN is tied to the local 3.3 V rail. A hardware reset may require unplugging and reconnecting USB to re-enumerate. Follow the [ROM download and startup checks](review/STARTUP.md) before connecting a vehicle.

## Assembly and review

Start with [full Economic assembly](release/Rev-G/rev-g-full.zip), including U3 and the through-hole components. These are **quote files**, pending JLCPCB review of eligibility, soldering, apertures, fit, rotation and parts. The [cost model](review/COST.md) includes 2, 3, 5 and 10 board batches, alternate plugs and hand installation. See [alternate parts](review/ALTERNATIVES.md) for tradeoffs. No order has been placed.

## Reproduce the checks

Run these commands from the repository root on Linux. The project was checked with Python 3.11 and KiCad 10.0.8 with the standard footprint libraries. The scripts expect `kicad-cli` and `kicad-python` on PATH. The latter is a launcher for a Python interpreter that can import KiCad’s `pcbnew` module, with `KICAD10_FOOTPRINT_DIR` set to the directory containing the standard `.pretty` libraries. The load estimates also need NumPy.

The first command checks the saved project and refreshes the BOM. The second creates a temporary build and compares the new routing against the saved PCB. It preserves edits to the project.

```bash
bash gen/check.sh
bash gen/rebuild.sh
```

Expect zero ERC/DRC violations and the message confirming 1,012 segments and vias. For a new layout, edit [gen/design.py](gen/design.py) and [gen/board.py](gen/board.py) and run `bash gen/rebuild.sh reroute`. That optional command uses Xvfb, Java 17 and Freerouting 1.9.0 and can produce different copper. Review the result before replacing any saved files. Set `JAVA` and `ROUTER` to the Java executable and Freerouting JAR paths for a new route.

### Schematic drawings

Keep the [KiCad electrical source](bus-logger.kicad_sch) for netlist export, ERC and PCB parity. Publish the function drawings in [HTML](review/schematic.html) and [PDF](review/schematic.pdf). Draw the actual circuit with its wires, pin numbers, values and jumpers on a sheet for each function. Update [power](gen/power_sheets.py), [host](gen/host_sheets.py) and [bus](gen/bus_sheets.py) locations by hand when changing a circuit.

From this directory, run the following commands with Python 3.10+, KiCad CLI, Node.js, Playwright, Chrome or Chromium and Poppler’s `pdfinfo` installed. Install Playwright locally with `npm install --no-save --package-lock=false playwright` if necessary. Set `CHROME_BIN` to use a different Chromium executable.

```bash
python3 -B gen/sheets.py
node gen/proof_sheets.cjs --screenshots
```

The first command writes the offline HTML and checks all 127 parts, 417 pins and 82 named nets against a fresh KiCad export. The second checks the drawings for clipping and text collisions, tests navigation and phone scrolling, and writes eleven linked A3 pages. Inspect the proofs under `.build/sheets/` and the printed PDF after edits. To check the saved HTML independently, run `python3 -B gen/check_sheets.py`.

### Views and engineering checks

Run these from the project directory. For the [impedance study](review/IMPEDANCE.md) use Python with NumPy and SciPy. The pricing script checks the frozen inventory snapshot. Live stock must be refreshed for an order.

```bash
python3 mechanical/keying.py --check-only
python3 -B gen/input_screen.py
OPENBLAS_NUM_THREADS=1 python3 -B gen/load_screen.py
python3 -B gen/cost.py
OPENBLAS_NUM_THREADS=1 python3 -B gen/impedance.py
kicad-python gen/quote.py
python3 -B gen/render.py review
```

The quote generator puts both archives in `.build`. The optional self-fit version omits all U3 paste and placement. Keep the Gerbers with their matching BOM and position file. The mask color and models are illustrative. The switches, ESP module and headers are visual proxies. U1, U2 and U15 use custom case envelopes. The four edge footprints derive from the [KiCad footprint library](https://gitlab.com/kicad/libraries/kicad-footprints) under the [KiCad library license](https://www.kicad.org/libraries/license/). They trim edge silkscreen and use 1.4 mm header holes.
