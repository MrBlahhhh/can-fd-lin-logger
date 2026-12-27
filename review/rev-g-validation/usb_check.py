"""Run on Rev G with PYTHONPATH including gen, KiPI and dependencies."""
import load_screen as ls
base = ls.CASES['logging']
for esp, sd in ((200,60),(200,200),(200,450),(500,0),(700,0)):
    ls.CASES['test']=base._replace(esp=esp/1000,sd=sd/1000)
    r,h=ls.usb_loads('test')
    print(f'ESP {esp}mA, card {sd}mA, USB at 5V {1000*r["port_A_at_5V"]:.1f}mA, U15 output {r["U15_output_W"]:.3f}W')
for limit, key in [(0.500,'port_A_at_5V'),(3.0,'U15_output_W'),(0.333*9,'U15_output_W')]:
    ls.CASES['test']=base._replace(sd=0)
    offset=ls.usb_loads('test')[0][key]
    ls.CASES['test']=base._replace(sd=.1)
    slope=(ls.usb_loads('test')[0][key]-offset)/.1
    print(f'{key} {limit} reached at {(limit-offset)/slope*1000:.1f}mA card with baseline 200mA ESP')
import json
from pathlib import Path
pads=json.loads(Path(__file__).with_name('pads.json').read_text())
from copper_heat import (TemporaryDirectory,Path,with_stack,ROOT,read_board,ThermalSettings,
                         SolveSettings,BoardThermalModel,NULL,np)
with TemporaryDirectory() as tmp:
    p=Path(tmp)/'study.kicad_pcb'
    p.write_text(with_stack(ROOT/'bus-logger.kicad_pcb'))
    p.with_suffix('.kicad_pro').write_bytes((ROOT/'bus-logger.kicad_pro').read_bytes())
    board=read_board(str(p))
    assert not board.assumed
    for grid in (1.,.65,.5):
        th=ThermalSettings(enabled=True,iterations=2,grid_mm=grid,load_power=True)
        cfg=SolveSettings(max_edge_mm=.75)
        m=BoardThermalModel(board,th,NULL,cfg.conductor_by_layer,cfg.via_rules)
        scenarios={'USB':ls.usb_loads('logging')[1]}
        for case in ('logging','stress'):
            heat=ls.loads(case,12)[1]
            for eff in (.84,.60):
                # Sensitivity only. Assume nominal 9 V output, D11 off. No Q5 losses.
                scenarios[f'Vehicle {case}, USB connected, U15 eta {eff}']=dict(heat,R27=.081,R28=.081,U15=.162*(1/eff-1))
        for case in ('logging','stress'):
            scenarios['12v '+case]=ls.loads(case,12)[1]
        for case,heat in scenarios.items():
            a=m.empty_heat()
            a[0]=ls.sources(heat,m.x,m.y,m.d,False)
            assert abs(a.sum()-sum(heat.values()))<1e-5
            b=m.solve(a)
            layer,y,x=np.unravel_index(np.nanargmax(b),b.shape)
            print(f'{grid:.2f} mm {case} {a.sum():.3f} W gives max {np.nanmax(b):.2f} C at ({m.x[x]:.2f}, {m.y[y]:.2f}) mm')

            for ref,ps in pads.items():
                max_T,pad=max((b[0,np.argmin(abs(m.y-cy)),np.argmin(abs(m.x-cx))],pin) for pin,cx,cy in ps)
                print(f'  {ref}.{pad} {max_T:.1f} C',end='')
            print()
