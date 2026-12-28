"""Build the logger library from package drawings and KiCad 10 land patterns."""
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
    if src == "Oscillator":
        # JWT 3225 land pattern, pin one at lower left (top view).
        txt = f'(footprint "{name}" (version 20240108) (generator "logger") (layer "F.Cu") (attr smd)\n'
        for field,value,dy in (("Reference","REF**",-2.35),("Value",p["value"],2.35)):
            txt += f' (property "{field}" "{value}" (at 0 {dy}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
        for layer,x,y,width in (("F.Fab",1.6,1.25,.1),("F.CrtYd",1.95,1.65,.05)):
            txt+=f' (fp_rect (start {-x} {-y}) (end {x} {y}) (stroke (width {width}) (type default)) (fill none) (layer "{layer}"))\n'
        txt+=' (fp_line (start -1.55 1.6) (end -.7 1.6) (stroke (width 0.15) (type default)) (layer "F.SilkS"))\n'
        for i,(x,y) in enumerate(((-1.05,.8),(1.05,.8),(1.05,-.8),(-1.05,-.8)),1):
            txt+=f' (pad "{i}" smd rect (at {x} {y}) (size 1.2 1.1) (layers "F.Cu" "F.Mask" "F.Paste"))\n'
        txt+=f' (model "${{KIPRJMOD}}/LoggerEdge.pretty/{name}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n)\n'
        (lib/(name+".kicad_mod")).write_text(txt)
        from render import prism
        model="#VRML V2.0 utf8\n"+prism([(-1.6,-1.25),(1.6,-1.25),(1.6,1.25),(-1.6,1.25)],.05,.95,".65 .65 .62")
        (lib/(name+".wrl")).write_text(model)
        continue
    original = (base/(origin+".kicad_mod")).read_text() if p["ref"] != "U15" else ""
    if p["ref"] == "J6":
        assert original.count("(drill oval 0.6 1.2)")==original.count("(size 1 1.6)")==2
        original=original.replace("(drill oval 0.6 1.2)","(drill oval 0.6 1.4)").replace("(size 1 1.6)","(size 1 1.8)")
    if p["ref"] in ("U3","JP4","JP5"):
        if p["ref"]=="U3":
            # Continuous ground copper, individually masked DOIT lands.
            def window(match):
                # The last paste row in the stock part is offset 0.004394 mm.
                # Align it to the same 1.4 mm grid as the first two rows.
                pad=match[0].replace("04394 0.71"," 0.71")
                return (pad.replace(' "F.Mask")',')')
                           .replace('(layers "F.Paste")','(layers "F.Mask" "F.Paste")'))
            txt=re.sub(r'(?ms)^\t\(pad "(?:41|)".*?^\t\)\n',window,original)
            assert txt.count('(layers "F.Mask" "F.Paste")')==9 and txt.count('(layers "*.Cu")')==12
        else:
            assert original.count("(drill 1)")==2
            txt=original.replace("(drill 1)","(drill 1.1)")
        (lib/(name+".kicad_mod")).write_text(txt.replace(f'(footprint "{origin}"',f'(footprint "{name}"',1))
        continue
    if p["ref"] == "U13":
        # TI PWP0016A example 0.125 mm stencil. Keep six peripheral
        # thermal barrels outside the 3.3 mm square mask/paste aperture.
        def thermal(match):
            pad = match[0]
            if 'thru_hole' in pad:
                return pad.replace('(drill 0.3)', '(drill 0.2)') if '2.2)' in pad else ""
            if '"F.Paste"' in pad:
                return ""
            assert '"F.Mask"' in pad and '(size 3 3)' in pad
            return pad.replace('(size 3 3)', '(size 3.3 3.3)').replace(
                '(layers "F.Mask")', '(layers "F.Mask" "F.Paste")')
        txt = re.sub(r'(?ms)^\t\(pad (?:"" smd rect|"17" thru_hole circle).*?^\t\)\n',thermal,original)
        txt=(txt.replace('(size 1.05 0.45)','(size 1.5 0.45)')
                .replace('(at -2.775 ','(at -2.9 ').replace('(at 2.775 ','(at 2.9 ')
                .replace('(xy -3.6 -2.275)','(xy -4.0 -2.275)').replace('(xy -3.93 -2.','(xy -4.33 -2.'))
        assert txt.count('(size 1.5 0.45)') == 16
        assert txt.count('(drill 0.2)') == 6 and txt.count('"F.Paste"') == 17
        (lib/(name+".kicad_mod")).write_text(txt.replace(f'(footprint "{origin}"',f'(footprint "{name}"',1))
        continue
    if p["ref"] == "U15":
        # EVISUN B_S-3WR2 datasheet p. 4, top view. Pin 1 at the origin, no pins 3 or 5.
        x,y,r,b = -2.21,-.90,17.44,6.10
        pads = {1:0, 2:2.54, 4:7.62, 6:12.70}
        txt = f'(footprint "{name}" (version 20240108) (generator "logger") (layer "F.Cu") (attr through_hole)\n'
        for field,value,dy in (("Reference","REF**",y-1.2),("Value",p["value"],b+1.2)):
            txt += f' (property "{field}" "{value}" (at 7.6 {dy}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
        for layer,gap,width in (("F.Fab",0,.1),("F.SilkS",.12,.12),("F.CrtYd",.25,.05)):
            txt+=f' (fp_rect (start {x-gap:.2f} {y-gap:.2f}) (end {r+gap:.2f} {b+gap:.2f}) (stroke (width {width}) (type default)) (fill none) (layer "{layer}"))\n'
        for i,px in pads.items():
            txt+=f' (pad "{i}" thru_hole {"rect" if i==1 else "circle"} (at {px} 0) (size 1.8 1.8) (drill 1) (layers "*.Cu" "*.Mask"))\n'
        txt+=f' (model "${{KIPRJMOD}}/LoggerEdge.pretty/{name}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n)\n'
        (lib/(name+".kicad_mod")).write_text(txt)
        from render import prism
        model="#VRML V2.0 utf8\n"
        for a in pads.values():
            model+=prism([(a-.25,-.15),(a+.25,-.15),(a+.25,.15),(a-.25,.15)],-3.2,3.5,".65 .65 .62")
        model+=prism([(x,-b),(r,-b),(r,-y),(x,-y)],.1,10.06,".12 .13 .14")
        (lib/(name+".wrl")).write_text(model)
        continue
    if src == "Converter_DCDC":
        # EVISUN case coordinates, front view projected onto the board.
        # Same 2.54 mm pin grid as a 78xx replacement, different case offsets.
        is5=p["ref"]=="U1"
        x,y,r,b = (-3.26,-4.95,8.34,2.60) if is5 else (-3.21,-2.15,8.29,6.85)
        txt = f'(footprint "{name}" (version 20240108) (generator "logger") (layer "F.Cu") (attr through_hole)\n'
        for field,value,dy in (("Reference","REF**",y-1.6),("Value",p["value"],b+1.6)):
            txt += f' (property "{field}" "{value}" (at 2.54 {dy}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
        for layer,gap,width in (("F.Fab",0,.1),("F.SilkS",.12,.12),("F.CrtYd",.5,.05)):
            txt+=f' (fp_rect (start {x-gap} {y-gap}) (end {r+gap} {b+gap}) (stroke (width {width}) (type default)) (fill none) (layer "{layer}"))\n'
        for i in range(3):
            txt+=f' (pad "{i+1}" thru_hole {"circle" if i else "rect"} (at {i*2.54} 0) (size 1.8 1.8) (drill 1) (layers "*.Cu" "*.Mask"))\n'
        txt+=f' (model "${{KIPRJMOD}}/LoggerEdge.pretty/{name}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n)\n'
        (lib/(name+".kicad_mod")).write_text(txt)
        from render import prism
        model="#VRML V2.0 utf8\n"
        for i in range(3):
            a=i*2.54
            model+=prism([(a-.25,-.15),(a+.25,-.15),(a+.25,.15),(a-.25,.15)],-3.2,3.5,".65 .65 .62")
        model+=prism([(x,-b),(r,-b),(r,-y),(x,-y)],.1,10.1 if is5 else 17.4,".12 .13 .14")
        (lib/(name+".wrl")).write_text(model)
        continue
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
