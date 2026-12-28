"""Rev H normalised radiation and plane-wave pickup, using kicad2ems 0.4.0.dev0.
Run with the solver's Python. See review/EMI.md for assumptions and limits.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import kicad2ems
from kicad2ems.core import radiated, susceptibility

from study_stack import with_stack

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "bus-logger.kicad_pcb"
FREQ_MHZ = (80,120,240,480,700,900,1200,1600,1900,2100,2400,2450,2600)
# Evaluate each net between two reference loads. Branch pads remain in the geometry.
GROUPS = {
    # Both SPI clocks cross to B.Cu. The ideal In1 return model covers F.Cu only.
    "crystals":[("OSC1_IN","U9.6","Y1.1"), ("OSC3_IN","U11.6","Y3.1")],
    "interlock":[("TX_HEART","U3.12","U18.2"), ("VEH_OK","U16.1","U18.11")],
    "timing":[("WD_RC1","U18.15","R39.2"), ("WD_RC2","U18.7","R42.2")],
    "silent":[("SILENT1","Q2.3","U5.8"), ("SILENT2","Q3.3","U6.8"), ("SILENT3","Q4.3","U7.8")],
    "usb":[("USB_DP","U3.14","R9.2"),("USB_DM","U3.13","R10.2")],
}

def run(name,mesh):
    work = ROOT/".build"/"fields"/f"{name}-{mesh:g}"
    work.mkdir(parents=True,exist_ok=True)
    lines = GROUPS[name]
    labels = [pin for net,a,b in lines for pin in (a,b)]
    ports = [f"P{i}={label}" for i,label in enumerate(labels,1)]
    # Study stack only. The RF model ends at the first return plane.
    source=PCB.read_bytes()
    (work/'study.kicad_pcb').write_text(with_stack(PCB))
    config = work/'board.toml'
    config.write_text(f'''board = "study.kicad_pcb"
fmin = 0.08
fmax = 2.6
nets = {json.dumps([n for n,a,b in lines])}
ground = "In1.Cu"
ports = {json.dumps(ports)}
parts = "none"
threads = 3
[solver.mom25d]
dmax = {mesh}
port = "lumped"
planes = "pec"
stack = "ground"
zone = "on"
edges = "coarse"
''')
    a=susceptibility.parser().parse_args([str(config),'--fmin','0.08','--fmax','2.6'])
    pf=radiated.port_fields(a,str(work),print)
    assert list(pf.names)==[p.split("=")[0] for p in ports] and np.all(pf.loads==50)
    rows=[]
    for mhz in FREQ_MHZ:
        f=mhz*1e6
        grid=pf.grid(f,10)
        # Each column is driven separately by a 1 V source behind 50 ohms.
        et,ep=radiated.receive_grid(grid,pf.loads,f,E0=1.0)
        def add(signal,port,field,t,p):
            peak=np.linalg.norm(field,axis=-1).max()
            pickup=radiated.worst_linear(t,p)[0].max()
            assert 0<peak<np.inf and 0<pickup<np.inf
            rows.append([name,mesh,pf.unknowns,mhz,signal,port,round(peak*1e6,6),round(pickup*1e6,6)])
        for i,label in enumerate(labels):
            add(lines[i//2][0],label,grid.E[i],et[i],ep[i])
        if name=='usb':
            # Differential: 1 V total across the two Thevenin sources. Common: 1 V each.
            for i in [0,1]:
                for mode,sign,scale in [('diff',-1,.5),('common',1,1)]:
                    rx=1 if sign<0 else .5
                    add("USB_"+mode,labels[i]+"/"+labels[i+2],scale*(grid.E[i]+sign*grid.E[i+2]),
                        rx*(et[i]+sign*et[i+2]),rx*(ep[i]+sign*ep[i+2]))
        print(name,mesh,mhz,flush=True)
    (work/'result.json').write_text(json.dumps(dict(board=hashlib.sha256(source).hexdigest(),
         solver=kicad2ems.__version__,rows=rows)))

def combine():
    rows=[]
    for name in GROUPS:
        for mesh in (.45,.3):
            result=json.loads((ROOT/'.build'/'fields'/f'{name}-{mesh:g}'/'result.json').read_text())
            assert result['board']==hashlib.sha256(PCB.read_bytes()).hexdigest()
            assert result['solver']==kicad2ems.__version__
            rows.extend(result['rows'])
    with (ROOT/'review'/'field-screen.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['group','max_cell_mm','unknowns','MHz','net','pad','rE_uV_per_V','pickup_uV_per_Vm'])
        w.writerows(rows)
    print(result['board'],kicad2ems.__version__,len(rows),'samples')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--group',choices=GROUPS)
    p.add_argument('--mesh',type=float,choices=[.45,.3])
    a=p.parse_args()
    if a.group and a.mesh:
        run(a.group,a.mesh)
    elif a.group or a.mesh:
        p.error('set both group and mesh')
    else:
        for name in GROUPS:
            for size in [.45,.3]:
                run(name,size)
        combine()
