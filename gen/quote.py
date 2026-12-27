"""Build two quote-only packages. Run with kicad-python after gen/check.sh."""
from collections import Counter
import csv
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import pcbnew as k

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
BOARD = ROOT / "bus-logger.kicad_pcb"
REVIEW = ROOT / "review"
# Offset from footprint origin to the F.Fab body center in KiCad board mm.
CENTERS = {"U1": (2.55, -1.8), "U2": (2.58, .14),
           **{f"J{i}": (1.75*(n-1), 3.4) for i,n in enumerate([4,3,3,3,2], 1)},
           **{f"JP{i}": (1.27, 0) for i in range(1,5)}}


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(path, header, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def export(kind, source, dest, *options):
    subprocess.run(["kicad-cli", "pcb", "export", kind, *options, "-o", str(dest),
                    str(source)], check=True, stdout=subprocess.DEVNULL)


def paste(source, dest):
    dest.mkdir()
    export("gerbers", source, dest, "-l", "F.Paste", "--no-netlist")
    layer, = dest.glob("*.gtp")
    data = layer.read_text()
    assert "%FSLAX46Y46*%" in data and "%MOMM*%" in data and "G36*" not in data
    hits = Counter((int(x),int(y)) for x,y in re.findall(r"X(-?\d+)Y(-?\d+)D03\*",data))
    assert hits.total() == data.count("D03*")
    return layer, hits


def position(r):
    ref = r["Ref"]
    dx,dy = CENTERS.get(ref, (0,0))
    # The position export and Gerbers share KiCad's absolute origin, Y up.
    return (ref, f'{float(r["PosX"])+dx:.4f}mm', f'{float(r["PosY"])-dy:.4f}mm',
            "Top", f'{float(r["Rot"])%360:g}')


def build(tmp):
    rows = read(REVIEW/"parts-estimate-20261227.csv")
    fit = {ref:r for r in read(REVIEW/"bom.csv") if r["Fit"]=="fit"
           for ref in r["References"].split()}
    refs = [ref for r in rows for ref in r["References"].split()]
    assert len(set(r["JLC code"] for r in rows)) == len(rows) == 43
    assert len(refs) == len(fit) == 117 and set(refs) == set(fit)
    module, = (r for r in rows if r["References"] == "U3")
    assert module["Catalog model"] == fit["U3"]["Manufacturer part or specification"] == "ESP32-S3-WROOM-1U-N16R8"
    assert module["JLC code"] == "C3013946"
    for r in rows:
        if "U6" in r["References"].split():
            assert r["References"] == "U6" and r["JLC code"] == "C38695"
            assert r["Catalog model"] == "TJA1051T/3/1J"
        if {"U5","U7"} & set(r["References"].split()):
            assert r["Catalog model"] == "MCP251863T-E/9PX" and r["JLC code"] == "C20295647"
    for r in rows:
        group = [fit[ref] for ref in r["References"].split()]
        assert len(group) == int(r["Each"])
        assert len({(p["Footprint"],p["Manufacturer part or specification"]) for p in group}) == 1
    export("pos", BOARD, tmp/"pos.csv", "--format","csv","--units","mm","--exclude-dnp")
    placements = read(tmp/"pos.csv")
    assert len(placements) == len(fit) and {p["Ref"] for p in placements} == set(fit)
    for p in placements:
        assert p["Side"]=="top" and fit[p["Ref"]]["Footprint"].split(":")[-1] == p["Package"]
    # Plot all fabrication layers and drills exactly once from the unmodified PCB.
    common = tmp/"common"
    common.mkdir()
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    export("gerbers", BOARD, common, "-l", layers, "--no-netlist")
    export("drill", BOARD, common, "--excellon-separate-th", "--excellon-units", "mm",
           "--excellon-oval-format", "route")
    files = sorted(p for p in common.iterdir() if p.suffix != ".gbrjob")
    assert len(files)==11 and {p.suffix for p in files} == {
        ".g1",".g2",".gtl",".gbl",".gts",".gbs",".gto",".gbo",".gm1",".drl"}
    full, hits = paste(BOARD, tmp/"full-paste")
    # Only the paste plot comes from this disposable copy. Preserve every U3 land and via.
    pcb = k.LoadBoard(str(BOARD))
    # Confirm the original logo exported to the actual back silk. Check plots
    # for unwanted center mask or paste flashes on the /9PX packages.
    back, = common.glob("*.gbo")
    assert back.read_text().count("G36*") >= 58
    mask, = common.glob("*.gts")
    data = mask.read_text()
    openings = [(int(x),int(y)) for x,y in re.findall(r"X(-?\d+)Y(-?\d+)D03\*",data)]
    assert len(openings) == data.count("D03*") and "G36*" not in data
    for ref in ("U5","U7"):
        at = pcb.FindFootprintByReference(ref).GetPosition()
        for x,y in [*openings,*hits]:
            assert max(abs(x-at.x),abs(y+at.y)) > k.FromMM(1.65), ref
    module = pcb.FindFootprintByReference("U3")
    assert module.GetValue() == "ESP32-S3-WROOM-1U-N16R8"
    u3 = Counter((p.GetPosition().x, -p.GetPosition().y)
                 for p in module.Pads() if p.GetLayerSet().Contains(k.F_Paste))
    assert u3.total()==49 and hits.total()==403 and u3 <= hits
    pcb.Remove(module)
    copy = tmp/BOARD.name
    assert k.SaveBoard(str(copy), pcb)
    omit, remaining = paste(copy, tmp/"omit-paste")
    assert remaining == hits - u3 and remaining.total()==354 and not (u3 & remaining)

    for manual, layer in [(False, full), (True, omit)]:
        name = "rev-d-fit-U3-yourself" if manual else "rev-d-full"
        out = tmp/name
        out.mkdir()
        selected = [r for r in rows if not manual or r["References"]!="U3"]
        bom = [(r["Catalog model"], ",".join(r["References"].split()),
                fit[r["References"].split()[0]]["Footprint"].split(":")[-1], r["JLC code"])
               for r in selected]
        cpl = [position(p) for p in placements if not manual or p["Ref"]!="U3"]
        assert {ref for b in bom for ref in b[1].split(",")} == {p[0] for p in cpl}
        assert len(cpl)==117-manual and len(bom)==43-manual
        write(out/"BOM.csv", ["Comment","Designator","Footprint","LCSC Part #"], bom)
        write(out/"CPL.csv", ["Designator","Mid X","Mid Y","Layer","Rotation"], cpl)
        with ZipFile(out/"Gerbers.zip","w",ZIP_DEFLATED) as z:
            for p in files+[layer]:
                z.write(p,p.name)
        note = ("Leave U3 COMPLETELY BARE. No U3 paste, placement or solder. Owner fits U3."
                if manual else "Populate U3, Espressif ESP32-S3-WROOM-1U-N16R8, C3013946.")
        (out/"README.txt").write_text(f"""Rev D logger • quote only • 5 bare, assemble 2 • 4 layers • top assembly
{note}
Use the inner Gerbers.zip for PCB geometry and the matching BOM.csv and CPL.csv.
Check stencil treatment, via-in-pad processing, rotations, polarity, THT placement,
stock and all matched models before approving production. Leave JP1-JP4 open.
U6 must be NXP TJA1051T/3/1J with a VIO pin, SO8. J3 is Classical CAN only.
U5 and U7 VQFN centers must remain insulated. No center land, paste or exposed vias.
Keep 3.3 V GPIO47/48. No N16R16VA module substitution.
See COST.md for unresolved sourcing and assembly details. No substitutions approved.
""")
        bundle = BUILD/(name+".zip")
        with ZipFile(bundle,"w",ZIP_DEFLATED) as z:
            for p in sorted(out.iterdir()):
                z.write(p,p.name)
            z.write(REVIEW/"COST.md","COST.md")
        print(f"{bundle}: {len(bom)} lines, {len(cpl)} placements, {(remaining if manual else hits).total()} paste flashes")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    BUILD.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=BUILD) as temp:
        build(Path(temp))
