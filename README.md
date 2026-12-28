# ESP32-S3 CAN FD and LIN logger · Rev I

A 92 × 80 mm, four-layer prototype for live capture on **two independent CAN FD buses, one Classical CAN bus and one LIN line**. The intended installation uses switched accessory power and an isolated USB data link to a host. The host saves the recording. **J7 is fitted for optional microSD recording.** Live USB capture works in the design with the socket empty. The board is 16 mm deeper than Rev H to fit the socket and protection circuits. The harness edge and its mounting pattern are unchanged.

For optional recording, use stable J1 power, a tested card and a controlled stop before switching off. D4 indicates card presence after boot. It cannot indicate that data is safe. The [storage helpers](firmware/README.md) can detect damaged sectors. Sudden key-off can still lose data or corrupt a filesystem.

**Quote and bench review only.** No hardware has been tested. The [firmware folder](firmware/README.md) contains tested C++ helpers. An ESP32 application, live transport and host integration are still needed. Use Rev I pin assignments and startup logic exclusively.

[KiCad project](bus-logger.kicad_pro) · [Schematic PDF](review/schematic.pdf) · [Interactive schematic](review/schematic.html) · [BOM](review/bom.csv) · [Harness](HARNESS.md) · [Verification](review/VALIDATION.md) · [Top](review/top.png) · [Ryan shield on back](review/back.png) · [Project ZIP](https://github.com/MrBlahhhh/can-fd-lin-logger/archive/refs/heads/main.zip)

![Rev I from the removable harness side](review/hero.png)

## Power and transmission

- **In the vehicle**, use a switched, fused, surge-suppressed 9–16 V accessory feed at J1. Leave **JP4 BIAS and JP5 BENCH open**. J6 carries isolated full-speed USB data. A laptop connected this way cannot keep the logger powered at key-off.
- **For USB-only bench power**, disconnect both supplies before fitting JP5. Use a dedicated, continuously powered 5 V bench source with suitable current capability. U15 remains a 3 W isolated converter. The [model](review/THERMAL.md#running-from-usb-alone) estimates 356 mA from 5 V at the light load and an overload at the RF peak. Leave J7 empty and the radio off on USB-only power. There is no host current negotiation or suspend control. Remove the shunt with power off before using a normal USB data port.
- **Source isolation** uses U14 for data and U15 for power. D11 and the series rectifier D12 feed the common converter rail from opposite sources. D12 blocks the sustained path back through a conducting U13 identified in the [Rev G review](review/rev-g-validation/README.md). The LIN supply and optional bias now take power upstream of D12. Charge, leakage and partial-power paths still require [measurement](review/INPUT.md).
- **Transmit permission** needs a valid vehicle and 3.3 V rails, released physical reset, a changing software heartbeat and a request for the particular port. A stuck heartbeat times out. U16–U18 and U21 do not check the bit rate, authorize traffic or detect every software fault. See the [startup sequence and limits](review/STARTUP.md). USB alone is for bench work with transmission inhibited and LIN unpowered.

## Ports

With components up and the removable plugs facing you, pin 1 is on the left. Leave all NC contacts empty. Rev F through H harnesses retain the same J1–J5 pinout. Review [plug orientation and wiring](HARNESS.md) before connecting power.

| Port | Connection in pin order | Use |
|---|---|---|
| J1 | +12 V · NC · NC · negative | J1.4 is the only intended vehicle return |
| J2 | L · H · NC | Classical or FD via U9 and U5 on SPI A |
| J3 | L · H · NC | Classical only via ESP32 TWAI and U6 |
| J4 | L · H · NC | Classical or FD via U11 and U7 on SPI B |
| J5 | LIN · NC | TLIN1029A-Q1 with UART echo |
| J6 | USB-C | Isolated data, selectable bench supply |
| J7 | Push-push microSD | Optional 1-bit SDMMC on J1 power |

For MINI powertrain capture use J2 and J4 for the two network taps. Verify bus type and timing at each tap. Keep J3 off FD networks. For a dedicated two-node pressure link on J3 the sensor needs an ACK. Explicitly select the pressure profile, match the node's bitrate, use normal TWAI and leave its transmit queue empty. Keep vehicle taps silent. For a LIN tap such as a wiper control, leave JP4 open and enable reception only. JP4 adds a diode and 1 kΩ pull-up for a bench commander.

CAN termination is external. The 3.50 mm CAN connectors can interchange unless the [keyed guide](mechanical/README.md) is fitted. The nominal header body gaps are 5.25, 4.60, 4.60 and 1.55 mm. Check actual plugs, case openings, the U.FL exit and the 17.5 mm U2 height.

Use a dry, ventilated cabin and a common negative reference for the vehicle buses. Insulate USB, mounting hardware and antenna hardware from alternate returns. Reversing J1 with an extra chassis bond can bypass F1 and U13. Preserve the separate EF_RTN copper. The USB barrier provides functional isolation only. Review [wiring faults](review/FAULTS.md), [temperature and voltage loss](review/THERMAL-AUDIT.md) and [RF screening](review/EMI.md) before bench work. Surge, EMC and hot-cabin performance are unqualified.

## Firmware interface

Numbers below are ESP32-S3 GPIOs. See [design.json](design.json) for DOIT ESPS3-32E-N16R8 module pads. GPIO47/48 and the reserved memory pins are unused. **Both select requests are active high.** U19 inverts them to active-low controller CS pins. IRQ signals are active low.

| Circuit | GPIO |
|---|---|
| SPI A and CAN 1 | SCK 38, MOSI 17, MISO 39, CS request 8, IRQ 21, TX request 12 |
| CAN 2 | TWAI TX 40, RX 41, TX request 13 |
| SPI B and CAN 3 | SCK 16, MOSI 18, MISO 7 via 220 Ω, CS request 15, IRQ 42, TX request 14 |
| LIN | RX 6, TX 1, wake 4, TX request 2 |
| Interlock | Heartbeat 5, VEH_OK monitor 44 input without pulls |
| USB and status | D− 19, D+ 20, BOOT 0, card LED wired to switch |
| microSD | DAT0 9, CLK 10, CMD 11, detect 43 active low after ROM boot |

Each MCP2518FD has a dedicated 40 MHz CMOS oscillator, SPI bus and interrupt. Limit SPI to 16 MHz. Leave the UART0 console disabled. GPIO43 and GPIO44 become inputs after boot. Follow the [controller errata, timestamp and loss accounting notes](firmware/README.md). Keep pad JTAG disabled. During reset U14 can remain attached to the host. Reconnect USB after boot if enumeration fails.

## Assembly and review

The [Rev I packages](release/Rev-I/README.md) are for quotation. Start with full Standard assembly, including J7 and post-reflow insertion of C15. Three boards plus spring plugs are estimated at **$255.32 total**, before panel tooling, shipping, tax and accessories. Fitting U3 yourself saves an estimated $1.58 over three. See the [batch estimates](review/COST.md) and [sourcing audit](review/ALTERNATIVES.md).

**Quote and CAM check before release.** Primary datasheets clear the 40 MHz oscillator tolerance and the JLCPCB Standard PCBA reflow window (240–245 °C peak, ≤ 250 °C max; Economic PCBA runs over the U3 and J7 limits). Confirm CAM via treatment, panel rails, fiducials, orientations and live stock in the quote, and bench-check the 3.3 V rail and OSC1 duty cycle at bring-up. The supervisors now release on any in-spec 3.3 V rail. See [verification and open items](review/VALIDATION.md).

Open the [offline HTML](review/schematic.html) from an extracted checkout or use the linked 13-page [A3 PDF](review/schematic.pdf). The overview links to twelve circuit drawings. Repeated symbols show different pins on the same device.

## Reproduce the checks

Run these commands from the repository root on Linux. The project was checked with Python 3.11 and KiCad 10.0.8 with the standard footprint libraries. The scripts expect `kicad-cli` and `kicad-python` on PATH. The latter is a launcher for a Python interpreter that can import KiCad’s `pcbnew` module, with `KICAD10_FOOTPRINT_DIR` set to the directory containing the standard `.pretty` libraries. The load estimates also need NumPy.

The first command checks the saved project and refreshes the BOM. The second creates a temporary build and compares the new routing against the saved PCB. It preserves edits to the project.

```bash
bash gen/check.sh
bash gen/rebuild.sh
```

Expect zero ERC/DRC violations and the message confirming 1,341 segments and vias. For a new layout, edit [gen/design.py](gen/design.py) and [gen/board.py](gen/board.py) and run `bash gen/rebuild.sh reroute`. That optional command uses Xvfb, Java 17 and Freerouting 1.9.0 and can produce different copper. Review the result before replacing any saved files. Set `JAVA` and `ROUTER` to the Java executable and Freerouting JAR paths for a new route.

### Schematic drawings

Keep the [KiCad electrical source](bus-logger.kicad_sch) for netlist export, ERC and PCB parity. Publish the function drawings in [HTML](review/schematic.html) and [PDF](review/schematic.pdf). Draw the actual circuit with its wires, pin numbers, values and jumpers on a sheet for each function. Update [power](gen/power_sheets.py), [host](gen/host_sheets.py) and [bus](gen/bus_sheets.py) locations by hand when changing a circuit.

From this directory, run the following commands with Python 3.10+, KiCad CLI, Node.js, Playwright, Chrome or Chromium and Poppler’s `pdfinfo` installed. Install Playwright locally with `npm install --no-save --package-lock=false playwright` if necessary. Set `CHROME_BIN` to use a different Chromium executable.

```bash
python3 -B gen/sheets.py
node gen/proof_sheets.cjs --screenshots
```

The first command writes the offline HTML and checks all 165 parts, 532 pins and 103 named nets against a fresh KiCad export. The second checks the drawings for clipping and text collisions, tests navigation and phone scrolling, and writes thirteen linked A3 pages. Inspect the proofs under `.build/sheets/` and the printed PDF after edits. To check the saved HTML independently, run `python3 -B gen/check_sheets.py`.

### Views and engineering checks

Run these from the project directory. For the [impedance study](review/IMPEDANCE.md) use Python with NumPy and SciPy. The pricing script checks the frozen inventory snapshot. Live stock must be refreshed for an order.

```bash
python3 mechanical/keying.py --check-only
python3 -B gen/input_screen.py
OPENBLAS_NUM_THREADS=1 python3 -B gen/load_screen.py
python3 -B gen/cost.py
OPENBLAS_NUM_THREADS=1 python3 -B gen/impedance.py
kicad-python gen/quote.py
python3 -B gen/check_release.py .build
c++ -std=c++17 -Wall -Wextra -Werror -pedantic firmware/test.cpp -o .build/test-i && .build/test-i
python3 -B gen/render.py review
```

The quote generator puts both archives in `.build`. The optional self-fit version omits only the U3 paste and placement. Keep the Gerbers with their matching BOM and position file. The mask color and models are illustrative. The switches, ESP module and headers are visual proxies. U1, U2 and U15 use custom case envelopes. J7 uses the stock Hirose footprint. The C15 model in the renders is 11 mm nominal, taller than KiCad’s generic radial example. The custom derivatives for USB, power, ESP32, shunts and harnesses use the [KiCad footprint library](https://gitlab.com/kicad/libraries/kicad-footprints) under the [KiCad library license](https://www.kicad.org/libraries/license/). They trim edge silkscreen and use 1.4 mm header holes.
