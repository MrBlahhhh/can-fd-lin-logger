"""Reproduce Rev I harness fault review from the saved KiCad pin assignments."""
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
HOST = {"USB_FEED", "USB_VBUS", "USB_GND", "USB_3V3", "USB_SW", "USB_GATE", "CC1", "CC2",
        "DP_PORT", "DM_PORT", "UD_M", "UD_P"}


def read_board():
    board = k.LoadBoard(str(ROOT / "bus-logger.kicad_pcb"))
    assert board.GetTitleBlock().GetRevision() == "I"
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
    check("U3", G, "V3V3", "EN", "LIN_WAKE", "TX_HEART", "LIN_RX", "B_MISO_CPU",
          "CS3_REQ", "B_SCK", "A_MOSI", "B_MOSI", "CS1_REQ", "USB_DM", "USB_DP",
          "JTAG_SEL", "", "SD_D0", "SD_CLK_SRC", "SD_CMD", "REQ1", "REQ2",
          "REQ3", "IRQ1_N", "", "", "", "BOOT_N", "", "", "",
          "A_SCK", "A_MISO", "TWAI_TX", "TWAI_RX", "IRQ3_N", "VEH_MON", "SD_CD_CPU",
          "REQ_LIN", "LIN_TX", G, G)
    pull("R25", "JTAG_SEL", "V3V3", "10k")
    pull("R2", "EN", "V3V3", "10k")
    pull("R3", "BOOT_N", "V3V3", "10k")
    check("C7", "EN", G)
    assert parts["C7"]["value"] == "1uF"
    check("SW1", "EN", G)
    check("SW2", "BOOT_N", G)
    veh = "VEH_OUT"
    check("D12", P, veh)
    check("D10", veh, G)
    check("C14", veh, G)
    check("C10", veh, G)
    assert parts["D12"]["mpn"] == "S2M"
    pull("R29", veh, "BLEED_MID", "1k")
    pull("R30", "BLEED_MID", G, "1k")
    pull("R31", veh, "VEH_SENSE", "180k")
    pull("R32", "VEH_SENSE", G, "10k")
    pull("R43","VEH_OK","VEH_MON","10k")
    pull("R33", "VEH_OK", "V3V3", "10k")
    for n, net in zip((34,35,36,37,38,40,41),
                      ("REQ1","REQ2","REQ3","REQ_LIN","TX_HEART","CS1_REQ","CS3_REQ")):
        pull(f"R{n}", net, G, "10k")
    for n,c,i in ((39,26,1),(42,28,2)):
        pull(f"R{n}", "V3V3", f"WD_RC{i}", "180k")
        check(f"C{c}", f"WD_RC{i}", G)
        assert parts[f"C{c}"]["value"] == "100nF"
    check("U16","VEH_OK",G,"EN","","VEH_SENSE","V3V3")
    check("U17","REQ1","TX_PERMIT","TX_EN1","REQ2","TX_PERMIT","TX_EN2",G,
          "TX_EN3","REQ3","TX_PERMIT","TX_EN_LIN","REQ_LIN","TX_PERMIT","V3V3")
    check("U18",G,"TX_HEART","VEH_OK","","TX_PERMIT","GND","WD_RC2",G,
          "TX_HEART","WD_ARM","VEH_OK","","WD_ARM","GND","WD_RC1","V3V3")
    check("U19","CS1_REQ",G,"CS3_REQ","CS3_N","V3V3","CS1_N")
    assert nodes["TX_PERMIT"] == {("U18","5")} | {("U17", n) for n in ("2","5","10","13")}
    assert nodes["VEH_OK"] == {("U16","1"),("U21","2"),("U18","3"),("U18","11"),("R43","1"),("R33","1")}
    assert [parts[f"U{i}"]["mpn"] for i in range(16,22)] == [
        "TPS3808G01DBVR-TP","74HC08D,653","74HC123D,653","74LVC2G14GW,125","TPS3808G01DBVR-TP","TLV803SDBZR"]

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
    check("U8", "LIN_RX", "LIN_EN", "", "LIN_TXD", G, "LIN", veh, "")
    assert parts["U8"]["mpn"] == "TLIN1029ADRQ1"
    gate("Q1", "TX_EN_LIN", "LIN_TX", "LIN_TXD")
    pull("R17", "LIN_RX", "V3V3")
    pull("R18", "LIN_WAKE", G)
    check("U21", G, "VEH_OK", "V3V3")
    check("U20","LIN_EN",G,"LIN_WAKE","","LOGIC_SENSE","V3V3")
    check("D13", "LIN_HOLD", "LIN_CHARGE")
    check("C30", "LIN_HOLD", G)
    pull("R47","V3V3","LIN_EN","10k")
    pull("R48","V3V3","LIN_CHARGE","33")
    pull("R403", "TX_EN_LIN", G)
    pull("R404", "LIN_TXD", "LIN_HOLD", "2.2k")
    check("D8", "LIN", "", G)
    check("C11", "LIN", G)
    assert nodes["LIN"] == {("J5", "1"), ("U8", "6"), ("D8", "1"),
                            ("C11", "1"), ("JP4", "2")}
    check("JP4", "LIN_BIAS", "LIN")
    check("R406", "LIN_D", "LIN_BIAS")
    assert parts["R406"]["mpn"] == "1k 1% 2W 2512"
    assert "2512" in parts["R406"]["footprint"] and parts["R406"]["value"] == "1k"
    check("D9", veh, "", "LIN_D")
    assert parts["D9"]["mpn"] == "BAV70"
    assert nodes["LIN_D"] == {("D9", "3"), ("R406", "1")}
    assert nodes["LIN_BIAS"] == {("R406", "2"), ("JP4", "1")}
    assert nodes[B] == {("J1", "1"), ("F1", "1")}
    f, r = "VBAT_FUSED", "EF_RTN"
    check("F1", B, f)
    check("D2", f, G)
    check("C12", f, G)
    check("D1", veh, G)
    check("U13", f, f, "EF_UV", "", "EF_OV", r, "", r, G, "", "EF_ILIM",
          "EF_DVDT", "", "", veh, veh, r)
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
    check("JP5","USB_VBUS","USB_FEED")
    check("Q5", "USB_GATE", "USB_FEED", "USB_SW")
    assert nodes["USB_FEED"] == {("JP5","2"), ("Q5","2"), ("C21","2")}
    assert parts["U15"]["pins"] == {"1": "USB_SW", "2": "USB_GND", "4": G, "6": "VUSB_ISO"}
    check("D11", P, "VUSB_ISO")
    assert [parts[r]["mpn"] for r in ("Q5", "U15", "D11")] == ["AO3401A", "B0509S-3WR2", "B5819W SL"]
    assert nodes["USB_SW"] == {("Q5", "3"), ("C20", "1"), ("U15", "1")}
    assert nodes["VUSB_ISO"] == {("U15", "6"), ("C22", "1"), ("R27", "1"),
                                 ("R28", "1"), ("D11", "2")}
    assert parts["J7"]["mpn"] == "DM3AT-SF-PEJM5"
    assert nodes["SD_DETECT"] == {("J7","9"),("R16","1"),("D4","1"),("R44","1")}
    pull("R44","SD_DETECT","SD_CD_CPU","2.2k")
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


def check_interlock():
    """Ideal 74HC123 table 3 edges. Inputs are sampled after propagation.

    Times in milliseconds use illustrative K endpoints, no tolerance claim.
    Check release with both possible heartbeat levels, missed supervision,
    retriggering, the four independent gates and an asynchronous reset.
    """
    for width in (8.1, 9.9):
        for initial in (False,True):
            previous, cleared, arm_to, until = initial, True, -1, -1

            def step(now, ok, heart, mask):
                nonlocal previous, cleared, arm_to, until
                if not ok:
                    arm_to = until = -1
                else:
                    # A1=0, B1=heart. A reset release with B1 high
                    # can trigger stage 1 but A2=heart then inhibits stage 2.
                    if heart and (cleared or not previous):
                        arm_to = now + width
                    if previous and not heart and arm_to > now:
                        until = now + width
                previous, cleared = heart, not ok
                return mask if until > now else 0

            assert step(0,False,initial,15) == 0
            assert step(20,True,initial,15) == 0
            assert step(40,True,initial,15) == 0
            assert step(41,True,False,15) == 0
            for mask in range(16):
                t = 43 + mask * 3
                step(t,True,True,mask)
                assert step(t+1.5,True,False,mask) == mask
            assert step(92,True,True,15) == 15
            assert step(100,True,True,15) == 0
            assert step(110,True,False,15) == 0
            assert step(112,True,True,15) == 0
            assert step(113.5,True,False,15) == 15
            assert step(114,False,False,15) == 0
            assert step(115,False,True,15) == 0
            assert step(135,True,True,15) == 0
            # Retained-high release followed by a falling edge is a trigger.
            assert step(136,True,False,15) == 15
            assert step(147,True,False,15) == 0


def reverse():
    # A reverse-connected J1 leaves VEH_OUT low after discharge. In the
    # alternate-power case the processor and CAN remain live behind D12.
    results = Counter()
    for a,b,c,lin,usb,bench,bias,bond in product((False,True), repeat=8):
        logic_live = usb and bench
        risk = ("short" if bond else "bias" if lin and bias else
                "signals" if a or b or c or lin else "alone")
        results[risk] += 1
        if logic_live:
            results["powered_" + risk] += 1
    assert sum(results[r] for r in ("short","bias","signals","alone")) == 256
    assert sum(results["powered_"+r] for r in ("short","bias","signals","alone")) == 64
    return results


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
    check_interlock()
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
    return f"""# Rev I wiring fault review

**Arbitrary miswiring can still damage the board, wiring or another node.** J1.4 connects directly to logger ground. A positive lead there and any other conductive return to chassis form a short outside both F1 and U13. Fuse the positive feed at its source. Keep the enclosure, antenna hardware and the USB shell isolated from unintended returns. Leave JP4 open on a vehicle network. Check the [wire map](../HARNESS.md) and continuity before powering anything.

This is a static review of the saved Rev I board. Reproduce with `kicad-python gen/fault_screen.py`. The script compares all numbered pads and component values to the design manifest, then independently checks port assignments, bus loads, return paths, bias and USB domains. It also rejects routed tracks or zones assigned to named no-connects. It cannot detect every unintended physical connection. Run copper and schematic checks separately and verify an assembled sample. No live faults or environmental tests have been performed.

## Transmit interlock

The independent pad contract and [Nexperia table 3](https://assets.nexperia.com/documents/data-sheet/74HC_HCT123.pdf#page=5) edge simulation exercise both static heartbeat states on release, a 3 ms heartbeat, all 16 request masks, lost edges and asynchronous clear. A constant GPIO does not sustain TX_PERMIT. A high retained through reset followed by a falling edge can produce one window. Hold all requests low until an operator arms the intended channels. See [startup](STARTUP.md) for timing assumptions and failure cases.

## Reversed battery and alternate returns

The input path is J1.1 → F1 → VBAT_FUSED → U13 → VEH_OUT → D12 → VIN_PROTECTED. The [TPS26600 data sheet, §§9.3.3 and 9.3.5](https://www.ti.com/lit/ds/symlink/tps2660.pdf) describes reverse blocking. RTN and its exposed pad must stay separate from GND. D2 is bidirectional and C12 is nonpolar on the fused side. This protects the downstream supply path when J1 is reversed. It cannot disconnect J1.4.

With +16 V accidentally on J1.4 and chassis on J1.1, logger GND rises to **+16 V relative to chassis** if there is no second hard return. A vehicle line at 0 to 16 V then presents −16 to 0 V to the logger. One line at 2.5 V appears at −13.5 V. The shift alone leaves a pair's differential voltage unchanged. A second independent −16 V source relative to chassis can instead put −32 V across a line protector, beyond its standoff.

The 256 cases below combine all connected/disconnected subsets of J2–J5, USB present or absent, JP5 open or closed, JP4 open or closed and an extra chassis bond present or absent. Connected plugs use the intended wire order. In 64 cases USB and JP5 keep the logic and CAN powered. After discharge, U16 should clear both heartbeat stages and disable every transmitter. This truth-table screen assumes valid logic rails and a discharged VEH_OUT. It cannot establish leakage, delays, behavior during a ground shift or survival.

| Highest-priority path with J1 reversed | Cases | Consequence |
| --- | ---: | --- |
| Extra hard return | {rev['short']} | Direct positive-to-chassis short through logger ground regardless of USB state. |
| LIN present, JP4 closed, no extra bond | {rev['bias']} | A low external LIN line can draw current through D1, D9 and R406 even if U13 is off. CAN lines can be connected too. |
| Signal lines present, no external bias path or extra bond | {rev['signals']} | No dedicated signal-ground wire. Off-state transceiver currents, protection devices and remote nodes still couple the two systems. |
| J2–J5 absent and no extra bond | {rev['alone']} | U13 should block the reversed input. USB should not complete the return, even while it powers the logger. |

- **USB**. J6 ground contacts and shell are on USB_GND. Two components span USB and logger nets, the [ADuM3160](https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf) for data and the isolated converter U15 for power. This checks logical separation only. Chassis contact between USB and logger GND, for example, defeats the separation. Normal cable reversal uses duplicated D+/D− contacts. Battery on USB contacts, a custom miswired cable or reversed VBUS is outside this protection.
- **USB supply**. JP5 open disconnects Q5 from VBUS. Closing it connects the isolated supply to VIN_PROTECTED through D11. D12 blocks the forward path from this shared rail back to U13 even if the eFuse remains on. The [input screen](INPUT.md) covers stored charge and diode leakage. Test both connection orders, host turn-off and light-load handover with an isolated fixture.
- **LIN**. U8 and JP4 take vehicle power before D12. Check injection via U8 signal pins when the processor is USB powered. Keep GPIO4 and all requests low, GPIO1 high impedance and JP4 open with J1 absent. There is no bench LIN supply from USB.
- **Other returns**. TP1, ESP32 ground and all four bus transceivers share GND. Treat the [external antenna connector](https://datasheet.lcsc.com/datasheet/pdf/91526386e499bed82a740e5aa2bd91c0.pdf?productCode=C49164661) outer conductor, coax and mounting nut as potential GND paths and measure the installed assembly. Isolate mounting hardware, casework and cable shields. A grounded probe can create the same fault. The PCB mounting holes have no assigned net. Test points do not tolerate automotive supply miswiring by design.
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

**JP4 open** breaks the external pull-up path. U8 retains its internal pull-up in normal and standby modes. **JP4 closed** connects VEH_OUT → [D9](https://assets.nexperia.com/documents/data-sheet/BAV70.pdf) → R406 → LIN. R406 is specified as {resistor}. The numbers below bound only resistor current and heat with 990 Ω minimum, zero forward drop and fixed endpoint voltages. They exclude the on-chip driver, source transients and any stored charge.

| Assumption | External bias branch when closed |
| --- | --- |
| +16 V rail and +16 V LIN | No forward voltage available |
| +16 V rail and grounded LIN | {current(16)} |
| +16 V rail and −16 V LIN, independent sources | {current(32)} |
| Reversed J1, logger ground at +16 V relative to grounded LIN, discharged rail | Up to {current(16)} through the [D1](https://www.vishay.com/docs/88751/ss32.pdf) ground-to-rail clamp and D9 |

The opposing-source case needs more than 1 W of **derated** capability at the actual pad temperature. Verify exact fitted rating, copper area and temperature rise. Hot plugging, stored rail energy and arbitrary chained faults can exceed these assumptions. The reversed-battery bias path can disturb another node even if R406 survives.

### Remaining validation

Keep the card out during power-fault tests. A falling VEH_OK inhibits transmission and requests a stop. There is no guaranteed write time after power loss.\n\nInspect the assembled insulation and connector polarity with every harness disconnected. Check continuity to chassis, antenna, mounting hardware and USB shell with the enclosure closed. Use isolated, current-limited dummy loads and instrumentation for subsequent bench characterization. Verify startup and off-state leakage, source fuse coordination, transceiver and resistor temperatures, alternate returns, repeat mating and recovery. Never perform fault injection on a vehicle, a host computer or a connected network. Exclude combinations beyond device limits from powered tests.
"""


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    result = report()
    target = ROOT / "review" / "FAULTS.md"
    target.parent.mkdir(exist_ok=True)
    target.write_text(result)
    print("Rev I fault screen passed topology checks. See review/FAULTS.md for limits.")
