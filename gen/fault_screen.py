"""Reproduce Rev G harness fault review from the saved KiCad pin assignments."""
from collections import Counter, defaultdict
from itertools import chain, permutations, product
from math import perm
from pathlib import Path
import json

import pcbnew as k

ROOT = Path(__file__).resolve().parents[1]
G, P, B = "GND", "VIN_PROTECTED", "VBAT_IN"
CAN = tuple((f"CAN{i}_L", f"CAN{i}_H", "") for i in range(1, 4))
PORTS = ((B, "", "", G), *CAN, ("LIN", ""))
PINS = tuple(chain.from_iterable(PORTS))
SIGNALS = {net for net in PINS if net and net not in (B, G)}
HOST = {"USB_VBUS", "USB_GND", "USB_3V3", "USB_SW", "USB_GATE", "CC1", "CC2",
        "DP_PORT", "DM_PORT", "UD_M", "UD_P"}


def read_board():
    board = k.LoadBoard(str(ROOT / "bus-logger.kicad_pcb"))
    assert board.GetTitleBlock().GetRevision() == "G"
    parts = {p["ref"]: p for p in json.loads((ROOT / "design.json").read_text())["parts"]}
    nodes, nc, seen = defaultdict(set), set(), set()
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        assert ref not in seen
        seen.add(ref)
        pads = {}
        for pad in fp.Pads():
            pin, net = pad.GetNumber(), pad.GetNetname()
            if not pin:
                assert not net, (ref, net)
                continue
            if net.startswith("unconnected-("):
                assert net not in nc
                nc.add(net)
                net = ""
            assert pads.setdefault(pin, net) == net
            if net:
                nodes[net].add((ref, pin))
        if ref not in parts:
            assert not pads and ref in {"H1", "H2", "H3", "H4", "LOGO1"}, ref
            continue
        assert pads == parts[ref]["pins"], (ref, pads, parts[ref]["pins"])
        assert fp.GetValue() == parts[ref]["value"], ref
        nets = set(pads.values()) - {""}
        if nets & HOST:
            assert ref in ("U14", "U15") or nets <= HOST, (ref, nets)
    assert seen >= parts.keys()
    assert all(item.GetNetname() not in nc for item in board.GetTracks())
    assert all(zone.GetNetname() not in nc for zone in board.Zones())

    def check(ref, *nets):
        assert parts[ref]["pins"] == {str(i): n for i, n in enumerate(nets, 1)}, ref

    def pull(ref, name, to, resistance="5.1k"):
        check(ref, name, to)
        assert parts[ref]["value"] == resistance, ref

    def gate(ref, name, source, drain):
        check(ref, name, source, drain)
        assert parts[ref]["mpn"] == "AO3400A", ref

    assert parts["U3"]["mpn"] == "ESPS3-32E-N16R8"
    check("U3", G, "V3V3", "EN", "LIN_EN", "ACT_N", "LIN_RX", "B_MISO_CPU",
          "B_MOSI", "B_SCK", "A_MOSI", "", "SD_DETECT", "USB_DM", "USB_DP",
          "JTAG_SEL", "", "SD_D0", "SD_CLK_SRC", "SD_CMD", "TX_EN1", "TX_EN2",
          "TX_EN3", "IRQ1_N", "CS1_N", "CS3_N", "", "BOOT_N", "", "", "",
          "A_SCK", "A_MISO", "TWAI_TX", "TWAI_RX", "IRQ3_N", "", "",
          "TX_EN_LIN", "LIN_TX", G, G)
    pull("R25", "JTAG_SEL", "V3V3", "10k")
    pull("R2", "EN", "V3V3", "10k")
    pull("R3", "BOOT_N", "V3V3", "10k")
    check("C7", "EN", G)
    assert parts["C7"]["value"] == "1uF"
    check("SW1", "EN", G)
    check("SW2", "BOOT_N", G)
    for i, net in enumerate(("SD_D2", "SD_D3", "SD_CMD", "SD_D0", "SD_D1", "SD_DETECT"), 11):
        pull(f"R{i}", net, "V3V3", "10k")

    for i, port in enumerate(PORTS, 1):
        check(f"J{i}", *port)
    assert len(nc) >= PINS.count("")
    assert not {"JP1", "JP2", "JP3"} & seen
    for i, (lo, hi, _) in enumerate(CAN, 1):
        u, d, j = f"U{i+4}", f"D{i+4}", f"J{i+1}"
        assert parts[u]["mpn"] == "TJA1051T/3/1J"
        assert parts[u]["pins"]["2"] == G
        check(d, lo, hi, G)
        for n, net in enumerate((lo, hi), 1):
            assert nodes[net] == {(j, str(n)), (d, str(n)), (u, str(n+5))}, nodes[net]
        gate(f"Q{i+1}", f"TX_EN{i}", G, f"SILENT{i}")
        pull(f"R{i}07", f"TX_EN{i}", G)
        pull(f"R{i}03", f"SILENT{i}", "V3V3")
        tx = "TWAI_TX" if i == 2 else f"TXCAN{i}"
        assert parts[u]["pins"]["1"] == tx
        pull(f"R{i}04", tx, "V3V3", "10k")
        if i != 2:
            pull(f"R{i}01", f"CS{i}_N", "V3V3", "10k")
        assert parts[u]["pins"]["8"] == f"SILENT{i}"
    assert all(parts[f"D{i}"]["mpn"] == "PESD2CANFD24V-T" for i in range(5, 9))
    check("U8", "LIN_RX", "LIN_EN", "", "LIN_TXD", G, "LIN", P, "")
    assert parts["U8"]["mpn"] == "TLIN1029ADRQ1"
    gate("Q1", "TX_EN_LIN", "LIN_TX", "LIN_TXD")
    pull("R17", "LIN_RX", "V3V3")
    pull("R18", "LIN_EN", G)
    pull("R403", "TX_EN_LIN", G)
    pull("R404", "LIN_TXD", "V3V3", "10k")
    check("D8", "LIN", "", G)
    check("C11", "LIN", G)
    assert nodes["LIN"] == {("J5", "1"), ("U8", "6"), ("D8", "1"),
                            ("C11", "1"), ("JP4", "2")}
    check("JP4", "LIN_BIAS", "LIN")
    check("R406", "LIN_D", "LIN_BIAS")
    assert parts["R406"]["mpn"] == "1k 1% 2W 2512"
    assert "2512" in parts["R406"]["footprint"] and parts["R406"]["value"] == "1k"
    check("D9", P, "", "LIN_D")
    assert parts["D9"]["mpn"] == "BAV70"
    assert nodes["LIN_D"] == {("D9", "3"), ("R406", "1")}
    assert nodes["LIN_BIAS"] == {("R406", "2"), ("JP4", "1")}
    assert nodes[B] == {("J1", "1"), ("F1", "1")}
    f, r = "VBAT_FUSED", "EF_RTN"
    check("F1", B, f)
    check("D2", f, G)
    check("C12", f, G)
    check("D1", P, G)
    check("U13", f, f, "EF_UV", "", "EF_OV", r, "", r, G, "", "EF_ILIM",
          "EF_DVDT", "", "", P, P, r)
    assert parts["U13"]["mpn"] == "TPS26600PWPR"
    assert nodes[r] == {("U13", p) for p in ("6", "8", "17")} | {
        ("R21", "2"), ("R22", "2"), ("C13", "2")}
    check("U14", "USB_VBUS", "USB_GND", *["USB_3V3"]*3, "UD_M", "UD_P",
          "USB_GND", G, "DD_P", "DD_M", "V3V3", "V3V3", "V3V3", G, "V3V3")
    assert parts["U14"]["mpn"].startswith("ADuM3160")
    usb = {p: "USB_GND" for p in ("A1", "A12", "B1", "B12", "SH")}
    usb.update({p: "USB_VBUS" for p in ("A4", "A9", "B4", "B9")})
    usb.update(A5="CC1", B5="CC2", A6="DP_PORT", B6="DP_PORT",
               A7="DM_PORT", B7="DM_PORT", A8="", B8="")
    assert parts["J6"]["pins"] == usb
    # Power crosses to the logger through U15 only, then forward through D11.
    check("Q5", "USB_GATE", "USB_VBUS", "USB_SW")
    assert parts["U15"]["pins"] == {"1": "USB_SW", "2": "USB_GND", "4": G, "6": "VUSB_ISO"}
    check("D11", P, "VUSB_ISO")
    assert [parts[r]["mpn"] for r in ("Q5", "U15", "D11")] == ["AO3401A", "B0509S-3WR2", "B5819W SL"]
    assert nodes["USB_SW"] == {("Q5", "3"), ("C20", "1"), ("U15", "1")}
    assert nodes["VUSB_ISO"] == {("U15", "6"), ("C22", "1"), ("R27", "1"),
                                 ("R28", "1"), ("D11", "2")}
    assert all(parts["J7"]["pins"][p] == G for p in ("6", "10", "SH"))
    assert all(parts["U3"]["pins"][p] == G for p in ("1", "40", "41"))
    check("TP1", G)
    return parts["R406"]["mpn"]


def local_permutations():
    cases = Counter()
    for plugs in product(*(set(permutations(p)) for p in PORTS)):
        power, *buses, lin = plugs
        orientation = ("forward" if power == PORTS[0] else "reverse"
                       if power == PORTS[0][::-1] else "incomplete")
        live = sum(bool(n) for p in buses for n in p[:2]) + int(bool(lin[0]))
        swapped = sum(p[:2] == orig[:2][::-1] for p, orig in zip(buses, CAN))
        cases[orientation, live, swapped] += 1
    assert cases.total() == 12*6**3*2
    assert cases["forward", 7, 0] == cases["reverse", 7, 0] == 1
    return cases


def role(net):
    return "CAN" if net.startswith("CAN") else net or "NC"


def crossed():
    # + and return are distinct. Every such landing leaves 13 choose-and-order
    # 7 positions for the seven labelled signals. The six blanks are identical.
    placements = Counter((role(PINS[a]), role(PINS[b]))
                         for a, b in permutations(range(len(PINS)), 2))
    assert placements.total()*perm(13, 7) == perm(15, 9)
    return placements


def offsets():
    count = Counter()
    for plug, socket in product(PORTS, repeat=2):
        for order in (plug, plug[::-1]):
            for dx in range(1-len(plug), len(socket)):
                landed = {wire: socket[i+dx] for i, wire in enumerate(order)
                          if wire and 0 <= i+dx < len(socket)}
                count['overlap'] += 1
                count['plus_bus'] += landed.get(B) in SIGNALS
                count['plus_gnd'] += landed.get(B) == G
                count['signal_power'] += any(w in SIGNALS and pad in {B, G}
                                              for w, pad in landed.items())
    assert count['overlap'] == 250
    return count


def reverse():
    # With the four other plugs present/absent, absent and isolated-host
    # USB must have the same result as long as there is no other return.
    results = Counter()
    for a, b, c, lin, usb, bias, bond in product((False, True), repeat=7):
        if bond:
            danger = "short"
        elif lin and bias:
            danger = "bias"
        elif a or b or c or lin:
            danger = "signals"
        else:
            danger = "alone"
        results[usb, danger] += 1
    assert all(results[True, d] == results[False, d] for d in
               ("short", "bias", "signals", "alone"))
    return {d: 2*results[False, d] for d in ("short", "bias", "signals", "alone")}


def stresses():
    # Hard sources relative to board GND, independent of the harness model.
    count = Counter()
    for wires in product((-16, 0, 16), repeat=7):
        over = any(abs(wires[i]-wires[i+1]) > 27 for i in range(0, 6, 2))
        for bias in (False, True):
            count[over, bias and wires[-1] == -16] += 1
    assert count.total() == 2*3**7 and count[True, True] == 3**6-7**3
    return count


def report():
    resistor = read_board()
    local, land, shifted, rev, hard = (
        local_permutations(), crossed(), offsets(), reverse(), stresses())
    labels = (B, G, "CAN", "LIN", "NC")
    rows = "\n".join("| " + name + " | " + " | ".join(str(land[name, col])
                     for col in labels) + " |" for name in labels)
    j1 = Counter()
    for (direction, live, swapped), count in local.items():
        j1[direction] += count
    stress = sum(n for (over, _), n in hard.items() if over)
    assert len(SIGNALS) == 7
    current = lambda v: f"{1000*v/990:.2f} mA, {v*v/990:.3f} W"
    return f"""# Rev G wiring fault review

**Arbitrary miswiring can still damage the board, wiring or another node.** J1.4 connects directly to logger ground. A positive lead there and any other conductive return to chassis form a short outside both F1 and U13. Fuse the positive feed at its source. Keep the enclosure, antenna hardware and the USB shell isolated from unintended returns. Leave JP4 open on a vehicle network. Check the [wire map](../HARNESS.md) and continuity before powering anything.

This is a static review of the saved Rev G board. Reproduce with `kicad-python gen/fault_screen.py`. The script compares all numbered pads and component values to the design manifest, then independently checks port assignments, bus loads, return paths, bias and USB domains. It also rejects routed tracks or zones assigned to named no-connects. It cannot detect every unintended physical connection. Run copper and schematic checks separately and verify an assembled sample. No live faults or environmental tests have been performed.

## Reversed battery and alternate returns

The input path is J1.1 → F1 → VBAT_FUSED → U13 → VIN_PROTECTED. The [TPS26600 data sheet, §§9.3.3 and 9.3.5](https://www.ti.com/lit/ds/symlink/tps2660.pdf) describes reverse blocking. RTN and its exposed pad must stay separate from GND. D2 is bidirectional and C12 is nonpolar on the fused side. This protects the downstream supply path when J1 is reversed. It cannot disconnect J1.4.

With +16 V accidentally on J1.4 and chassis on J1.1, logger GND rises to **+16 V relative to chassis** if there is no second hard return. A vehicle line at 0 to 16 V then presents −16 to 0 V to the logger. One line at 2.5 V appears at −13.5 V. The shift alone leaves a pair's differential voltage unchanged. A second independent −16 V source relative to chassis can instead put −32 V across a line protector, beyond its standoff.

The {sum(rev.values())} cases below combine all connected/disconnected subsets of J2–J5, USB present or absent, JP4 open or closed and an extra chassis bond present or absent. Connected plugs use the intended wire order. Counts describe combinations, not failure rates.

| Highest-priority path with J1 reversed | Cases | Consequence |
| --- | ---: | --- |
| Extra hard return | {rev['short']} | Direct positive-to-chassis short through logger ground regardless of USB state. |
| LIN present, JP4 closed, no extra bond | {rev['bias']} | A low external LIN line can draw current through D1, D9 and R406 even if U13 is off. CAN lines can be connected too. |
| Signal lines present, no external bias path or extra bond | {rev['signals']} | No dedicated signal-ground wire. Off-state transceiver currents, protection devices and remote nodes still couple the two systems. |
| J2–J5 absent and no extra bond | {rev['alone']} | U13 should block the reversed input. USB should not complete the return, even while it powers the logger. |

- **USB**. J6 ground contacts and shell are on USB_GND. Two components span USB and logger nets, the [ADuM3160](https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf) for data and the isolated converter U15 for power. This checks logical separation only. Chassis contact between USB and the card cage, for example, defeats the separation. Normal cable reversal uses duplicated D+/D− contacts. Battery on USB contacts, a custom miswired cable or reversed VBUS is outside this protection.
- **USB supply**. USB feeds VIN_PROTECTED through Q5, U15 and D11. U15 has no feedback or synchronous path from its output, so the logger can't drive VBUS. D11 blocks the vehicle rail from U15. U13 blocks the USB supply from J1. With J1 reversed at 16 V and USB connected, U13 sees about 25 V from output to input. That's inside its differential limit. Not bench tested.
- **LIN while on USB**. The logger rail is about 8.6 V with J1 dead. Closing JP4 then puts that rail on the LIN wire through D9 and R406, at most about 9 mA. Leave JP4 open on a vehicle.
- **Other returns**. J7 shield, card return, TP1, ESP32 ground and all four bus transceivers share GND. Treat the [external antenna connector](https://datasheet.lcsc.com/datasheet/pdf/91526386e499bed82a740e5aa2bd91c0.pdf?productCode=C49164661) outer conductor, coax and mounting nut as potential GND paths and measure the installed assembly. Isolate mounting hardware, casework and cable shields. A grounded probe can create the same fault. The PCB mounting holes have no assigned net. Neither exposed card contacts nor test points tolerate automotive supply miswiring by design.
- **Absent J1.4**. An alternate return can carry operating current through an unintended cable or mounted part. Floating signal leakage can also shift the reference. No CAN or LIN port has a dedicated return. These ports require an existing shared vehicle reference through J1.4 and have no galvanic isolation from each other.

## Every detachable terminal

J1 has positive and return with two blanks, J2–J4 each have L and H with a blank, and J5 has LIN with a blank. A blank is an empty cavity. Six board NC positions have no intended current path. Never land spare supply wires there. Older harness grounds must be removed. A misplaced ground can still clamp an active line.

- Exhaustive permutations **within each plug** give {local.total():,} simultaneous assignments, counting identical blanks once. J1 is forward in {j1['forward']:,}, reversed in {j1['reverse']:,}, and missing at least one power contact in {j1['incomplete']:,}. Only one assignment matches every labelled lead. Exchanging entire CAN pairs adds six possible channel orders including the correct one. Swapped L/H breaks signaling and attempted transmission can disrupt the network. J3 is Classical CAN only. A reversed J5 lands LIN on NC and leaves the bus disconnected.
- Before allowing for physical keying, {shifted['overlap']} single-plug alignments cover all 25 ordered port pairings, both pin orders and every integer pitch offset with at least one overlapping position. Of these, {shifted['plus_bus']} place positive on a signal, {shifted['plus_gnd']} place positive on GND and {shifted['signal_power']} land a signal on J1.1 or J1.4. This deliberately includes alignments the real shells may already block. The [printed keying](../mechanical/README.md) needs a physical fit test.
- Across plugs, **{land.total()} ordered power-lead placements** cover every pair of distinct terminals. Each leaves {perm(13,7):,} assignments of seven individually labelled signals and six indistinguishable blanks. That covers {perm(15,9):,} wire orders by grouping equivalent power placements, without simulating the circuits. Rows are where the positive wire lands. Columns are where the return lands.

| Positive / return | VBAT_IN | GND | CAN | LIN | NC |
| --- | ---: | ---: | ---: | ---: | ---: |
{rows}

Only VBAT_IN / GND supplies the correct two contacts. The reverse pair is covered above. Power on a signal bypasses F1 and U13. A return on a signal can short the remote driver. A signal on J1.4 can carry board return current or be grounded through a second bond. A signal on J1.1 sees the input capacitance, protection and possible startup load. Even with both power leads correct, displaced signal wires can join unrelated networks through remote wiring or transmit onto the wrong bus. No claim is made for shorts between strands, multiple wires per contact or an arbitrary external source impedance.

## Applied signal faults

These stress comparisons use **logger GND** as zero. A 0 V test point is a forced low, distinct from an open lead. Sweeping −16, 0 and +16 V independently on all seven lines and both JP4 states gives {hard.total():,} combinations. In {stress:,} at least one CAN pair exceeds its differential limit. The rest still require current, temperature and external-node checks.

| Fault | Static result and residual risk |
| --- | --- |
| Either CAN line at +16 or −16 V, mate at 0 V | 16 V differential. Below the TJA1051 absolute voltage limits. No local 120 Ω resistor or termination jumper is present. A remote 120 Ω termination with 16 V across it would dissipate 2.13 W. |
| Both CAN lines at the same ±16 V | Zero differential but displaced common mode. Neither valid signaling nor continuous fault survival follows. |
| CAN pair at opposite +16 and −16 V | **32 V differential exceeds the 27 V limit.** Both line-to-ground voltages can remain below protector standoff. |
| LIN at +16 V | Below U8's positive pin limit. Driver contention during dominant transmission can still dissipate substantial heat. The external bias diode blocks the reverse path toward a lower protected supply except for leakage. |
| LIN at −16 V | Outside normal operation, inside the pin stress rating. With bias enabled see the branch below. U8 and the protector remain attached with JP4 open. |

The [TJA1051, Tables 5 and 7](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf) specifies ±58 V per line and ±27 V between lines as limiting values. The dominant short-circuit current test starts at −15 V, so it does not characterize −16 V. The unpowered leakage test at both lines +5 V does not establish negative-fault leakage. The [TLIN1029A-Q1, §§7.1, 7.5–7.6](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf) lists ±45 V LIN stress, 0 to 36 V recommended bus input and up to 200 mA in its specified 18 V dominant current-limit test. Do not extrapolate that test to continuous operation. The [CAN and LIN gates](STARTUP.md) reduce startup contention. They cannot protect against miswiring during transmission. [PESD2CANFD24V-T](https://assets.nexperia.com/documents/data-sheet/PESD2CANFD24V-T.pdf) is a 24 V standoff transient protector. No sustained fault energy dissipation is credited to it.

### LIN bias and heat

**JP4 open** breaks the external pull-up path. U8 retains its internal pull-up in normal and standby modes. **JP4 closed** connects VIN_PROTECTED → [D9](https://assets.nexperia.com/documents/data-sheet/BAV70.pdf) → R406 → LIN. R406 is specified as {resistor}. The numbers below bound only resistor current and heat with 990 Ω minimum, zero forward drop and fixed endpoint voltages. They exclude the on-chip driver, source transients and any stored charge.

| Assumption | External bias branch when closed |
| --- | --- |
| +16 V rail and +16 V LIN | No forward voltage available |
| +16 V rail and grounded LIN | {current(16)} |
| +16 V rail and −16 V LIN, independent sources | {current(32)} |
| Reversed J1, logger ground at +16 V relative to grounded LIN, discharged rail | Up to {current(16)} through the [D1](https://www.vishay.com/docs/88751/ss32.pdf) ground-to-rail clamp and D9 |

The opposing-source case needs more than 1 W of **derated** capability at the actual pad temperature. Verify exact fitted rating, copper area and temperature rise. Hot plugging, stored rail energy and arbitrary chained faults can exceed these assumptions. The reversed-battery bias path can disturb another node even if R406 survives.

### Remaining validation

Inspect the assembled insulation and connector polarity with every harness disconnected. Check continuity to chassis, antenna, SD shell, mounting hardware and USB shell with the enclosure closed. Use isolated, current-limited dummy loads and instrumentation for subsequent bench characterization. Verify startup and off-state leakage, source fuse coordination, transceiver and resistor temperatures, alternate returns, repeat mating and recovery. Never perform fault injection on a vehicle, a host computer or a connected network. Exclude combinations beyond device limits from powered tests.
"""


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    result = report()
    target = ROOT / "review" / "FAULTS.md"
    target.parent.mkdir(exist_ok=True)
    target.write_text(result)
    print("Rev G fault screen passed topology checks. See review/FAULTS.md for limits.")
