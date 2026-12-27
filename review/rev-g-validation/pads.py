"""Record center coordinates of selected connector and module pads on the saved board."""
import pcbnew as k
from pathlib import Path
import json
p=k.LoadBoard('bus-logger.kicad_pcb')
data={}
for name in ['J6','J7','U3','U15']:
    f=p.FindFootprintByReference(name)
    data[name]=[[pad.GetNumber(),k.ToMM(pad.GetPosition().x),k.ToMM(pad.GetPosition().y)] for pad in f.Pads() if pad.GetNumber() and pad.IsOnLayer(k.F_Cu)]
print(json.dumps(data,indent=2))
