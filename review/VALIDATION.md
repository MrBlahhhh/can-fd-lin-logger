# Rev D verification · December 27, 2026

**Routed prototype for bench evaluation.** The tests below cover the design files and simplified calculations. Hardware, firmware, manufacturer review and vehicle testing remain open.

## Hybrid layout

Rev D keeps Rev C's 92 × 64 mm outline and 84 × 56 mm hole spacing. The five 3.50 mm plug positions have the same wire order. All 117 fitted components are on top. The [original shield](../LoggerEdge.pretty/Logo_Ryan.kicad_mod) is verified by source checksum and 58 rear polygons.

- J2 and J4 each use a separate MCP251863T-E/9PX and their own SPI nets. There are two 40 MHz crystals. J3 uses the S3 TWAI peripheral and an NXP TJA1051T/3/1J SO8. The old SPI select, interrupt and oscillator for CAN 2 are removed. The wiring assertions check exact net membership for the dedicated SPI buses, TWAI and the J3 gate, including the split 3.3 V logic and 5 V supply.
- The [NXP output specification, Table 7](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf#page=8) gives at least 1 mA sourcing at VIO − 0.4 V. With 3.3 V logic, that test point is 2.9 V, above the ESP32 input high requirement of 2.475 V. Use the /3 variant with its VIO pin. The transceiver's S pin is low. Passive operation relies on the U10 gate, TXD pull-up and TWAI listen-only configuration. Scope TXD, RXD, GPIO13 and the bus before connecting a vehicle.
- Routed vias decreased from 193 to 175. SD clock including R24's source segment measures 14.58 mm, SPI A clock 34.25 mm and SPI B clock 36.86 mm. These are sums of saved copper segment lengths. They do not measure signal quality. Both crystal circuits, CAN pairs and USB data lines stay on the top copper. Both FD controller VSS returns reach their VDD bypass on that face.

Microchip lists the [VQFN center land as optional](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP251863-External-CAN-FD-Controller-with-Integrated-Transceiver-DS20006624.pdf#page=102). It is omitted here to keep the VSS return direct. Copper and 12 nominally tented vias (six per controller) run under the exposed centers. No center mask or paste openings are intended. Have the manufacturer verify dielectric coverage or specify plugged vias before assembly. A clean DRC cannot guarantee solder mask coverage.

## Changes carried forward from Rev B

| Rev A concern | Change in Rev B | Next evidence |
|---|---|---|
| GPIO18 can drive against the push-pull CAN 3 interrupt at boot | Left GPIO18 open. IRQ3 moved to GPIO42, CS3 to GPIO48, SPI A MOSI to GPIO17. Added 220 Ω in series with SPI B MISO on GPIO7. | Scope GPIO7, selects, interrupts and every TX enable through reset, brownout, boot and controller-only power. Check MISO setup and hold at speed. |
| Tracks under converters | Enforced keepouts on both outer layers with only short, locked top-side pad exits. | Check switcher noise, return paths and emissions with both converters loaded. |
| 1 A 3.3 V regulator undersized in card burst scenario | U2 now supplies a nominal 2 A. The Rev D estimated 1.0165 A peak leaves 0.9835 A before derating. Added 33 Ω at the SD clock source. | Measure initial inrush, load steps, rail minima and SD edges using the intended card. |
| Input fuse, reverse connection and surge risk | Slow 2 A backup fuse, 36 V bidirectional TVS, TPS26600 with ramp, current limit, reverse and out-of-range disconnect, protected-side clamps. Separate RTN via array. | Test fault coordination, effective capacitance, reverse slew and both polarities. Verify differential voltage and actual turn-off time. |
| Temperature and load | Added outer ground pours and checked several cooling and copper assumptions, including perimeter-only module assembly. | Measure in the final case. Limit initial trials to a ventilated bench setup. |

See [Espressif's boot behavior](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html#gpio), [Microchip's controller registers](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP251863-External-CAN-FD-Controller-with-Integrated-Transceiver-DS20006624.pdf) and the [converter layout guidance](https://www.tracopower.com/sites/default/files/products/datasheets/tsr1_datasheet.pdf). GPIO47/48 depend on the module variant. Keep the N16R8 specified in the BOM.

Use a fused, transient-suppressed 9–16 V accessory feed. At 12 V the models give 1.40 W logging and 4.32 W under sustained synthetic stress. The calculated board hot spot near U3 rises 12.1–29.4 °C and 34.3–85.8 °C respectively across the selected conditions. These are illustrative board temperatures above local air. See [heat and load](THERMAL.md) and [startup and 16 pulse scenarios](INPUT.md) for assumptions and excluded cases. Deep crank can reset the board. The raw load dump example and a worst-case negative clamp with charge retained at OUT exceed the design envelope. No EMC, signal integrity, switching SPICE, component junction or automotive qualification result is claimed.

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

- Project-configured ERC and saved and refilled DRC reported zero violations, opens or schematic parity issues. The independent [wiring and geometry checks](../gen/verify.py) cover 121 references, 411 pin assignments, four TX gates, bypass returns, outer-layer keepouts and CAN/USB routing. The replay reproduced all 993 segments and vias. ERC exclusions and details are recorded in the local .build reports.
- R7/R8 now use 100 kΩ and 130 kΩ. With 1% corners, 4.75–5.5 V at VBUS gives 2.661–3.136 V at GPIO4 with no pin current or internal pulls. This meets the [powered 3.3 V input high threshold](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=27) in this calculation. Test USB insertion with J1 off for backfeed, and check attach, disconnect and ramp behavior. No VBUS power path is intended.
- The [input](input-screen.json) and [load](load-screen.json) results should reproduce without a diff. The [quote generator](../gen/quote.py) verifies 43 codes, 117 placements and 403 paste flashes fully populated. Without U3 expect 42 codes, 116 placements and 354 flashes. See [cost and assembly review](COST.md) for the remaining manufacturer checks.

## Bench acceptance

1. Check connector keying, removable plug clearances, polarity, isolation of the eFuse RTN island from GND and control of solder wicking under U13 and U3. Verify rail resistance and bring up with a current limit and no vehicle connected. Monitor J1 and TP1–TP4 during startup, shutdown and supply ramps.
2. Leave JP1–JP4 open initially. Using an independent monitor, verify silence including no ACK before enabling each transmitter. Exercise Classical CAN in both directions on all three ports. Exercise FD on J2 and J4 only and both LIN roles on J5. With the other gates held low, confirm that enabling GPIO13 passes only the TWAI output on J3. Return to passive capture and verify that RX remains live. Check faults, resets, recovery and cross-port silence.
3. Compare against a reference logger under simultaneous traffic, radio, USB and sustained SD writes. Capture drops, latency, timestamp alignment, rail ripple, card stalls and restart data integrity. Measure case air, U3, U13, U1/U2, F1, controllers and card through thermal equilibrium. Record ambient, enclosure, duration, workload and card identity.
4. Validate input faults and pulses on protected lab equipment, then evaluate emissions, vibration and vehicle harness compatibility. Keep initial vehicle work passive until startup behavior is measured.
