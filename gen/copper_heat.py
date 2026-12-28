"""Cross-check routed copper with KiPI (9cf1fcc) and distributed package powers."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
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
V,B,P,F,I,H='V3V3','V5','VIN_PROTECTED','VBAT_FUSED','VBAT_IN','VEH_OUT'

def pin(ref,net,pads):
    return PinRef(ref,net,pads.split())

def g(ref,pads):
    return pin(ref,"GND",pads)

def dc(board,case,cold=False):
    """Iterate the electrical model. Terminal heating here is for feedback only."""
    demand=ls.CASES[case]
    vin, drop, fuse, switch = (9., 1.3, .065, .250) if cold else (12., ls.V_DROP, ls.fuse_ohm, ls.switch_ohm)
    budget=ls.loads(case,vin,drop,fuse,switch)[0]
    # A case-specific DC equivalent only. No reverse, surge or incremental model.
    diode_ohm = budget['D12_drop_V']/budget['D12_A']
    links=[DcLink('F1',pin('F1',I,'1'),pin('F1',F,'2'),fuse),
           DcLink('U13',pin('U13',F,'1 2'),pin('U13',H,'15 16'),switch),
           DcLink('D12',pin('D12',H,'2'),pin('D12',P,'1'),diode_ohm)]
    vrms=[Vrm('J1',pin('J1',I,'1'),vin,ground=g('J1','4'))]
    for ref,net,v,eta,bias in [('U1',B,5.,ls.ETA5,.0015),('U2',V,3.3,ls.ETA3,.001)]:
        vrms.append(Vrm(ref,pin(ref,net,'3'),v,'smps',eta,bias,input=pin(ref,P,'1'),ground=g(ref,'2')))
    sinks=[]
    def add(ref,net,pads,amps,grounds):
        sinks.append(Load(ref+net,pin(ref,net,pads),amps,g(ref,grounds)))
    add('U3',V,'2',demand.esp+demand.aux+ls.PULL_A,'1 40 41')
    if demand.sd:
        # DAT and VDD return through pin 6. Pin 10 serves only the detect switch.
        add('J7',V,'4',demand.sd,'6')
    for ref in ls.OSCILLATORS:
        add(ref,V,'4',ls.OSC_A,'2')
    add('U14',V,'14 16',ls.USB_A,'9 15')
    add('U8',H,'7',demand.lin,'5')
    add('U13',F,'1 2',ls.bias_a,'9')
    for ref, (supply,ground) in ls.LOGIC_PINS.items():
        # All four active gate pulldowns source current from U17.
        add(ref,V,supply,demand.logic/len(ls.LOGIC_PINS) + (4*ls.PULL_A if ref=='U17' else 0),ground)
    for ref,ret,resistance in [('R29','R30',ls.BLEED),('R31','R32',ls.SENSE_TOP+ls.SENSE_BOT)]:
        sinks.append(Load(ref+H,pin(ref,H,'1'),budget['vehicle_V']/resistance,g(ret,'2')))
    for f in ls.CONTROLLERS:
        add(f,V,'14',ls.CONTROLLER_A,'7')
    for i,f in enumerate(ls.TRANSCEIVERS,1):
        add(f,V,'5',demand.can_vio,'2')
        add(f,B,'3',demand.can_vcc,'2')
        pulls=pin(f'R{i}03',V,'2')
        sinks.append(Load(f'S{i}',pulls,ls.PULL_A,g(f'Q{i+1}','2')))
    assert abs(sum(s.current for s in sinks if s.supply.net==V)-budget['rail3_A'])<1e-9
    th=ThermalSettings(enabled=True,iterations=2,grid_mm=.65,load_power=True)
    setup=PISetup(vrms=vrms,loads=sinks,links=links,settings=SolveSettings(max_edge_mm=.75),thermal=th)
    assert not validate(setup)
    tree=solve_electrothermal(board,setup,th)
    assert not tree.warnings,tree.warnings
    via=max((v for v in via_rows(tree,board) if v.kind=='via'),key=lambda v:abs(v.current))
    heat=tree.thermal.heat_by_kind
    rail_in={r.name:round(float(r.p_in/r.i_in),5) for r in tree.vrms if r.kind=='smps'}
    assert rail_in['U1']>6.8 and rail_in['U2']>6.
    return dict(regulator_input_V=rail_in, D12_dc_ohm=round(diode_ohm,5),
                drop_mV={r.name:round(float(r.drop)*1000,4) for r in tree.loads},
                peak_via_A=round(float(via.current),5),peak_via_xy=[via.x,via.y],
                copper_and_vias_mW=round(float(heat['copper']+heat['vias'])*1000,4))

def solve_case(path,case):
    board=read_board(str(path))
    assert not board.assumed,board.assumed
    if case=='cold_probe_9V':
        return dc(board,'rf_plus_card',cold=True)
    return dc(board,case)


def solve_grid(path,grid):
    # The same thermal conductance matrix serves every load and footprint model.
    board=read_board(str(path))
    assert not board.assumed,board.assumed
    th=ThermalSettings(enabled=True,iterations=2,grid_mm=grid,load_power=True)
    cfg=SolveSettings(max_edge_mm=.75)
    m=BoardThermalModel(board,th,NULL,cfg.conductor_by_layer,cfg.via_rules)
    results={}
    for case in (*ls.STEADY,'usb_live'):
        heat=ls.usb_loads('live')[1] if case=='usb_live' else ls.loads(case,12)[1]
        peaks=results[case]=[]
        for edge in (False,True):
            a=m.empty_heat()
            a[0]=ls.sources(heat,m.x,m.y,m.d,edge)
            assert abs(a.sum()-sum(heat.values()))<1e-5
            b=m.solve(a)
            layer,y,x=np.unravel_index(np.nanargmax(b),b.shape)
            peaks.append(dict(U3_perimeter=edge,peak_C=round(float(np.nanmax(b)),3),
                              xy_mm=[round(float(z),3) for z in (m.x[x],m.y[y])],layer=int(layer)))
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs',type=int,default=1,help='parallel solver processes')
    args=parser.parse_args()
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'study.kicad_pcb'
        path.write_text(with_stack(ROOT/'bus-logger.kicad_pcb'))
        path.with_suffix(".kicad_pro").write_bytes((ROOT/"bus-logger.kicad_pro").read_bytes())
        report={'sha256':hashlib.sha256((ROOT/'bus-logger.kicad_pcb').read_bytes()).hexdigest()}
        with ProcessPoolExecutor(args.jobs) as pool:
            cases={case:pool.submit(solve_case,path,case) for case in (*ls.STEADY,'cold_probe_9V')}
            grids={grid:pool.submit(solve_grid,path,grid) for grid in (1.,.65,.5)}
            for case in ls.STEADY:
                report[case]=cases[case].result()
                print(case,report[case],flush=True)
            report['usb_live']={}
            for grid,job in grids.items():
                for case,peaks in job.result().items():
                    report[case][str(grid)]=peaks
                    print(grid,case,peaks,flush=True)
            # Voltage headroom only. The RF transient is not a continuous heat load.
            report['cold_probe_9V']=cases['cold_probe_9V'].result()
            print('9 V simultaneous RF and card sensitivity',report['cold_probe_9V'],flush=True)
        (ROOT/'review/copper-heat.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':
    main()
