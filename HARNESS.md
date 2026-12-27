# Rev E bus logger detachable plugs

Wire the five cable plugs once. To remove the logger, pull each **plug housing** straight out with the wires still clamped. The push buttons or screws release individual wires. The pin order and 3.50 mm pitch are the same as Rev C and D. The old 5.08 mm plugs will not fit.

Look down at the component side with the connector openings along the bottom edge facing you. **Pin 1 is on the left of each port.** Hold the loose plug in its mating orientation with the wire entries toward you. Looking into the loose plug's mating face reverses the order.

| Port and cable label | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
| --- | --- | --- | --- | --- |
| J1 POWER | Switched, fused +12 V input | NC | NC | GND |
| J2 FD 1 · Classical or FD | CAN_L | CAN_H | GND | — |
| J3 CAN 2 · Classical only | CAN_L | CAN_H | GND | — |
| J4 FD 3 · Classical or FD | CAN_L | CAN_H | GND | — |
| J5 LIN | LIN | GND | — | — |

Leave both middle positions on J1 empty. Label each plug and both ends of each cable. All three CAN plugs fit all three CAN ports. Mark the middle cable **CLASSIC ONLY**. J3 goes to ESP32 TWAI and cannot decode CAN FD traffic. The wide power plug keeps the supply contacts at opposite ends. Check for offset insertion of narrower plugs before applying power.

## KEFA 3.50 mm connectors

Each port has one KF2EDGR header soldered to the board and takes one loose KF2EDGK plug. Codes are for LCSC, and prices are from December 27.

| Port | PCB header | Push-in spring plug | Screw plug |
| --- | --- | --- | --- |
| J1 | KF2EDGR-3.5-4P · C441173 | KF2EDGKD-3.5-4P · C441073 · $0.85 | C440849 · $0.41 |
| J2–J4 each | KF2EDGR-3.5-3P · C441172 | KF2EDGKD-3.5-3P · C441072 · $0.61 | C440848 · $0.31 |
| J5 | KF2EDGR-3.5-2P · C441171 | KF2EDGKD-3.5-2P · C441071 · $0.45 | C440847 · $0.22 |

Push-in is the better pick for a car, since there's no screw to work loose. Buy a few spares. The 4-way push-in plug had 10 in stock.

The board holes are 1.4 mm, which also fits the Phoenix MC 1,5 headers used on Rev D (1844236, 1844223 and 1844210) with their FMC 1,5 plugs. Use one maker's plug in the same maker's header. Mixing the two hasn't been checked.

Check finger clearance, straight withdrawal and cable bends on a real sample with all five plugs fitted and the enclosure closed. The logger still needs a fused, surge-suppressed 12 V accessory feed.

## Wiring and removal

1. De-energize the supply and signal circuits and disconnect USB before mating or removing plugs. Don't connect or pull a plug live.
2. Wire the detached plugs. For push-in plugs with stranded wire, strip to the length on the plug's drawing, hold the button down, insert the conductor fully, release the button and tug gently to check retention. Keep each CAN pair twisted close to its plug.
3. Check continuity and polarity against the table with power off. Align each housing with the matching header and seat it straight. The plugs have no latch. Clamp the cable jackets to the enclosure with enough slack to avoid pulling on the plugs during vibration.
4. To disconnect, remove power and release the cable strain relief as needed. Grip the plastic housing and pull straight out. Leave the buttons or screws untouched so the wires stay in place.
