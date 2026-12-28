# Rev I bus logger detachable plugs

Wire the five cable plugs once. To remove the logger, pull each **plug housing** straight out with the wires still clamped. The push buttons or screws release individual wires. **The wiring matches Rev F and G. Coming from Rev E or earlier, the 3.50 mm housings still fit but J2 through J5 no longer have grounds.** Remove and individually insulate any previous return wires at the logger. The old 5.08 mm plugs will not fit.

Look down at the component side with the connector openings along the bottom edge facing you. **Pin 1 is on the left of each port.** Hold the loose plug in its mating orientation with the wire entries toward you. Looking into the loose plug's mating face reverses the order.

| Port and cable label | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
| --- | --- | --- | --- | --- |
| J1 POWER | Switched, fused +12 V input | NC | NC | GND |
| J2 FD 1 · Classical or FD | CAN_L | CAN_H | NC | — |
| J3 CAN 2 · Classical only | CAN_L | CAN_H | NC | — |
| J4 FD 3 · Classical or FD | CAN_L | CAN_H | NC | — |
| J5 LIN | LIN | NC | — | — |

Leave **every NC empty**. J1.4 is the only intended return. Use one switched, fused, surge-suppressed 12 V accessory source with a common negative reference to the vehicle networks. Do not bridge J1.4 to another ground at the board or connect unrelated ground domains. Keep the USB shell isolated from the logger, mounting hardware, antenna hardware, and enclosure. A grounded scope, external antenna, shield or metal case can reintroduce a short around F1/U13 during a reversed-power fault. See the [fault matrix](review/FAULTS.md).

There is no local CAN termination. Existing vehicle taps normally have termination elsewhere. For an independent bench network, provide 120 Ω at each physical end of the trunk, outside the board. An accidental 16 V across an external 120 Ω resistor is over 2 W. Select a noninductive termination with appropriate fault rating and temperature derating, or disconnect it for fault tests. Keep JP4 open on the vehicle. Close it only for a LIN commander setup with no other commander pull-up.

The optional [mechanical guide and keyed collars](mechanical/README.md) are for the KD spring housings. Check the coupon, retention and every insertion with the wiring dead. The bare plugs are not uniquely keyed. Label each plug and both ends of each cable. All three CAN plugs fit all three CAN ports. Mark the middle cable **CLASSIC ONLY**. J3 goes to ESP32 TWAI and cannot decode CAN FD traffic. The wide power plug keeps the supply contacts at opposite ends. Check for offset insertion of narrower plugs before applying power.

## KEFA 3.50 mm connectors

Each port has one KF2EDGR header soldered to the board and takes one loose KF2EDGKD spring plug or KF2EDGK screw plug. Codes are for LCSC, and prices are from December 27.

| Port | PCB header | Push-in spring plug | Screw plug |
| --- | --- | --- | --- |
| J1 | KF2EDGR-3.5-4P · C441173 | KF2EDGKD-3.5-4P · C441073 · $0.86 | C440849 · $0.41 |
| J2–J4 each | KF2EDGR-3.5-3P · C441172 | KF2EDGKD-3.5-3P · C441072 · $0.61 | C440848 · $0.32 |
| J5 | KF2EDGR-3.5-2P · C441171 | KF2EDGKD-3.5-2P · C441071 · $0.45 | C440847 · $0.23 |

The [cost review](review/COST.md) accounts for purchase increments. The four-way spring plug had exactly 10 in stock, with no spares at that batch size. The screw plug needs a separate mechanical fit check.

The board holes are 1.4 mm, which also fits the Phoenix MC 1,5 headers used on Rev D (1844236, 1844223 and 1844210) with their FMC 1,5 plugs. Use one maker's plug in the same maker's header. Mixing the two hasn't been checked.

Check finger clearance, straight withdrawal and cable bends on a real sample with all five plugs fitted and the enclosure closed. In the vehicle the logger still needs a fused, surge-suppressed 12 V accessory feed. **JP5 ships open.** Leave it open for normal laptop data and power the logger through J1. To power the logic from a dedicated, adequately rated 5 V bench source, remove all power and fit a 2.54 mm shunt on JP5 (BENCH). Leave vehicle wiring disconnected. The USB converter has a 3 W ceiling. Leave the radio off and J7 empty on USB-only power. Stop optional recording before switching off J1 or ejecting the card. USB-only operation is intended to inhibit transmission and leave LIN unpowered. Check partial-power leakage on a bench fixture. Never bridge JP5 to logger ground or operate it live. D12 separates the USB-fed rail from the vehicle input. Allow for stored charge after disconnect and verify actual reverse current on a fixture before installing.

## Standalone sensor bus

The middle port J3 is Classical CAN. On a dedicated two-node cable to the pressure board, match its configured bitrate (normally 500 kbit/s), provide external termination at the logger end and verify termination at the other end. The other node needs an ACK. Begin silent, then deliberately enable the dedicated sensor profile with vehicle power valid, heartbeat active and J3 in normal mode. Keep the software TX queue empty. Hardware ACK and error signaling are possible in this mode. Do not apply that profile to an unknown vehicle network. See [startup](review/STARTUP.md).

## Wiring and removal

1. De-energize the supply and signal circuits and disconnect USB before mating or removing plugs. Don't connect or pull a plug live.
2. Wire the detached plugs. For push-in plugs with stranded wire, strip to the length on the plug's drawing, hold the button down, insert the conductor fully, release the button and tug gently to check retention. Keep each CAN pair twisted close to its plug.
3. Check continuity and polarity against the table with power off. Align each housing with the matching header and seat it straight. The plugs have no latch. Clamp the cable jackets to the enclosure with enough slack to avoid pulling on the plugs during vibration.
4. To disconnect, remove power and release the cable strain relief as needed. Grip the plastic housing and pull straight out. Leave the buttons or screws untouched so the wires stay in place.
