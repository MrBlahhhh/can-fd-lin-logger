#!/usr/bin/env python3
"""Check the function drawings against the design, a fresh KiCad export and their own wire geometry."""
import argparse
from collections import defaultdict
import json
from math import isfinite
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def compare(source, expected, actual):
    errors = [f"{k} expected {expected.get(k, '<missing>')!r}, got {actual.get(k, '<missing>')!r}"
              for k in sorted(set(expected) | set(actual)) if expected.get(k) != actual.get(k)]
    if errors:
        raise ValueError(f"{source} mismatch ({len(errors)}): " + "; ".join(errors[:12]))


def expected_design():
    parts = json.loads((ROOT / "design.json").read_text(encoding="utf-8"))["parts"]
    values = {p["ref"]: p["value"] for p in parts}
    pins = {f"{p['ref']}.{pin}": net for p in parts for pin, net in p["pins"].items()}
    if (len(parts), len(values), len(pins)) != (121, 121, 411):
        raise ValueError("Expected the Rev D design with 121 parts and 411 pins")
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "netlist.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", str(xml), str(ROOT / "bus-logger.kicad_sch")], check=True)
        tree = ET.parse(xml)
    got_values, got_pins = {}, {}
    for comp in tree.findall("./components/comp"):
        ref = comp.attrib["ref"]
        if ref in got_values:
            raise ValueError(f"Duplicate KiCad reference {ref}")
        got_values[ref] = comp.findtext("value")
    for net in tree.findall("./nets/net"):
        name = net.attrib["name"]
        for node in net.findall("node"):
            key = f"{node.attrib['ref']}.{node.attrib['pin']}"
            if key in got_pins:
                raise ValueError(f"Duplicate KiCad pin {key}")
            nc = name.startswith("unconnected-(") and node.get("pintype", "").endswith("no_connect")
            got_pins[key] = "" if nc else name
    compare("KiCad parts", values, got_values)
    compare("KiCad nets", pins, got_pins)
    return values, pins


def point(x, y):
    xy = float(x), float(y)
    if not all(map(isfinite, xy)):
        raise ValueError(f"Invalid terminal or wire position {xy}")
    return xy


def check_geometry(sheet, terminals, ports, wires, dots, fragments):
    """Split at real contact points. A crossing without a vertex or dot is not a junction."""
    graph = defaultdict(set)
    contacts = defaultdict(set)
    for xy, keys in terminals.items():
        contacts[xy].update(keys.values())
    for xy, net in ports:
        contacts[xy].add(net)
    segments = []
    for points, net in wires:
        if len(points) < 2:
            raise ValueError(f"{sheet} short polyline {net} {points}")
        for xy in points:
            contacts[xy].add(net)
        for a, b in zip(points, points[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                raise ValueError(f"{sheet} diagonal wire {net} {a} to {b}")
            if a != b:
                segments.append((min(a, b), max(a, b), net))

    vertices = set(contacts) | set(dots)
    for (x1, y1), (x2, y2), net in segments:
        hits = sorted((x, y) for x, y in vertices if x1 <= x <= x2 and y1 <= y <= y2)
        for xy in hits:
            contacts[xy].add(net)
        for a, b in zip(hits, hits[1:]):
            graph[a].add(b)
            graph[b].add(a)

    port_points = {xy for xy, _ in ports}
    issues = []
    for xy in sorted(vertices):
        nets = contacts[xy]
        name = f"{sheet} {xy} {' '.join(terminals.get(xy, {}))}"
        if len(nets) != 1:
            issues.append(f"{name} conflicting nets or stray dot {sorted(nets)}")
            continue
        net = next(iter(nets))
        if xy in dots and dots[xy] != net:
            issues.append(f"{name} {net} junction marked {dots[xy]}")
        if not net:
            if graph[xy] or xy in dots or xy in port_points:
                issues.append(f"{name} wired NC terminal")
        elif len(graph[xy]) == 1 and xy not in terminals and xy not in port_points:
            issues.append(f"{name} dangling {net} wire")
        elif len(graph[xy]) >= 3 and xy not in dots:
            issues.append(f"{name} {net} junction needs a dot")
    if issues:
        raise ValueError("\n".join(issues))

    # Each physical island must reach a real pin. Only labelled islands may
    # connect by name, whether separated across sheets or on one drawing.
    while vertices:
        start = vertices.pop()
        net = next(iter(contacts[start]))
        if not net:
            continue
        group = {start}
        pending = [start]
        while pending:
            for adjacent in graph[pending.pop()] & vertices:
                vertices.remove(adjacent)
                group.add(adjacent)
                pending.append(adjacent)
        attached = sorted(key for xy in group for key in terminals.get(xy, {}))
        if not attached:
            raise ValueError(f"{sheet} {net} near {min(group)} has no component terminal")
        fragments[net].append((sheet, attached, bool(group & port_points)))


def check_html(path, values, pins):
    drawn, assigned = {}, {}
    fragments = defaultdict(list)
    count = 0
    svgs = re.findall(r"<svg\b.*?</svg>", path.read_text(encoding="utf-8"), re.S)
    for i, source in enumerate(svgs):
        root = ET.fromstring(source)
        if not root.findall(".//*[@data-ref]"):
            continue  # Overview, icons.
        count += 1
        sheet = root.get("aria-label") or root.get("id") or f"SVG {i}"
        terminals, ports, wires, dots = defaultdict(dict), [], [], {}
        for group in root.findall(".//*[@data-ref]"):
            ref, value = group.attrib["data-ref"], group.attrib["data-value"]
            labels = ["".join(t.itertext()).strip() for t in group.iter("text")
                      if "ref" in t.get("class", "").split()]
            if ref not in labels or drawn.setdefault(ref, value) != value:
                raise ValueError(f"{sheet} {ref} inconsistent value or printed reference {labels}")
            nodes = group.findall(".//circle[@data-pin]")
            if not nodes:
                raise ValueError(f"{sheet} {ref} has no pins")
            if any("ic" in rect.get("class", "").split() for rect in group.iter("rect")):
                numbers = [pin.strip() for t in group.iter("text") if "pn" in t.get("class", "").split()
                           for pin in "".join(t.itertext()).split(",")]
                expected = [n.attrib["data-pin"] for n in nodes]
                if numbers != expected:
                    raise ValueError(f"{sheet} {ref} printed pins {numbers} differ from {expected}")
            for node in nodes:
                attr = node.attrib
                key = f"{ref}.{attr['data-pin']}"
                if key in assigned:
                    raise ValueError(f"{sheet} duplicate pin {key}")
                xy = point(attr["cx"], attr["cy"])
                assigned[key] = terminals[xy][key] = attr["data-net"]
        if len(root.findall(".//*[@data-pin]")) != sum(map(len, terminals.values())):
            raise ValueError(f"{sheet} pin outside a named symbol")
        for node in root.iter():
            attr = node.attrib
            cls = attr.get("class", "").split()
            if "data-port" in attr:
                net = attr["data-port"]
                for t in node.iter("text"):
                    expected = {"V3V3": "3.3 V", "V5": "5 V"}.get(net, net)
                    if "".join(t.itertext()).strip() not in (net, expected):
                        raise ValueError(f"{sheet} {net} port labelled {t.text!r}")
                ports.append((point(attr["data-x"], attr["data-y"]), net))
            if node.tag == "circle" and "dot" in cls:
                dots[point(attr["cx"], attr["cy"])] = attr["data-net"]
            if node.tag == "polyline" and ("data-net" in attr or "w" in cls):
                coords = re.split(r"[,\s]+", attr["points"].strip())
                if len(coords) % 2 or not attr.get("data-net"):
                    raise ValueError(f"{sheet} invalid wire {attr}")
                wires.append(([point(x, y) for x, y in zip(coords[::2], coords[1::2])], attr["data-net"]))
            if "transform" in attr and any(
                    {"data-pin", "data-port", "data-net"} & set(n.attrib) for n in node.iter()):
                raise ValueError(f"{sheet} transformed electrical geometry is not supported")
        check_geometry(sheet, terminals, ports, wires, dots, fragments)
    compare("Drawn parts", values, drawn)
    compare("Drawn nets", pins, assigned)
    for net, groups in fragments.items():
        missing = [f"{sheet} {', '.join(keys)}" for sheet, keys, labelled in groups if not labelled]
        if len(groups) > 1 and missing:
            raise ValueError(f"{net} has disconnected unlabelled pins on " + ", ".join(missing))
    print(f"Checked {count} function drawings against design.json and KiCad, "
          f"{len(drawn)} parts, {len(assigned)} pins ({list(assigned.values()).count('')} NC), "
          f"{len(fragments)} named nets with wire and port continuity.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", nargs="?", type=Path, default=ROOT / "review/schematic.html")
    try:
        check_html(parser.parse_args().html, *expected_design())
    except (ValueError, KeyError, ET.ParseError) as exc:
        parser.error(str(exc))
