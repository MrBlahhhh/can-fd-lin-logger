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
PASTE = 511  # Flashes on the full build.
BOARD = ROOT / "bus-logger.kicad_pcb"
REVIEW = ROOT / "review"
# Offset from footprint origin to the F.Fab body center in KiCad board mm.
# J1-J5 use the fitted KEFA body, 9.2 mm deep with its pins 1.3 mm from the back.
# J7 uses the connector envelope, excluding the illustrated removable card.
CENTERS = {"C15": (0,1), "J7": (0,-.25), "U1": (2.54, -1.175), "U2": (2.54, 2.35), "U15": (-2.6, 7.615),
           **{f"J{i}": (1.75*(n-1), 3.3) for i,n in enumerate([4,3,3,3,2], 1)},
           **{f"JP{i}": (1.27, 0) for i in range(1,6)}}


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
    rows = read(REVIEW/"parts-estimate-rev-i-20261228.csv")
    fit = {ref:r for r in read(REVIEW/"bom.csv") if r["Fit"]=="fit"
           for ref in r["References"].split()}
    refs = [ref for r in rows for ref in r["References"].split()]
    assert len(set(r["JLC code"] for r in rows)) == len(rows) == 53
    assert len(refs) == len(fit) == 161 and set(refs) == set(fit)
    module, = (r for r in rows if r["References"] == "U3")
    assert module["Catalog model"] == fit["U3"]["Manufacturer part or specification"] == "ESPS3-32E-N16R8"
    assert module["JLC code"] == "C49164661"
    critical = {"D12": "C18905", "U16": "C42394092", "U17": "C5593",
                "U18": "C5597", "U19": "C6085", "JP5": "C492401", "JP4": "C492401",
                "C15": "C432311", "U20": "C42394092", "U21": "C132016",
                "Y1": "C2831465", "Y3": "C2831465", "J7": "C114218"}
    for r in rows:
        for ref in r["References"].split():
            if ref in critical:
                assert r["JLC code"] == critical[ref], ref
        if "U14" in r["References"].split():
            assert r["JLC code"]=="C284149" and r["Catalog model"].upper()=="ADUM3160BRWZ-RL"
        if "U6" in r["References"].split():
            assert r["References"] == "U5 U6 U7" and r["JLC code"] == "C38695"
            assert r["Catalog model"] == "TJA1051T/3/1J"
        if "U9" in r["References"].split():
            assert r["References"] == "U9 U11" and r["JLC code"] == "C626758"
            assert r["Catalog model"] == "MCP2518FDT-E/SL"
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
    # Confirm the original logo exported to the actual back silk.
    back, = common.glob("*.gbo")
    assert back.read_text().count("G36*") >= 58
    module = pcb.FindFootprintByReference("U3")
    assert module.GetValue() == "ESPS3-32E-N16R8"
    u3 = Counter((p.GetPosition().x, -p.GetPosition().y)
                 for p in module.Pads() if p.GetLayerSet().Contains(k.F_Paste))
    assert u3.total()==49 and hits.total()==PASTE and u3 <= hits, (u3.total(),hits.total(),u3-hits)
    c15 = pcb.FindFootprintByReference("C15")
    cap = Counter((p.GetPosition().x, -p.GetPosition().y)
                  for p in c15.Pads() if p.GetLayerSet().Contains(k.F_Paste))
    assert not cap and all(p.GetAttribute()==k.PAD_ATTRIB_PTH for p in c15.Pads())
    # Suppress only these paste apertures on the disposable copy. Keep
    # footprint ownership with the board in KiCad's Python bindings.
    for pad in module.Pads():
        layers = pad.GetLayerSet()
        if layers.Contains(k.F_Paste):
            layers.RemoveLayer(k.F_Paste)
            pad.SetLayerSet(layers)
    copy = tmp/BOARD.name
    assert k.SaveBoard(str(copy), pcb)
    omit, remaining = paste(copy, tmp/"omit-paste")
    assert remaining == hits - u3 and remaining.total()==PASTE-49 and not (u3 & remaining)

    for manual, layer in [(False, full), (True, omit)]:
        name = "rev-i-fit-U3-yourself" if manual else "rev-i-full"
        out = tmp/name
        out.mkdir()
        selected = [r for r in rows if not manual or r["References"] != "U3"]
        bom = [(r["Catalog model"], ",".join(r["References"].split()),
                fit[r["References"].split()[0]]["Footprint"].split(":")[-1], r["JLC code"])
               for r in selected]
        cpl = [position(p) for p in placements if not manual or p["Ref"] != "U3"]
        assert {ref for b in bom for ref in b[1].split(",")} == {p[0] for p in cpl}
        assert len(cpl)==161-manual and len(bom)==53-manual
        write(out/"BOM.csv", ["Comment","Designator","Footprint","LCSC Part #"], bom)
        write(out/"CPL.csv", ["Designator","Mid X","Mid Y","Layer","Rotation"], cpl)
        with ZipFile(out/"Gerbers.zip","w",ZIP_DEFLATED) as z:
            for p in files+[layer]:
                z.write(p,p.name)
        note = ("Leave U3 bare. No paste, placement or solder on U3. Owner fits U3."
                if manual else "Populate U3, DOIT ESPS3-32E-N16R8, C49164661.")
        (out/"README.txt").write_text(f"""Rev I logger • Standard PCBA quote • reflow profile verified • 4 layers • top assembly
{note}
Prefer JLC04161H-2116, 1.6 mm. The default JLC04161H-7628 is acceptable.
BOM of 28 Dec: U16/U20 C42394092, U21 C132016, R45 62k C23221.
Prototype for review only. Unverified reset behavior, thermal margins and EMC.
J1.4 is the only return. J2-J4.3 and J5.2 NC. Rev I firmware only.
Use the inner Gerbers.zip for PCB geometry and the matching BOM.csv and CPL.csv.
Check stencil treatment, via-in-pad processing, rotations, polarity, THT placement,
stock and all matched models before approving production. Leave JP4 and JP5 open.
U5, U6 and U7 must be NXP TJA1051T/3/1J with a VIO pin, SO8. J3 is Classical CAN only.
U15 is a 5 V to 9 V isolated module, pin 1 at the board edge next to J6.
U2 stands 17.5 mm tall. J1-J5 overhang the lower board edge.
GPIO47/48 are NC. D12 stripe at pad 1, VIN_PROTECTED. JP5 is for bench power only.
U13 pad 17 uses a 3.3 mm square print for 0.125 mm stencil and six peripheral
thermal vias. Inspect coverage and voids. U3 has nine 0.90 mm mask windows.
Keep all 12 interleaved 0.20 mm holes covered on both faces. Confirm drill class
and plug/fill treatment before CAM. Do not gang-open this pad.
Fit C15 (+ at pin 1) and other through-hole parts AFTER reflow. Keep J7 fitted.
Standard PCBA requested (Economic 255+/-5 C fixed exceeds U3/J7 250 C max).
Reflow target: SAC305 240-245 C peak (<=250 C max), 60-80 s >217 C, 90-120 s soak
(150-200 C), <=3 C/s ramp. U3 is MSL 3 (bake if floor life exceeded).
Check tooling rails and fiducials with overhang at both ends.
Confirm HRO front slots 0.60 x 1.40 and rear 0.60 x 1.70 mm finished sizes.
See COST.md for unresolved sourcing and assembly details. No substitutions approved.
""", encoding="utf-8", newline="\n")
        bundle = BUILD/(name+".zip")
        with ZipFile(bundle,"w",ZIP_DEFLATED) as z:
            for p in sorted(out.iterdir()):
                z.write(p,p.name)
            z.writestr("COST.md", (REVIEW/"COST.md").read_bytes())
        print(f"{bundle}: {len(bom)} lines, {len(cpl)} placements, {(remaining if manual else hits).total()} paste flashes")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    BUILD.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=BUILD) as temp:
        build(Path(temp))
