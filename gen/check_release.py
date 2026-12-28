"""Read back the distributed Rev I assemblies, independent of KiCad's export process."""
from collections import Counter
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def rows(data):
    return list(csv.DictReader(StringIO(data.decode("utf-8-sig"))))


def unpack(source):
    with ZipFile(source) as archive:
        assert not archive.testzip() and len(archive.namelist()) == len(set(archive.namelist()))
        return {name: archive.read(name) for name in archive.namelist()}


def fabrication(fab, paste, omit):
    """Check finished features from the Excellon tool table and Gerber flashes."""
    def read(suffix):
        data, = [v for k, v in fab.items() if k.endswith(suffix)]
        return data.decode()

    def flashes(data):
        assert "%FSLAX46Y46*%" in data and "%MOMM*%" in data
        definitions = dict(re.findall(r"%ADD(\d+)([^*]+)\*%", data))
        selected = None
        for row in data.splitlines():
            if re.fullmatch(r"D\d+\*", row):
                selected = definitions[row[1:-1]]
            match = re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*", row)
            if match:
                x, y = map(int, match.groups())
                yield (x, -y), selected

    drill = read("-PTH.drl")
    assert "METRIC" in drill
    tools = dict(re.findall(r"T(\d+)C([\d.]+)", drill))
    holes, slots = {}, set()
    for row in drill.splitlines():
        if re.fullmatch(r"T\d+", row):
            size = float(tools[row[1:]])
        point = re.fullmatch(r"(G0[01])?X([\d.]+)Y-([\d.]+)", row)
        if point:
            x, y = map(float, point.groups()[1:])
            if point[1]=="G00":
                start = x, y
            elif point[1]=="G01":
                assert start[0]==x
                slots.add((x, round((start[1]+y)/2,3), size, round(abs(start[1]-y)+size,3)))
            else:
                holes[x,y] = size
    assert slots == {(x,y,.6,length) for x in (67.18,75.82) for y,length in ((2.25,1.4),(6.43,1.7))}
    assert all(holes[p]==1.1 for p in ((72.45,21.68),(74.99,21.68),(84.5,67),(87.04,67)))
    assert all(holes[4.12,y]==.8 for y in (16.15,18.15))
    ep = {(x,y) for (x,y),d in holes.items() if d==.2 and 54<x<59 and 22<y<27}
    assert len(ep)==12
    grid = {(x,y):"R,0.900000X0.900000" for x in (55290000,56690000,58090000)
            for y in (23200000,24600000,26000000)}
    def center(data):
        return {(x,y):shape for (x,y),shape in flashes(data)
                if 54000000<x<59000000 and 22000000<y<27000000}
    assert center(read(".gts"))==grid and not center(read(".gbs"))
    assert center(paste)==({} if omit else grid)
    from math import hypot
    assert min(hypot(max(0,abs(a-x/1e6)-.45),max(0,abs(b-y/1e6)-.45))-.1
               for a,b in ep for x,y in grid) >= .14999
    stencil = dict(flashes(paste))
    for x in range(20725000,25275001,650000):
        for y in (50100000,55900000):
            assert stencil[x,y]=="R,0.450000X1.500000"
    assert not any(3000000<x<6000000 and 15000000<y<19000000 for x,y in stencil)


def inspect(directory, name, omit):
    files = unpack(directory / (name + ".zip"))
    assert set(files) == {"BOM.csv", "CPL.csv", "Gerbers.zip", "COST.md", "README.txt"}
    assert files["COST.md"].splitlines() == (ROOT / "review/COST.md").read_bytes().splitlines()
    assert b"Rev I" in files["README.txt"] and (b"Leave U3 bare" in files["README.txt"]) == bool(omit)
    parts = {p["ref"]: p for p in json.loads((ROOT / "design.json").read_bytes())["parts"]}
    assert len(parts) == 165 and "J7" in parts
    assert parts["D12"]["pins"] == {"1": "VIN_PROTECTED", "2": "VEH_OUT"}
    quoted = rows((ROOT / "review/parts-estimate-rev-i-20261228.csv").read_bytes())
    expected = {ref: (r["JLC code"], r["Catalog model"], parts[ref]["footprint"].split(":")[-1])
                for r in quoted for ref in r["References"].split() if ref not in omit}
    bom, cpl = rows(files["BOM.csv"]), rows(files["CPL.csv"])
    assert len(bom) == 53 - len(omit) and len(cpl) == 161 - len(omit)
    ordered = [(ref, (r["LCSC Part #"], r["Comment"], r["Footprint"]))
               for r in bom for ref in r["Designator"].split(",")]
    assert len(ordered) == len(expected) and dict(ordered) == expected
    assert {r["Designator"] for r in cpl} == expected.keys()
    # Independent body centers in absolute board coordinates, +Y down.
    centers = {"JP5": (73.72, 21.68), "JP4": (85.77, 67), "U15": (80.7, 10.615),
               "C15": (4.12, 17.15), "J7": (35.22, 9.45), "U1": (15.54, 21.825), "U2": (15.54, 12.35)}
    for r in cpl:
        ref = r["Designator"]
        p = parts[ref]
        assert r["Layer"] == "Top" and float(r["Rotation"]) == p["rotation"] % 360, ref
        x, y = centers.get(ref, (p["x"], p["y"]))
        if ref in ("J1", "J2", "J3", "J4", "J5"):
            x, y = x + 1.75 * (len(p["pins"]) - 1), y + 3.3
        assert (r["Mid X"], r["Mid Y"]) == (f"{x:.4f}mm", f"{-y:.4f}mm"), ref

    fab = unpack(BytesIO(files["Gerbers.zip"]))
    paste = fab.pop("bus-logger-F_Paste.gtp").decode()
    assert len(fab) == 11 and sorted(Path(p).suffix for p in fab) == sorted(
        ".gtl .gbl .g1 .g2 .gts .gbs .gto .gbo .gm1 .drl .drl".split())
    assert "%FSLAX46Y46*%" in paste and "%MOMM*%" in paste and "G36*" not in paste
    fabrication(fab, paste, omit)
    thermal, = re.findall(r"%ADD(\d+)R,3\.300000X3\.300000\*%", paste)
    assert f"D{thermal}*\nX23000000Y-53000000D03*" in paste
    flashes = Counter((int(x), -int(y)) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)D03\*", paste))
    assert flashes.total() == paste.count("D03*") == (462 if omit else 511)
    print(f"{name} verified with {len(bom)} codes, {len(cpl)} placements, {flashes.total()} paste flashes")
    return fab, flashes


def compare(directory, rebuilt):
    # Ignore ZIP metadata and KiCad's plot creation dates only.
    def contents(path):
        files = unpack(path)
        gerbers = unpack(BytesIO(files.pop("Gerbers.zip")))
        dates = rb"20\d\d-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[+-]\d\d:\d\d)?"
        files.update({k: re.sub(dates, b"TIMESTAMP", v) for k, v in gerbers.items()})
        return files

    for name in ("rev-i-full.zip", "rev-i-fit-U3-yourself.zip"):
        a, b = contents(directory / name), contents(rebuilt / name)
        assert a.keys() == b.keys()
        for k in a:
            assert a[k] == b[k], (name, k)
        print(f"{name} matches freshly plotted manufacturing data and notes.")


def check(directory):
    full, all_paste = inspect(directory, "rev-i-full", set())
    reduced, less_paste = inspect(directory, "rev-i-fit-U3-yourself", {"U3"})
    assert full == reduced and less_paste <= all_paste
    omitted = all_paste - less_paste
    # Locality check complements quote.py's exact footprint-pad subtraction.
    assert sum(n for (x, y), n in omitted.items()
               if 45_000_000 < x < 67_000_000 and 16_000_000 < y < 37_000_000) == 49
    assert sum(n for (x, y), n in omitted.items()
               if 0 < x < 8_000_000 and 12_000_000 < y < 23_000_000) == 0
    print("Shared copper, mask, silk, outline and drills match. U13 print and 49 omissions checked.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions to check the quote files")
    saved = ROOT / "release/Rev-I"
    check(saved)
    if len(sys.argv) > 1:
        rebuilt = Path(sys.argv[1])
        check(rebuilt)
        compare(saved, rebuilt)
