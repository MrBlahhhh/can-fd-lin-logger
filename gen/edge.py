"""Clip overhanging stock silk lines and widen the plug holes. Fab outlines stay stock."""
import os
import re
from pathlib import Path
from design import ROOT, PARTS, BOARD_H, PORT_Y

lib = ROOT/"LoggerEdge.pretty"
lib.mkdir(exist_ok=True)
for p in PARTS:
    target, name = p["footprint"].split(":")
    if target != "LoggerEdge":
        continue
    src, origin = p["source"].split(":")
    base = Path(os.environ["KICAD10_FOOTPRINT_DIR"])/(src+".pretty")
    original = (base/(origin+".kicad_mod")).read_text()
    if src == "Connector_Phoenix_MC":
        # KF2EDGR needs a 1.4 mm hole. The Phoenix MC 1,5 header fits it as well.
        assert original.count("(size 1.8 3.6)") == original.count("(drill 1.2)") == p["footprint"].count("P3.50mm")*len(p["pins"])
        original = original.replace("(size 1.8 3.6)","(size 2.1 3.6)").replace("(drill 1.2)","(drill 1.4)")

    def clip(match):
        obj = match.group()
        if '(layer "F.SilkS")' in obj:
            assert p["rotation"] in (0,180)
            ends = re.findall(r'\((?:start|end|mid) [^ ]+ ([-.0-9]+)\)',obj)
            if src == "Connector_Phoenix_MC" and all(float(y) < -1.2 for y in ends):
                return ""  # Rear outline, which the wider pads now reach.
            for y in ends:
                y = p["y"] + float(y) * (-1 if p["rotation"] else 1)
                if src == "Connector_Phoenix_MC" and y < PORT_Y-1.5:
                    return ""  # Pin names replace the pin-one triangle.
                if y < .2 or y > BOARD_H-.2:
                    return ""
        return obj
    text = re.sub(r'(?ms)^\t\(fp_(?:line|arc|rect)\b.*?^\t\)\n',clip,original)
    if text == original:
        raise ValueError("Stock silkscreen changed, inspect " + origin)
    (lib/(name+".kicad_mod")).write_text(text.replace(f'(footprint "{origin}"',f'(footprint "{name}"',1))
