# Rev D bus logger detachable plugs

Wire the five cable plugs once. To remove the logger, pull each **plug housing** straight out with the wires still clamped. The push buttons release individual wires. Rev D keeps the Rev C pin order and uses smaller 3.50 mm connectors. The old 5.08 mm plugs will not fit.

Look down at the component side with the connector openings along the bottom edge facing you. **Pin 1 is on the left of each port.** Hold the loose plug in its mating orientation with the wire entries toward you. Looking into the loose plug's mating face reverses the order.

| Port and cable label | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
| --- | --- | --- | --- | --- |
| J1 POWER | Switched, fused +12 V input | NC | NC | GND |
| J2 FD 1 · Classical or FD | CAN_L | CAN_H | GND | — |
| J3 CAN 2 · Classical only | CAN_L | CAN_H | GND | — |
| J4 FD 3 · Classical or FD | CAN_L | CAN_H | GND | — |
| J5 LIN | LIN | GND | — | — |

Leave both middle positions on J1 empty. Label each plug and both ends of each cable. All three CAN plugs fit all three CAN ports. Mark the middle cable **CLASSIC ONLY**. J3 goes to ESP32 TWAI and cannot decode CAN FD traffic. The wide power plug keeps the supply contacts at opposite ends. Check for offset insertion of narrower plugs before applying power.

## Phoenix Contact COMBICON 3.50 mm

Each port uses one horizontal MC 1,5 header and one removable FMC 1,5 push-in spring plug. The links below open the manufacturer's data sheets. Dimensions are in millimetres. Plug sizes are width × height × length with the plug detached.

| Port | PCB header | Cable plug | Header width | Plug size |
| --- | --- | --- | --- | --- |
| J1 | [1844236](https://www.phoenixcontact.com/en-us/products/pcb-header-mc-15-4-g-35-1844236?type=pdf) | [1952283](https://www.phoenixcontact.com/en-gb/products/pcb-plug-fmc-15-4-st-35-1952283?type=pdf) | 15.4 | 14.75 × 7.75 × 21.9 |
| J2–J4 each | [1844223](https://www.phoenixcontact.com/en-us/products/pcb-header-mc-15-3-g-35-1844223?type=pdf) | [1952270](https://www.phoenixcontact.com/en-us/products/pcb-plug-fmc-15-3-st-35-1952270?type=pdf) | 11.9 | 11.25 × 7.75 × 21.9 |
| J5 | [1844210](https://www.phoenixcontact.com/en-us/products/pcb-header-mc-15-2-g-35-1844210?type=pdf) | [1952267](https://www.phoenixcontact.com/en-us/products/pcb-plug-fmc-15-2-st-35-1952267?type=pdf) | 8.4 | 7.75 × 7.75 × 21.9 |

The five headers occupy 59.5 mm before spacing. Each is 9.2 mm deep and stands 7.25 mm above the PCB. Phoenix specifies 1.2 mm holes. Check finger clearance, straight withdrawal and cable bends on a physical sample with all plugs fitted and the enclosure closed.

Phoenix lists 8 A nominal current and 160 V rated voltage (III/2) for the connectors. The logger still requires a fused, surge-suppressed 12 V accessory feed. The connector ratings do not establish vehicle transient protection. The [plug data sheet, pp. 4–5](https://www.phoenixcontact.com/en-us/products/pcb-plug-fmc-15-3-st-35-1952270?type=pdf#page=4) reports a 25-cycle insertion and withdrawal test.

## Wiring and removal

1. De-energize the supply and signal circuits and disconnect USB before mating or removing plugs. Phoenix specifies no live connection or disconnection.
2. Wire the detached plugs. The FMC plugs accept bare solid or stranded conductors of 0.2–1.5 mm² (24–16 AWG). Strip 10 mm. For stranded wire, hold the button down, insert the conductor fully, release the button and tug gently to check retention. Keep each CAN pair twisted close to its plug.
3. Check continuity and polarity against the table with power off. Align each housing with the matching header and seat it straight. The plugs have no latch. Clamp the cable jackets to the enclosure with enough slack to avoid pulling on the plugs during vibration.
4. To disconnect, remove power and release the cable strain relief as needed. Grip the plastic housing and pull straight out. Leave the buttons untouched so the wires stay in place.
