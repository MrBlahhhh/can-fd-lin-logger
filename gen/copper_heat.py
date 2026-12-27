"""Cross-check routed copper with KiPI (9cf1fcc) and distributed package powers."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from kipi.dc.pi.model import DcLink, Load, PinRef, PISetup, Vrm, validate
from kipi.dc.pi.report import via_rows
from kipi.dc.solver.setup import SolveSettings
from kipi.dc.thermal.cosim import solve_electrothermal
from kipi.dc.thermal.model import ThermalSettings, BoardThermalModel
from kipi.sources.kicad_pcb.reader import read_board
from kipi.core.progress import NULL
from study_stack import with_stack
import load_screen as ls

ROOT=Path(__file__).resolve().parents[1]
V,B,P,F,I='V3V3','V5','VIN_PROTECTED','VBAT_FUSED','VBAT_IN'

def pin(ref,net,pads):
    return PinRef(ref,net,pads.split())

def g(ref,pads):
    return pin(ref,"GND",pads)

def dc(board,case):
    """Iterate the electrical model. Terminal heating here is for feedback only."""
    stress = case=='stress'
    links=[DcLink('F1',pin('F1',I,'1'),pin('F1',F,'2'),.0325),
           DcLink('U13',pin('U13',F,'1 2'),pin('U13',P,'15 16'),.150)]
    vrms=[Vrm('J1',pin('J1',I,'1'),12.,ground=g('J1','4'))]
    for ref,net,v,eta,bias in [('U1',B,5.,.85,.0015),('U2',V,3.3,.84,.001)]:
        vrms.append(Vrm(ref,pin(ref,net,'3'),v,'smps',eta,bias,input=pin(ref,P,'1'),ground=g(ref,'2')))
    sinks=[]
    def add(ref,net,pads,amps,grounds):
        sinks.append(Load(ref+net,pin(ref,net,pads),amps,g(ref,grounds)))
    add('U3',V,'2',.53023 if stress else .22523,'1 40 41')
    add('J7',V,'4',.2 if stress else .06,'6 10')
    add('U14',V,'14 16',.008,'9 15')
    add('U8',P,'7',.005 if stress else .00065,'5')
    add('U13',F,'1 2',.00055,'9')
    for f in ['U9','U11']:
        add(f,V,'14',.02,'7')
    for f in ['U5','U6','U7']:
        add(f,V,'5',.0005 if stress else .00025,'2')
        add(f,B,'3',.07 if stress else .01,'2')
    th=ThermalSettings(enabled=True,iterations=2,grid_mm=.65,load_power=True)
    setup=PISetup(vrms=vrms,loads=sinks,links=links,settings=SolveSettings(max_edge_mm=.75),thermal=th)
    assert not validate(setup)
    tree=solve_electrothermal(board,setup,th)
    assert not tree.warnings,tree.warnings
    via=max((v for v in via_rows(tree,board) if v.kind=='via'),key=lambda v:abs(v.current))
    heat=tree.thermal.heat_by_kind
    return dict(drop_mV={r.name:round(float(r.drop)*1000,4) for r in tree.loads},
                peak_via_A=round(float(via.current),5),peak_via_xy=[via.x,via.y],
                copper_and_vias_mW=round(float(heat['copper']+heat['vias'])*1000,4))

def main():
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'study.kicad_pcb'
        path.write_text(with_stack(ROOT/'bus-logger.kicad_pcb'))
        path.with_suffix(".kicad_pro").write_bytes((ROOT/"bus-logger.kicad_pro").read_bytes())
        board=read_board(str(path))
        assert not board.assumed,board.assumed
        print(board.stackup,flush=True)
        report={}
        for case in ('logging','stress'):
            result=report[case]=dc(board,case)
            print(case,result,flush=True)
            heat=ls.loads(case,12)[1]
            for grid in [1.,.65,.5]:
                th=ThermalSettings(enabled=True,iterations=2,grid_mm=grid,load_power=True)
                cfg=SolveSettings(max_edge_mm=.75)
                m=BoardThermalModel(board,th,NULL,cfg.conductor_by_layer,cfg.via_rules)
                peaks=[]
                for edge in (False,True):
                    a=m.empty_heat()
                    a[0]=ls.sources(heat,m.x,m.y,m.d,edge)
                    assert abs(a.sum()-sum(heat.values()))<1e-5
                    b=m.solve(a)
                    layer,y,x=np.unravel_index(np.nanargmax(b),b.shape)
                    peaks.append(dict(U3_perimeter=edge,peak_C=round(float(np.nanmax(b)),3),
                                     xy_mm=[round(float(z),3) for z in (m.x[x],m.y[y])],layer=int(layer)))
                result[str(grid)]=peaks
                print(grid,peaks,flush=True)
        (ROOT/'review/copper-heat.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    main()
