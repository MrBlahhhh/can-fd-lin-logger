#!/usr/bin/env python3
"""Raytrace the local board with KiCad 10.0.8. Run python3 gen/render.py [OUTDIR].

Only published model names from render-models.sha256 are fetched. The KiCad
packages3D collection credits its individual contributors in the STEP headers
(CC BY-SA 4.0 with KiCad library exception). USB-C is from KiCad's RoyalBlue54L
Feather demo. Espressif supplies the ESP32-S3-WROOM-1U. The mask colour is
illustrative. The tactile switches use an approximate mesh. U1/U2/U15 use local EVISUN case envelopes. U3 is shown as its WROOM equivalent, J1-J5 as the Phoenix headers.
"""
import hashlib
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
PCB = HERE.parent / "bus-logger.kicad_pcb"
CACHE = Path("/tmp/bus-logger-render")
MODULE = "RF_Module.3dshapes/ESP32-S3-WROOM-1U.step"
BUTTON = "Button_Switch_SMD.3dshapes/SW_Push_1P1T_XKB_TS-1187A.step"
USB = "Connector_USB.3dshapes/USB_C_Receptacle_HRO_TYPE-C-31-M-12.step"
EFUSE = "Package_SO.3dshapes/TSSOP-16-1EP_4.4x5mm_Pitch0.65mm_EP3.4x5mm.step"
KICAD = "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/10.0.8/"
URLS = {
    # Rev C's thermal-via footprint still references an older KiCad file name.
    EFUSE: KICAD + "Package_SO.3dshapes/HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm.step",
    MODULE: "https://www.espressif.com/sites/default/files/3dmodel/ESP32-S3-WROOM-1U%203D%20Model.STEP",
    USB: "https://gitlab.com/kicad/code/kicad/-/raw/10.0.8/demos/royalblue54L_feather/lib/3dmodels/"
         + USB.replace(".step", ".STEP"),
}
PREFIX = "${KICAD10_3DMODEL_DIR}/"


def model(item):
    name, sha = item
    dst = CACHE / "models" / name
    if dst.exists() and hashlib.sha256(dst.read_bytes()).hexdigest() == sha:
        return
    data = subprocess.check_output(["curl", "-fsSL", "--max-time", "90", "--retry", "2",
                                    URLS.get(name, KICAD + name)])
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"Model digest mismatch for {name}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)


# VRML uses tenths of an inch. KiCad reads triangulatable face sets.
def prism(shape, z, height, color):
    points = ", ".join(f"{x/2.54:.5f} {y/2.54:.5f} {h/2.54:.5f}"
                       for h in (z, z+height) for x, y in shape)
    n = len(shape)
    faces = [list(reversed(range(n))), list(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append([i, j, n+j, n+i])
    indices = " ".join(" ".join(map(str, face)) + " -1" for face in faces)
    return (f"Shape {{ appearance Appearance {{ material Material {{ diffuseColor {color} }} }} "
            f"geometry IndexedFaceSet {{ coord Coordinate {{ point [ {points} ] }} "
            f"coordIndex [ {indices} ] }} }}\n")


RADIAL = "Capacitor_THT.3dshapes/CP_Radial_D5.0mm_P2.00mm.step"


def rubycon_mesh():
    # Replace KiCad's generic 7 mm example with the nominal 5 x 11 mm can.
    body = [(1+2.5*math.cos(i*math.pi/24),2.5*math.sin(i*math.pi/24)) for i in range(48)]
    mesh = "#VRML V2.0 utf8\n" + prism(body, 0, 10.85, ".07 .08 .11")
    mesh += prism(body,10.85,.15,".67 .68 .69")
    # Light polarity stripe over the negative lead.
    stripe = [(1+2.51*math.cos(i*math.pi/24),2.51*math.sin(i*math.pi/24)) for i in range(-3,4)]
    mesh += prism(stripe,0,10.85,".65 .67 .68")
    for x in (0,2):
        mesh += prism([(x-.2,-.2),(x+.2,-.2),(x+.2,.2),(x-.2,.2)],-2,2.2,".65 .65 .62")
    return mesh


def button_mesh():
    body = [(-1.4,-2.4), (1.4,-2.4), (2.4,-1.4), (2.4,1.4),
            (1.4,2.4), (-1.4,2.4), (-2.4,1.4), (-2.4,-1.4)]
    cap = [(1.45*math.cos(i*math.pi/16), 1.45*math.sin(i*math.pi/16)) for i in range(32)]
    metal = ".51 .52 .55"
    mesh = "#VRML V2.0 utf8\n" + prism(body, 0, 1.25, ".08 .08 .08")
    mesh += prism(body, 1.25, .15, metal) + prism(cap, 1.4, .48, ".11 .11 .1")
    for x in (-2.5, 2.5):
        for y in (-1.875, 1.875):
            mesh += prism([(x-.7,y-.25), (x+.7,y-.25), (x+.7,y+.25), (x-.7,y+.25)], 0, .2, metal)
    return mesh


# Display colours only, on a temporary copy of the four-layer PCB.
STACK = """(stackup
 (layer "F.SilkS" (type "Top Silk Screen") (color "White"))
 (layer "F.Paste" (type "Top Solder Paste"))
 (layer "F.Mask" (type "Top Solder Mask") (color "#A3151DE6") (thickness 0.01))
 (layer "F.Cu" (type "copper") (thickness 0.035))
 (layer "dielectric 1" (type "prepreg") (thickness 0.1) (material "FR4"))
 (layer "In1.Cu" (type "copper") (thickness 0.035))
 (layer "dielectric 2" (type "core") (thickness 1.24) (material "FR4"))
 (layer "In2.Cu" (type "copper") (thickness 0.035))
 (layer "dielectric 3" (type "prepreg") (thickness 0.1) (material "FR4"))
 (layer "B.Cu" (type "copper") (thickness 0.035))
 (layer "B.Mask" (type "Bottom Solder Mask") (color "#A3151DE6") (thickness 0.01))
 (layer "B.Paste" (type "Bottom Solder Paste"))
 (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")))
"""


def render(folder, out):
    src = PCB.read_text()
    print("PCB SHA-256", hashlib.sha256(src.encode()).hexdigest(), flush=True)
    manifest = {}
    for row in (HERE / "render-models.sha256").read_text().splitlines():
        sha, name = row.split()
        manifest[name] = sha
    for model_name in ("EVISUN_K7803-2000R3", "EVISUN_K7805-1000R3", "EVISUN_B0509S-3WR2", "JWT_3225"):
        file = f"LoggerEdge.pretty/{model_name}.wrl"
        src = src.replace("${KIPRJMOD}/" + file, str(PCB.parent / file))
    refs = re.findall(r'\(model "([^"]+)"', src)
    unknown = {x for x in refs if not x.startswith(str(PCB.parent / "LoggerEdge.pretty"))} - {PREFIX + name for name in (*manifest, BUTTON, RADIAL)}
    if unknown:
        raise ValueError(f"Unverified model names {unknown}")
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(model, manifest.items()))
    mesh = folder / Path(BUTTON).with_suffix(".wrl")
    mesh.parent.mkdir(parents=True, exist_ok=True)
    mesh.write_text(button_mesh())
    src = src.replace(PREFIX + BUTTON, str(mesh))
    radial = folder / "Rubycon.wrl"
    radial.write_text(rubycon_mesh())
    src = src.replace(PREFIX + RADIAL, str(radial))
    # Espressif's STEP extents are [0,18] x [0,19.2] mm. The footprint is centered.
    pattern = re.escape(PREFIX + MODULE) + r'"\s+\(offset\s+\(xyz 0 0 0\)'
    src, count = re.subn(pattern, lambda m: m[0].replace("xyz 0 0 0", "xyz -9 -9.6 0"), src)
    if count != 1:
        raise ValueError("Check the module origin")
    if "(stackup" not in src:
        src = src.replace("(setup", "(setup\n" + STACK, 1)
    tmp = folder / "view.kicad_pcb"
    tmp.write_text(src)
    env = dict(os.environ, KICAD10_3DMODEL_DIR=str(CACHE / "models"), XDG_CACHE_HOME=str(CACHE))
    common = ["kicad-cli", "pcb", "render", "--quality", "high", "--background", "opaque",
              "--use-board-stackup-colors"]
    for filename, view in [
        ("hero.png", ["--light-top", ".31", "--light-side", ".32", "--light-camera", ".46",
                      "--light-side-elevation", "26", "--perspective", "--rotate", "-49,0,13", "--zoom", "1.00",
                      "--pan", "-0.32,0.75,0", "-w", "2200", "-h", "1530"]),
        ("back.png", ["--light-top", ".13", "--light-side", ".4", "--light-camera", ".05",
                      "--light-side-elevation", "45", "--side", "bottom", "--zoom", "1.13", "-w", "2200", "-h", "1820"]),
        ("top.png", ["--light-top", ".13", "--light-side", ".4", "--light-camera", ".05",
                     "--light-side-elevation", "45", "--side", "top", "--zoom", "1.13", "-w", "2200", "-h", "1820"]),
    ]:
        subprocess.run([*common, *view, "-o", str(out / filename), str(tmp)], check=True, env=env)
        print(out / filename, flush=True)


if __name__ == "__main__":
    output = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else CACHE
    output.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as directory:
        render(Path(directory), output)
