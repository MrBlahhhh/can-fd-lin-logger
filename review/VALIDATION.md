# Rev E verification · December 27, 2026

**Routed prototype for bench evaluation.** The tests below cover the design files and simplified calculations. Hardware, firmware, manufacturer review and vehicle testing remain open.

## What the review found in Rev D

Rev D's files were sound: ERC, DRC, the wiring checks and both models all passed. It couldn't be ordered, though. The MCP251863 and TSR 1-2450 had no stock, and the SN74LVC1G126 had 3 pieces. It also had one marginal circuit. Its 40 MHz crystals wanted 18 pF, but two 18 pF capacitors in series plus stray give about 12 to 13 pF, an estimated 30 to 40 ppm fast. Rev E fits 12 pF crystals.

## What changed in Rev E

| Circuit | Now | Why it's safe |
|---|---|---|
| CAN FD, U9 and U11 with U5 and U7 | MCP2518FD in SOIC-14 plus TJA1051T/3 | Same controller core and SPI interface as the MCP251863. Pinouts checked against both datasheets. No hidden center pad to insulate or X-ray. |
| CAN silence, R103, R203, R303 | 10 kΩ pull-ups on the silent pins | High turns the transmitter off and leaves RXD running. The internal pull is toward transmit, so the resistor sets the reset state. |
| LIN gate, Q1 | AO3400A in series with TXD | Off with GPIO2 low or floating. Its body diode blocks while LIN_TX is low, and R404 holds TXD recessive. |
| 5 V, U1 | K7805-1000R3 | 8–36 V in, 1 A. Peak modeled load 0.21 A. |
| 3.3 V, U2 | K7803-2000R3 | 6–36 V in, 2 A. Peak modeled load 1.02 A. **17.5 mm tall.** |
| Output clamp, D10 | SMBJ18A, 600 W | Modeled peak on the protected rail 26.2 V, against 36 V for U1 and U2. |
| USB clamp, U4 | SRV05-4 | Each data line uses two channels, tied together across the part. |
| Headers, J1–J5 | KEFA KF2EDGR | Holes widened to 1.4 mm and pads to 2.1 mm so KEFA and Phoenix pins both fit. |

The outline, mounting holes and plug wiring are the same as Rev C and D. All 108 fitted parts are on top. CAN pairs, USB data and crystal nets stay on the top copper. Every controller and transceiver ground pin and its bypass capacitor has its own via, and the checker enforces that. There are 143 vias, down from 175. The SD clock runs 34.1 mm including R24, SPI A clock 19.4 mm and SPI B clock 26.7 mm.

## Changes carried forward from Rev B

| Rev A concern | Change in Rev B | Next evidence |
|---|---|---|
| GPIO18 can drive against the push-pull CAN 3 interrupt at boot | Left GPIO18 open. IRQ3 moved to GPIO42, CS3 to GPIO48, SPI A MOSI to GPIO17. Added 220 Ω in series with SPI B MISO on GPIO7. | Scope GPIO7, selects, interrupts and every silent and enable line through reset, brownout, boot and controller-only power. Check MISO setup and hold at speed. |
| Tracks under converters | Enforced keepouts on both outer layers with only short, locked top-side pad exits. | Check switcher noise, return paths and emissions with both converters loaded. |
| 1 A 3.3 V regulator undersized in card burst scenario | U2 now supplies a nominal 2 A. The estimated 1.0165 A peak leaves 0.9835 A before derating. Added 33 Ω at the SD clock source. | Measure initial inrush, load steps, rail minima and SD edges using the intended card. |
| Input fuse, reverse connection and surge risk | Slow 2 A backup fuse, 36 V bidirectional TVS, TPS26600 with ramp, current limit, reverse and out-of-range disconnect, protected-side clamps. Separate RTN via array. | Test fault coordination, effective capacitance, reverse slew and both polarities. Verify differential voltage and actual turn-off time. |
| Temperature and load | Added outer ground pours and checked several cooling and copper assumptions, including perimeter-only module assembly. | Measure in the final case. Limit initial trials to a ventilated bench setup. |

See [Espressif's boot behavior](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html#gpio) and [Microchip's controller datasheet](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/External-CAN-FD-Controller-with-SPI-Interface-DS20006027B.pdf). GPIO47/48 depend on the module variant. Keep the N16R8 specified in the BOM.

Use a fused, transient-suppressed 9–16 V accessory feed. At 12 V the models give 1.45 W logging and 4.34 W under sustained synthetic stress. The calculated board hot spot near U3 rises 12.5–30.4 °C and 34.5–86.2 °C respectively across the selected conditions. These are illustrative board temperatures above local air. See [heat and load](THERMAL.md) and [startup and 16 pulse scenarios](INPUT.md) for assumptions and excluded cases. Deep crank can reset the board. The raw load dump example and a worst-case negative clamp with charge retained at OUT exceed the design envelope. No EMC, signal integrity, switching SPICE, component junction or automotive qualification result is claimed.

## Reproduce the checks

From the repository root, use the [build prerequisites](../README.md#reproduce-the-checks) and NumPy.

```bash
export PATH="$HOME/.local/bin:$PATH"
bash gen/check.sh
bash gen/rebuild.sh
python3 -B gen/input_screen.py
OPENBLAS_NUM_THREADS=1 python3 -B gen/load_screen.py
git diff -- review/bom.csv review/input-screen.json review/load-screen.json
kicad-python gen/quote.py
```

- Project-configured ERC and saved and refilled DRC reported zero violations, opens or schematic parity issues. The independent [wiring and geometry checks](../gen/verify.py) cover 112 references, 367 pin assignments, the silent lines and LIN gate, bypass returns, outer-layer keepouts and CAN/USB routing. The replay reproduced all 885 segments and vias. ERC exclusions and details are recorded in the local .build reports.
- R7/R8 now use 100 kΩ and 130 kΩ. With 1% corners, 4.75–5.5 V at VBUS gives 2.661–3.136 V at GPIO4 with no pin current or internal pulls. This meets the [powered 3.3 V input high threshold](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=27) in this calculation. Test USB insertion with J1 off for backfeed, and check attach, disconnect and ramp behavior. No VBUS power path is intended.
- The [input](input-screen.json) and [load](load-screen.json) results should reproduce without a diff. The [quote generator](../gen/quote.py) verifies 41 codes, 108 placements and 359 paste flashes fully populated. Without U3 expect 40 codes, 107 placements and 310 flashes. See [cost and assembly review](COST.md) for the remaining manufacturer checks.

## Bench acceptance

1. Check connector keying, removable plug clearances, polarity, isolation of the eFuse RTN island from GND and control of solder wicking under U13 and U3. Verify rail resistance and bring up with a current limit and no vehicle connected. Monitor J1 and TP1–TP4 during startup, shutdown and supply ramps.
2. Leave JP1–JP4 open initially. Using an independent monitor, verify silence including no ACK before enabling each transmitter. Exercise Classical CAN in both directions on all three ports. Exercise FD on J2 and J4 only and both LIN roles on J5. With the other ports silent, confirm that taking GPIO13 low lets only J3 transmit. Measure both controller clocks and confirm the crystals are within tolerance. Return to passive capture and verify that RX remains live. Check faults, resets, recovery and cross-port silence.
3. Compare against a reference logger under simultaneous traffic, radio, USB and sustained SD writes. Capture drops, latency, timestamp alignment, rail ripple, card stalls and restart data integrity. Measure case air, U3, U13, U1/U2, F1, controllers and card through thermal equilibrium. Record ambient, enclosure, duration, workload and card identity.
4. Validate input faults and pulses on protected lab equipment, then evaluate emissions, vibration and vehicle harness compatibility. Keep initial vehicle work passive until startup behavior is measured.
