"""Clip overhanging stock silk lines without changing pads or fab outlines."""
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
    if src == "Package_DFN_QFN":
        # DS20006624B p.102 permits omission of the center land. Keep
        # VSS on the same face as the bypass without an exposed via.
        text, count = re.subn(r'(?ms)^\t\(pad "(?:29|)" .*?^\t\)\n', '', original)
        assert count == 5 and '"F.Paste"' in text
        (lib/(name+".kicad_mod")).write_text(text.replace(f'(footprint "{origin}"',f'(footprint "{name}"',1))
        continue

    def clip(match):
        obj = match.group()
        if '(layer "F.SilkS")' in obj:
            assert p["rotation"] in (0,180)
            for y in re.findall(r'\((?:start|end|mid) [^ ]+ ([-.0-9]+)\)',obj):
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
