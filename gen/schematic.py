#!/usr/bin/env python3
"""Render design.json as a deterministic, single-sheet KiCad schematic.

Run python3 -B gen/schematic.py [--check] from the repository root.
--check additionally verifies exported connectivity with KiCad's own parser.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
import uuid
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
PROJECT = "bus-logger"
REV = "I"
GRID = 1.27  # pin and wire endpoints in 50 mil units


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'bus-logger/' + key))


def q(text):
    text = str(text)
    if any(ord(c) < 32 for c in text):
        raise ValueError(f"Control character in {text!r}")
    return json.dumps(text, ensure_ascii=False)


def xy(x, y):
    return f"{x * GRID:.3f} {y * GRID:.3f}"


def font(size, extra=""):
    return f"(effects (font (size {size} {size})) {extra})"


def field(name, value, x, y, hidden=False, size=1.27):
    return (f'(property {q(name)} {q(value)} (at {xy(x, y)} 0) '
            f'{font(size, "hide" if hidden else "")})')


def role(part, num):
    """ERC roles for the logger's intended wiring. Leave unspecified pads passive."""
    if num in part.get("types", {}):
        return part["types"][num]
    net = part["pins"][num]
    name = part.get("names", {}).get(num)
    value = part["value"]
    if name == "NC":
        return "no_connect"
    if part["ref"] == "J1" and num == "1":
        return "power_out"
    if part["ref"] == "F1":
        # Propagate the external source through the series fuse for KiCad ERC.
        return "power_in" if num == "1" else "power_out"
    if value.startswith("TPS26600"):
        # OUT pins 15 and 16 are one physical driver. Declare it only once.
        if name == "OUT":
            return "power_out" if num == "15" else "passive"
        if name == "IN":
            return "power_in"
        if name in ("UVLO", "MODE", "OVP", "SHDN"):
            return "input"
        if name in ("ILIM", "DVDT"):
            return "bidirectional"
        if name == "IMON":
            return "output"
        if name == "FLT":
            return "open_collector"
    if value.startswith("K78"):
        return {"IN": "power_in", "OUT": "power_out"}.get(name, "passive")
    if part["ref"] == "D12":
        return "power_out" if num == "1" else "power_in"
    if part["ref"] in ("Y1", "Y3"):
        return {"OE": "input", "OUT": "output", "VDD": "power_in"}.get(name, "passive")
    if part["ref"] == "J7" and name == "VDD":
        return "power_in"
    if part["ref"] in ("U16", "U17", "U18", "U19", "U20", "U21"):
        if name in ("VCC", "VDD"):
            return "power_in"
        if name == "RESET_N":
            return "open_collector"
        if name.endswith(("Y","Q","QN")):
            return "output"
        if name != "GND" and name not in ("CT","1C","2C","1RC","2RC") and net != "GND":
            return "input"
    if part["ref"] == "U3":
        if name == "VDD3V3":
            return "power_in"
        if re.fullmatch(r"(A_MISO|B_MISO_CPU|IRQ[123]_N|TWAI_RX|LIN_RX|VEH_MON|EN)", net):
            return "input"
        if re.fullmatch(r"([AB]_(SCK|MOSI)|CS[13]_REQ|TX_HEART|SD_CLK_SRC|LIN_TX|TWAI_TX|REQ[123]|LIN_WAKE|REQ_LIN)", net):
            return "output"
        # GPIO43 carries ROM TXD0 during startup, then reads the card switch.
        if net in ("USB_DM", "USB_DP", "BOOT_N", "SD_CD_CPU", "SD_CMD", "SD_D0"):
            return "bidirectional"
    if value == "MCP2518FD":
        if name == "VDD":
            return "power_in"
        if name in ("SDI", "SCK", "CS_N", "RXCAN", "OSC1"):
            return "input"
        if name in ("INT_N", "TXCAN", "OSC2"):
            return "output"
        if name == "SDO":
            return "tri_state"
    if value == "TJA1051T/3":
        return {"TXD":"input","VCC":"power_in","RXD":"output","VIO":"power_in",
                "S":"input"}.get(name, "passive")
    if value == "TLIN1029A-Q1":
        if name == "VSUP":
            return "power_in"
        if name in ("TXD", "EN"):
            return "input"
        if name == "RXD":
            return "output"
    if value in ("AO3400A", "AO3401A"):
        return {"G": "input"}.get(name, "passive")
    return "passive"


class Component:
    """One pin bank on each side. The optional 'types' map supplies ERC roles."""
    def __init__(self, part):
        self.part = part
        self.ref = part["ref"]
        self.symbol = "BL_" + self.ref
        self.prefix = self.ref.rstrip("0123456789")
        self.pins = list(part["pins"])
        if not self.pins or not all(self.pins) or not re.fullmatch(r"[A-Za-z]+[0-9]+", self.ref):
            raise ValueError(f"Check reference and pins on {self.ref}")
        if any(not isinstance(v, str) for v in part["pins"].values()):
            raise ValueError(f"Net on {self.ref} must be a string, empty for NC")
        for attr in ("names", "types"):
            if set(part.get(attr, {})) - set(self.pins):
                raise ValueError(f"{self.ref} has {attr} for absent pins")
        self.rows = (len(self.pins) + 1) // 2
        self.body = max(4, 2 + max((len(n) for n in part.get("names", {}).values()), default=0))
        self.icon = None
        if self.prefix == "TP" and len(self.pins) == 1:
            self.icon = "TP"
        if len(self.pins) == 2:
            if self.prefix in ("R", "C", "F", "SW"):
                self.icon = self.prefix
            if self.prefix == "D":
                names = tuple(part.get("names", {}).get(k) for k in self.pins)
                self.icon = {("K", "A"): "D", ("AC", "AC"): "TVS"}.get(names)
        if self.icon:
            self.body = 2
        self.end = self.body + max(3, 1 + max(map(len, self.pins)))
        self.half = (3 * self.rows + 2) // 2
        label = max(map(len, part["pins"].values()))
        self.width = max(2 * (self.end + 2 + (label * 9 + 9) // 10 + 4), len(part["value"]) + 5)
        self.height = self.half * 2 + 7

    def terminals(self):
        for i, num in enumerate(self.pins):
            side = -1 if i < self.rows else 1
            y = 3 * (i % self.rows) - (3 * (self.rows - 1)) // 2
            yield num, side, y

    def artwork(self):
        def line(*points, stroke=0.25):
            pts = " ".join(f"(xy {xy(*p)})" for p in points)
            return (f"      (polyline (pts {pts}) (stroke (width {stroke}) (type default)) "
                    "(fill (type none)))")

        def circle(x, y, radius):
            return (f"      (circle (center {xy(x, y)}) (radius {radius * GRID:.3f}) "
                    "(stroke (width 0.25) (type default)) (fill (type none)))")

        if self.icon == "C":
            for x in (-0.45, 0.45):
                yield line((x, -1.4), (x, 1.4), stroke=.38)
            if self.part.get("names", {}).get(self.pins[0]) == "+":
                yield line((-1.9, -1.0), (-1.0, -1.0))
                yield line((-1.45, -1.45), (-1.45, -.55))
        elif self.icon == "TVS":
            for x in (-1.3, 1.3):
                yield line((0, 0), (x, 1), (x, -1), (0, 0))
            yield line((-.5, -1.3), (0, -1), (0, 1), (.5, 1.3))
        elif self.icon == "D":
            # The two pins are explicitly K then A. Draw the cathode to the left.
            yield line((-1, 0), (1, 1), (1, -1), (-1, 0))
            if self.part["value"] in ("SS36", "B5819W"):
                yield line((-1.6, -.55), (-1.6, -1), (-1, -1), (-1, 1), (-.4, 1), (-.4, .55))
            elif self.part["value"] == "SMBJ18A":
                yield line((-1.5, -1.3), (-1, -1), (-1, 1), (-.5, 1.3))
            else:
                yield line((-1, -1), (-1, 1))
            if self.part["footprint"].startswith("LED_"):
                for x in (0, 1):
                    yield line((x, 1.4), (x - .9, 2.3), (x - .88, 1.85))
                    yield line((x - .9, 2.3), (x - .45, 2.28))
        elif self.icon == "TP":
            yield circle(0, 0, .8)
        elif self.icon == "SW":
            for x in (-1.2, 1.2):
                yield circle(x, 0, .3)
            yield line((-1.2, .3), (1.2, 1.1))
        else:
            h = .85 if self.icon else self.half
            yield (f'      (rectangle (start {xy(-self.body, h)}) (end {xy(self.body, -h)}) '
                   '(stroke (width 0.25) (type default)) (fill (type background)))')
            if self.icon == "F":
                yield line((-self.body, 0), (self.body, 0))

    def library(self, embedded=True):
        name = ("BusLogger:" if embedded else "") + self.symbol
        hide = "hide" if self.icon else ""
        yield f'  (symbol {q(name)} (pin_names (offset 0.7) {hide}) (in_bom yes) (on_board yes)'
        yield "    " + field("Reference", self.prefix, 0, self.half + 2)
        yield "    " + field("Value", self.part["value"], 0, -self.half - 2)
        yield f'    (symbol "{self.symbol}_0_1"'
        yield from self.artwork()
        yield '    )'
        yield f'    (symbol "{self.symbol}_1_1"'
        for num, side, y in self.terminals():
            label = self.part.get("names", {}).get(num) or "~"
            kind = role(self.part, num)
            if kind not in ("passive", "power_in", "power_out", "input", "output", "bidirectional",
                            "open_collector", "open_emitter", "tri_state", "no_connect"):
                raise ValueError(f"{self.ref}.{num} has unrecognized pin type {kind}")
            body = {"TP": .8, "C": .45, "D": 1, "TVS": 1.3, "SW": 1.5}.get(self.icon, self.body)
            yield (f'      (pin {kind} line (at {xy(side * self.end, -y)} {0 if side < 0 else 180}) '
                   f'(length {(self.end - body) * GRID:.4f}) (name {q(label)} {font(1.1)}) '
                   f'(number {q(num)} {font(1.0)}))')
        yield '    )'
        yield '  )'

    def instance(self, x, y):
        p = self.part
        ref = self.ref
        yield (f'  (symbol (lib_id "BusLogger:{self.symbol}") (at {xy(x, y)} 0) (unit 1) '
               f'(in_bom yes) (on_board yes) (dnp {"yes" if p.get("dnp") else "no"}) '
               f'(uuid {uid("symbol/" + ref)})')
        yield "    " + field("Reference", ref, x, y - self.half - 2, size=1.5)
        yield "    " + field("Value", p["value"], x, y + self.half + 2)
        for label, key in [("Footprint", "footprint"), ("MPN", "mpn")]:
            yield "    " + field(label, p.get(key, ""), x, y, hidden=True)
        for num in self.pins:
            yield f'    (pin {q(num)} (uuid {uid("pin/" + ref + "/" + num)}))'
        yield (f'    (instances (project "{PROJECT}" (path "/{uid("sheet")}" '
               f'(reference "{ref}") (unit 1)))))')
        for num, side, dy in self.terminals():
            net = p["pins"][num]
            key = f"{ref}/{num}"
            pin = xy(x + side * self.end, y + dy)
            if not net:
                yield f'  (no_connect (at {pin}) (uuid {uid("nc/" + key)}))'
                continue
            label = xy(x + side * (self.end + 2), y + dy)
            yield (f'  (wire (pts (xy {pin}) (xy {label})) (stroke (width 0) (type default)) '
                   f'(uuid {uid("wire/" + key)}))')
            align = "right" if side < 0 else "left"
            yield (f'  (global_label {q(net)} (shape passive) (at {label} {180 if side < 0 else 0}) '
                   f'(effects (font (size 1.12 1.12)) (justify {align})) (uuid {uid("net/" + key)}))')


def columns_for(name):
    """Arrange related parts together and repeat the column order across CAN channels."""
    if name == "CAN 2":
        return (
            ("Classical CAN via ESP32-S3 TWAI", "U6 C201 C203 C204"),
            ("Defaults", "R203 R204 Q3 R207"),
            ("Bus", "J3 D6"),
        )
    if name.startswith("CAN "):
        n = int(name[4:])
        return (
            ("CAN FD controller", f"U{n+8} C{n}02 R{n}01 R{n}02 Y{n} C{n}05 R{n}05"),
            ("Transceiver", f"U{n+4} C{n}01 C{n}03 C{n}04 R{n}03 R{n}04"),
            ("Bus", f"J{n+1} D{n+4} Q{n+1} R{n}07"),
        )
    return {
        "Power": (
            ("Input", "J1 F1 D2 C12 TP1 R29 R30"),
            ("eFuse", "U13 R19 R20 R21 R22 C13"),
            ("Protected supply", "D1 D10 C14 D12 C15 TP2"),
            ("5 V", "U1 C1 C2 TP3"),
            ("3.3 V", "U2 C3 C4 TP4 R1 D3"),
        ),
        "Core": (
            ("Processor", "U3 C5 C6 R23 R24 R25"),
            ("Control", "SW1 R2 C7 SW2 R3 R4 D4"),
            ("USB-C", "J6 R5 R6 R7 R8"),
            ("USB isolation", "U4 U14 R9 R10 C16 C17 C18 C19"),
            ("USB supply", "JP5 Q5 C21 R26 C20 U15 C22 R27 R28 D11"),
        ),
        "Storage": (
            ("microSD", "J7 C8 C9 R16 R44"),
            ("Data and CMD", "R11 R12 R13 R14 R15"),
        ),
        "Interlock": (
            ("Supply monitors", "U16 C23 R31 R32 U21 C31 R33 R43"),
            ("TX requests", "U17 C24 R34 R35 R36 R37"),
            ("Heartbeat", "U18 C25 R38 R39 C26 R42 C28"),
            ("SPI selects", "U19 C27 R40 R41"),
        ),
        "LIN": (
            ("Transceiver", "U8 C10 R17"),
            ("Wake and reset", "U20 C29 R18 R45 R46 R47"),
            ("TX gate and bias", "Q1 R403 R404 R48 D13 C30"),
            ("Bus", "J5 D8 C11 JP4 D9 R406"),
        ),
    }[name]


def layout(name, parts):
    by_ref = {c.ref: c for c in parts}
    columns = []
    for title, refs in columns_for(name):
        col = [by_ref.pop(ref) for ref in refs.split()]
        columns.append((max(c.width for c in col), sum(c.height for c in col), col, title))
    if by_ref:
        raise ValueError(f"Unplaced {name} parts: {sorted(by_ref)}")
    return sum(c[0] for c in columns) + 4, max(c[1] for c in columns) + 20, columns


def plan(groups):
    # Keep all three CAN channels side by side in the lower band.
    lower = [g for g in groups if g.startswith(("CAN ", "LIN"))]
    rows = []
    for band in ([g for g in groups if g not in lower], lower):
        sections = [(name, layout(name, groups[name])) for name in band]
        rows.append((max(block[1] for _, block in sections), sections))
    need_width = max(sum(a[0] for _, a in sections) + 4 * (len(sections)-1) for _, sections in rows)
    need_height = sum(size for size, _ in rows) + 5
    for paper, width, height in (("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)):
        w, h = int(width / GRID) - 32, int(height / GRID) - 84
        if need_width <= w and need_height <= h:
            return paper, w, h, rows
    raise ValueError("Circuits do not fit a single A0 sheet")


def text(key, title, x, y, size, centered=False):
    return (f'  (text {q(title)} (at {xy(x, y)} 0) '
            f'{font(size, "" if centered else "(justify left)")} (uuid {uid("text/" + key)}))')


def render(parts):
    components = [Component(p) for p in parts]
    if not parts or len({c.ref for c in components}) != len(parts):
        raise ValueError("At least one part required and all references must be unique")
    groups = {}
    for c in components:
        groups.setdefault(c.part["group"], []).append(c)
    paper, width, height, rows = plan(groups)
    yield '(kicad_sch (version 20230121) (generator eeschema)'
    yield f'  (uuid {uid("sheet")}) (paper "{paper}")'
    yield f'  (title_block (title "Dual CAN FD, Classical CAN and LIN logger") (rev "{REV}") (company "Geekopolis") (comment 1 "Design review"))'
    yield '  (lib_symbols'
    for c in components:
        yield from c.library()
    yield '  )'
    yield text("title", f"2 × CAN FD  /  CLASSICAL CAN  /  LIN     BUS LOGGER     ·     REV {REV}", 16, 18, 3.4)
    yield text("legend", "Circuit review     /     Identical labels connect across the sheet. Crossed pins are unused.", 16, 25, 1.6)
    y = 31
    section = 0
    pad_y = (height - sum(size for size, _ in rows) - 5 * (len(rows)-1)) // len(rows)
    for size, sections in rows:
        x = 16
        space_x = (width - sum(a[0] for _, a in sections) - 4 * (len(sections)-1)) // len(sections)
        for name, (w, _, cols) in sections:
            section += 1
            w += space_x
            h = size + pad_y
            yield (f'  (rectangle (start {xy(x, y)}) (end {xy(x+w, y+h)}) '
                   f'(stroke (width 0.24) (type default)) (fill (type none)) (uuid {uid("box/" + name)}))')
            yield text("section/" + name, f"{section:02d}     {name.upper()}", x + 4, y + 5, 2.1)
            xx = x + 2
            gap = space_x // len(cols)
            for col_width, col_height, col, title in cols:
                cx = xx + (col_width + gap) // 2
                yield text(f"column/{name}/{title}", title, cx, y + 12, 1.65, centered=True)
                step = min(10, (h - 20 - col_height) // len(col))
                yy = y + 18
                for c in col:
                    yield from c.instance(cx, yy + c.half + 3)
                    yy += c.height + step
                xx += col_width + gap
            x += w + 4
        y += size + pad_y + 5
    nets = set(n for p in parts for n in p["pins"].values() if n)
    yield text("summary", f"{len(parts)} components     /     {len(nets)} named nets", 16, height + 48, 1.8)
    yield text("source", "See HARNESS.md for plug orientation. Pin numbers match the footprint pads.", 16, height + 54, 1.4)
    yield text("defaults", "CAN termination is external. Leave JP4 and JP5 open. J1.4 is the only vehicle return. USB_GND is isolated.", 16, height + 60, 1.4)
    yield '  (sheet_instances (path "/" (page "1")))'
    yield ')'


def write(parts, path):
    # Embed all symbols for standalone viewing. Also emit the identical editable
    # library so KiCad can compare every cached symbol to the project library.
    data = "\n".join(render(parts)) + "\n"
    library = ["(kicad_symbol_lib (version 20230121) (generator kicad_symbol_editor)"]
    for p in parts:
        library.extend(Component(p).library(embedded=False))
    library.append(")")
    path.with_suffix(".kicad_sym").write_text("\n".join(library) + "\n", encoding="utf-8")
    (path.parent / "sym-lib-table").write_text(
        '(sym_lib_table (version 7)\n  (lib (name "BusLogger") (type "KiCad")\n'
        '    (uri "${KIPRJMOD}/bus-logger.kicad_sym") (options "") (descr "Bus logger"))\n)\n',
        encoding="utf-8")
    path.write_text(data, encoding="utf-8")


def check(parts, path):
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "schematic.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", str(xml), str(path)], check=True)
        tree = ET.parse(xml)
        if tree.findtext("./design/sheet/title_block/rev") != REV:
            raise ValueError("Exported revision does not match the generator")
        expected = {p["ref"]: (p["value"], p["footprint"], p.get("mpn", ""), bool(p.get("dnp")),
                              uid("symbol/" + p["ref"])) for p in parts}
        found = {c.get("ref"): (c.findtext("value"), c.findtext("footprint"),
                               c.findtext("fields/field[@name='MPN']", ""),
                               c.find("property[@name='dnp']") is not None, c.findtext("tstamps"))
                 for c in tree.findall("./components/comp")}
        if found != expected:
            raise ValueError(f"Component mismatch {set(found.items()) ^ set(expected.items())}")
        wanted = {(p["ref"], k): v for p in parts for k, v in p["pins"].items()}
        got = {}
        for net in tree.findall("./nets/net"):
            for node in net.findall("node"):
                key = node.get("ref"), node.get("pin")
                name = net.get("name")
                if key in got:
                    raise ValueError(f"Duplicate exported pin {key}")
                nc = node.get("pintype", "").endswith("no_connect") and name.startswith("unconnected-(")
                got[key] = "" if nc else name
        if got != wanted:
            raise ValueError(f"Pin mismatch {sorted(set(got.items()) ^ set(wanted.items()))[:20]}")
        print(f"Verified {len(found)} parts and {len(got)} pins in KiCad export", flush=True)
        report = Path(tmp) / "erc.txt"
        result = subprocess.run(["kicad-cli", "sch", "erc", "--exit-code-violations",
                                 "-o", str(report), str(path)])
        if result.returncode and report.is_file():
            print(report.read_text(encoding="utf-8"))
        result.check_returncode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    parts = json.loads((ROOT / "design.json").read_text(encoding="utf-8"))["parts"]
    path = ROOT / f"{PROJECT}.kicad_sch"
    write(parts, path)
    if args.check:
        check(parts, path)
