"""Read back the distributed Rev H assemblies, independent of KiCad's export process."""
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


def inspect(directory, name, omit):
    files = unpack(directory / (name + ".zip"))
    assert set(files) == {"BOM.csv", "CPL.csv", "Gerbers.zip", "COST.md", "README.txt"}
    assert files["COST.md"].splitlines() == (ROOT / "review/COST.md").read_bytes().splitlines()
    assert b"Rev H" in files["README.txt"] and (b"Leave U3 and C15 bare" in files["README.txt"]) == bool(omit)
    parts = {p["ref"]: p for p in json.loads((ROOT / "design.json").read_bytes())["parts"]}
    assert len(parts) == 144 and "J7" not in parts
    assert parts["D12"]["pins"] == {"1": "VIN_PROTECTED", "2": "VEH_OUT"}
    quoted = rows((ROOT / "review/parts-estimate-rev-h-20261227.csv").read_bytes())
    expected = {ref: (r["JLC code"], r["Catalog model"], parts[ref]["footprint"].split(":")[-1])
                for r in quoted for ref in r["References"].split() if ref not in omit}
    bom, cpl = rows(files["BOM.csv"]), rows(files["CPL.csv"])
    assert len(bom) == 49 - len(omit) and len(cpl) == 140 - len(omit)
    ordered = [(ref, (r["LCSC Part #"], r["Comment"], r["Footprint"]))
               for r in bom for ref in r["Designator"].split(",")]
    assert len(ordered) == len(expected) and dict(ordered) == expected
    assert {r["Designator"] for r in cpl} == expected.keys()
    # Independent body centers in absolute board coordinates, +Y down.
    centers = {"JP5": (73.72, 21.68), "JP4": (85.77, 51), "U15": (80.7, 10.615),
               "U1": (15.54, 21.825), "U2": (15.54, 12.35)}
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
    thermal, = re.findall(r"%ADD(\d+)R,3\.300000X3\.300000\*%", paste)
    assert f"D{thermal}*\nX23000000Y-37000000D03*" in paste
    flashes = Counter((int(x), -int(y)) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)D03\*", paste))
    assert flashes.total() == paste.count("D03*") == (403 if omit else 454)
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

    for name in ("rev-h-full.zip", "rev-h-fit-U3-C15-yourself.zip"):
        a, b = contents(directory / name), contents(rebuilt / name)
        assert a.keys() == b.keys()
        for k in a:
            assert a[k] == b[k], (name, k)
        print(f"{name} matches freshly plotted manufacturing data and notes.")


def check(directory):
    full, all_paste = inspect(directory, "rev-h-full", set())
    reduced, less_paste = inspect(directory, "rev-h-fit-U3-C15-yourself", {"U3", "C15"})
    assert full == reduced and less_paste <= all_paste
    omitted = all_paste - less_paste
    # Locality check complements quote.py's exact footprint-pad subtraction.
    assert sum(n for (x, y), n in omitted.items()
               if 45_000_000 < x < 67_000_000 and 16_000_000 < y < 37_000_000) == 49
    assert sum(n for (x, y), n in omitted.items()
               if 0 < x < 8_000_000 and 12_000_000 < y < 23_000_000) == 2
    print("Shared copper, mask, silk, outline and drills match. U13 print and 51 omissions checked.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions to check the quote files")
    saved = ROOT / "release/Rev-H"
    check(saved)
    if len(sys.argv) > 1:
        rebuilt = Path(sys.argv[1])
        check(rebuilt)
        compare(saved, rebuilt)
