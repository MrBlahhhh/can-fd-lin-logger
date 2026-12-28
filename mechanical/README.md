# Rev F through I keyed cable guide

**Fit prototype.** This guide uses the two front M3 mounting holes and five different fins permanently attached to the removable KEFA spring plugs. The three CAN cables each have their own key. The guide does nothing for incorrectly landed wires, bare plugs, missing fins, excessive force or exposed circuitry. The parts have not been printed, fitted or qualified for a vehicle.

## Rev I envelope

The 92 × 80 mm board keeps the J1–J5 row 7.5 mm from the harness edge and the two front M3 centers 4 mm from each adjacent edge. Rear holes and the USB and card edge move 16 mm farther away from this guide than on Rev H. Update the enclosure. Allow for the U2 body (17.5 mm), C15 (reserve Ø5.5 × 12.5 mm above the board) and solder tails. The KiCad radial example shows 7 mm. The installed part is nominally 11 mm.

Leave clearance for both USB orientations, the microSD push and eject travel and finger access. Check case clearance and strain relief for the antenna lead, JP4/JP5 access and the clips and cable exits with all harnesses installed. The guide controls the plug edge only.

## Parts and orientation

View the ports from the wires with the board components up. Pin 1 is on the left of each port. Keep this orientation when fitting the keys. Check the wiring against [the harness instructions](../HARNESS.md). Do not carry over an older harness ground assignment.

| Port | Centre X in mm | Spring plug | Tooth viewed from wires | Print one |
| --- | ---: | --- | --- | --- |
| J1 power | 16.1 | KF2EDGKD-3.5-4P | left low | [J1](key-J1.stl) |
| J2 CAN 1 FD | 35.0 | KF2EDGKD-3.5-3P | right low | [J2](key-J2.stl) |
| J3 CAN 2 Classic | 51.5 | KF2EDGKD-3.5-3P | left middle | [J3](key-J3.stl) |
| J4 CAN 3 FD | 68.0 | KF2EDGKD-3.5-3P | right middle | [J4](key-J4.stl) |
| J5 LIN | 79.7 | KF2EDGKD-3.5-2P | left high | [J5](key-J5.stl) |

Print one [guide](guide.stl). The [STEP assembly](keying.step) shows just the guide and five fins in their seated positions. The front left corner on the **top** of the PCB is the origin, +X right, +Y into the board and +Z up. Allow 12.5 mm forward of the board for the panel and 21.8 mm for the fins, plus room for wires, fingers and withdrawal. The guide spans Z −7 to +23.75 mm. The solids total 12.8 cm³ before infill or supports. Prints, bonding, fasteners and assembly time are separate from PCBA.

## Measure before printing a set

The [KEFA KF2EDGR-3.5 header drawing](https://datasheet.lcsc.com/datasheet/pdf/d3466ec7ec53bd85340f5e6820756a7b.pdf?productCode=C441173) gives 3.5 × poles + 1.0 mm width, 7.0 height and 9.2 depth. With tails 1.3 from the back and 7.5 from the PCB edge the face projects 0.4 mm. The [KF2EDGKD-3.5 plug drawing](https://datasheet.lcsc.com/datasheet/pdf/e6d89be67eb3e8436e841aaf0b897fb9.pdf?productCode=C441073) gives 3.5 × poles + 0.8 width, 12.5 height, 6.6 nose and 21.3 overall reference length. Neither drawing specifies the assembled stack. General part tolerances reach ±0.5 mm in the 10–30 mm range. The screw plugs, Phoenix housings and other shell profiles need their own fit work.

1. On a disconnected sample measure the fully seated plug top above the PCB (assumed 8.60 mm), bottom, actual board thickness (1.60), flat bonding land, step at the nose, full insertion depth, key alignment, wire exits and spring actuator travel. Confirm the first 1.4 mm behind the shoulder reaches sufficient housing section for blocking. The reduced-section test assumes a continuous section within 0.65 mm of both nominal sides and 1.25 mm of the bottom at that station. Check the actual section against this assumption.
2. Adjust [keying.py](keying.py) and regenerate where needed. Print the [J2 test opening](coupon-J2.stl) first with J2 and J4 fins. Keep the meshes in mm at 100% with no mirroring. The broad end is on the bed. Check first-layer flare, slot bridging and shrinkage. Use dimensionally stable insulating material and a bond compatible with the molding. Establish heat, vibration, creep and pull strength on samples before service.
3. Centre each 6.7 mm wide foot on the **fixed top of the case**, nose end 1.4 mm behind the shoulder. The bond line is modeled at 0.15 mm. The long end projects toward the wires. Keep release buttons, springs, mating surfaces and wires clear. The transverse 3.4 × 1.25 mm slot accepts a supplemental thin insulating band around the housing. Keep any overlap under 0.2 mm total and recheck clearance. A loose or movable key defeats the guide.
4. Seat the two support arms **under** the PCB at H3/H4, with 3.4 mm clearance bores on 84 mm centres. Align the openings before tightening insulated mounting hardware. Keep all hardware away from solder tails, copper and chassis returns. Check that the guide cannot move and the narrow 1.15 mm web between J4 and J5 does not flex or split.
5. With everything de-energized and USB unplugged, verify each correct plug seats as deeply as without the panel and its wires can stay clamped for removal. Use a dummy header fixture to check each wrong, offset, angled and inverted attempt stops before **any** pin touches. Confirm with continuity testing and repeat after environmental and handling tests. Reject any bypass or flex. Strain-relieve cables separately and pull on the housings, never on wires or glued fins.

## Reproduce the checks

Run from the repository root. The first command uses only Python. Regeneration used build123d 0.13.0.

```sh
python3 mechanical/keying.py --check-only
python3 -m pip install build123d==0.13.0
python3 mechanical/keying.py
```

The checker compares port positions to the design manifest and sweeps all lateral and vertical offsets for a rigid straight approach. It checks every horizontal edge coincidence and the intervals between them. The five intended pairs fit. Twenty crossed pairs and all 25 upside-down pairs fail to pass. A quarter-turn is too wide. Repeating with opposed 0.12 mm profile errors per surface and a reduced housing for wrong entries limits matched lateral movement to 0.64 mm versus 3.50 mm pitch. This is a sensitivity test, not a manufacturing tolerance guarantee. The nominal nose still has 12.5 − 0.4 − 1.4 − 6.6 = **4.1 mm** to go before reaching the header face when the leading key reaches the plate. Measure that gap on the fitted parts. The analysis excludes tilted entry, compliance and contact protrusion.

The check also verifies paired edges on all seven STL meshes to 0.00001 mm. Regeneration tests the CAD intersections, solid validity and six-solid STEP volume after reimport.
