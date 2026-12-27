"""Quasi-static microstrip cross sections for the routed Rev G logger.

Run with Python 3 + NumPy + SciPy. Set KICAD_PYTHON to a KiCad-enabled
interpreter if it isn't installed as kicad-python. No board files are written.
"""
import json
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
# JLC04161H, L1–L2 prepreg thickness in µm and relative permittivity.
STACKS = {"1080": (76.4, 3.91), "3313": (99.4, 4.10), "2116": (116.4, 4.16), "7628": (210.4, 4.40)}


def geometry():
    import pcbnew as k
    import sd_f
    import usb_lengths
    pcb = k.LoadBoard(str(ROOT / 'bus-logger.kicad_pcb'))
    groups = {'host': ('DP_PORT', 'DM_PORT', 'UD_P', 'UD_M'),
              'device': ('USB_DP', 'USB_DM', 'DD_P', 'DD_M'),
              'sd': ('SD_CLK', 'SD_CLK_SRC', 'SD_D0', 'SD_CMD')}
    result = {}
    for side, nets in groups.items():
        gnd = 'USB_GND' if side == 'host' else 'GND'
        plane = next(z.GetFilledPolysList(k.In1_Cu) for z in pcb.Zones()
                     if z.GetLayer() == k.In1_Cu and z.GetNetname() == gnd)
        traces = [t for t in pcb.GetTracks() if t.GetNetname() in nets]
        assert all(t.GetLayer() == k.F_Cu and not isinstance(t, k.PCB_VIA) for t in traces)
        width, = {k.ToMM(t.GetWidth()) for t in traces}
        total = missed = 0
        for t in traces:
            a, b = t.GetStart(), t.GetEnd()
            count = math.ceil(k.ToMM(t.GetLength())/.025)
            for i in range(count+1):
                point = k.VECTOR2I(*(round(u+(v-u)*i/count) for u,v in zip(a,b)))
                missed += int(not plane.Contains(point))
                total += 1
        row = dict(width_mm=width, reference=gnd, samples=total, outside_reference=missed)
        if side != 'sd':
            candidates = []
            for a in traces:
                if a.GetNetname() != nets[0]:
                    continue
                p, q = tuple(a.GetStart()), tuple(a.GetEnd())
                dx, dy = (v-u for u, v in zip(p, q))
                length = math.hypot(dx, dy)
                for b in traces:
                    if b.GetNetname() != nets[1]:
                        continue
                    u, v = tuple(b.GetStart()), tuple(b.GetEnd())
                    if dx*(v[1]-u[1]) != dy*(v[0]-u[0]):
                        continue
                    start, end = sorted(((x-p[0])*dx+(y-p[1])*dy)/length for x,y in (u,v))
                    overlap = (min(end,length)-max(start,0))/1e6
                    gap = abs((u[0]-p[0])*dy - (u[1]-p[1])*dx)/length/1e6-width
                    # Only close, parallel runs at least half a millimetre
                    # long. Avoid pairing unrelated folds across the board.
                    if overlap >= .50 and gap <= .80:
                        candidates.append((round(gap,6),round(overlap,6)))
            row['parallel_gap_and_overlap_mm'] = sorted(candidates)
        result[side] = row
    result['sd_lengths_mm'] = sd_f.check(pcb)
    result['usb_lengths_mm'] = usb_lengths.check(pcb)
    return result


def solve(h, dk, width, gap, *, mesh=2, mask=True, limit=4000):
    """Use symmetry to solve one conductor at +1 V and its grounded image plane.

    Lengths in µm cancel in ratios of transverse edge lengths. For a pair the
    odd-mode symmetry wall is grounded. A single line has a zero-flux wall.
    """
    import numpy as np
    from scipy.constants import c, epsilon_0
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve

    def grid(anchors):
        nodes = sorted(set(anchors))
        out = [nodes[0]]
        for stop in nodes[1:]:
            start = out[-1]
            # Grade from both interfaces. The first cell is at most mesh µm.
            half = (stop-start)/2
            n = math.ceil(math.log1p(.18*half/mesh)/math.log(1.18))
            d = np.expm1(np.arange(1,n+1)*math.log(1.18))
            d = half*d/d[-1]
            out.extend(start+d)
            out.extend(stop-d[-2::-1])
            out.append(stop)
        return np.asarray(out)

    left = 0 if gap is None else gap/2
    right = left+width if gap is not None else width/2
    x = grid([0, max(0,left-15.24), left, right, right+15.24, right+limit])
    y = grid([0, h, h+30.48, h+35, h+50.24, h+limit])
    xx, yy = np.meshgrid(x,y)
    metal = (xx>=left) & (xx<=right) & (yy>=h) & (yy<=h+35)
    fixed = metal | (yy==0)
    if gap is not None:
        fixed[:,0] = True
    idx = np.arange(xx.size).reshape(xx.shape)
    lo = np.r_[idx[:,:-1].ravel(), idx[:-1,:].ravel()]
    hi = np.r_[idx[:,1:].ravel(), idx[1:,:].ravel()]
    free = np.flatnonzero(~fixed)
    dx, dy = np.diff(x)[None,:], np.diff(y)[:,None]

    def capacitance(er):
        # Two adjacent half-cells contribute to the conductance of each edge.
        gx = np.pad(er*dy, ((1,0),(0,0)))
        gx[:-1] += er*dy
        gy = np.pad(er*dx, ((0,0),(1,0)))
        gy[:,:-1] += er*dx
        weights = .5*np.r_[(gx/dx).ravel(), (gy/dy).ravel()]
        lap = coo_matrix((np.r_[weights,weights,-weights,-weights],
                         (np.r_[lo,hi,lo,hi],np.r_[lo,hi,hi,lo])),
                         shape=(xx.size,xx.size)).tocsr()
        voltage = metal.ravel().astype(float)
        voltage[free] = spsolve(lap[free][:,free], -(lap @ voltage)[free])
        energy = weights @ (voltage[hi]-voltage[lo])**2
        charge = (lap @ voltage)[metal.ravel()].sum()
        assert abs(energy-charge) < 1e-8
        return epsilon_0*energy*(2 if gap is None else 1)

    xc, yc = np.meshgrid(x[:-1]+dx[0]/2,y[:-1]+dy[:,0]/2)
    er = np.where(yc<h,dk,1.)
    if mask:
        over = (xc>left-15.24) & (xc<right+15.24)
        er[(yc>h) & (yc<h+np.where(over,50.24,30.48))] = 3.8
    air, real = capacitance(np.ones_like(er)), capacitance(er)
    return (1 if gap is None else 2)/(c*math.sqrt(air*real))


def main():
    if '--geometry' in sys.argv:
        print(json.dumps(geometry()))
        return
    exe = os.environ.get('KICAD_PYTHON', 'kicad-python')
    geo = json.loads(subprocess.check_output([exe, __file__, '--geometry'], text=True))
    print(geo, flush=True)
    rows = {}
    for name, (h, dk) in STACKS.items():
        rows[name] = {'usb_uncoupled_limit_ohm':
                      round(2*solve(h,dk,1000*geo['host']['width_mm'],None),3)}
        for side in ('host','device','sd'):
            info = geo[side]
            gaps = [None] if side=='sd' else sorted({g for g,_ in info['parallel_gap_and_overlap_mm']})
            w = 1000*info['width_mm']
            cases = []
            for g in gaps:
                args = (h,dk,w,None if g is None else g*1000)
                z = solve(*args)
                coarse = solve(*args,mesh=4)
                bare = solve(*args,mask=False)
                farther = solve(*args,limit=8000)
                assert abs(farther-z)<.15 and abs(z-coarse)<.3
                cases.append(dict(gap_mm=g,ohm=round(z,3),bare_ohm=round(bare,3),
                                  domain_change_ohm=round(abs(farther-z),3),
                                  mesh_change_ohm=round(abs(z-coarse),3)))
            rows[name][side] = cases
            print(name,side,cases,flush=True)
    assert not any(geo[s]['outside_reference'] for s in ('host','device','sd'))
    for side in ('host','device','sd'):
        assert rows['3313'][side][0]['ohm'] < rows['2116'][side][0]['ohm'] < rows['7628'][side][0]['ohm']
    data = dict(geometry=geo, stack_height_um_and_dk=STACKS, calculations=rows)
    (ROOT/'review/impedance.json').write_text(json.dumps(data, indent=2)+'\n')


if __name__ == '__main__':
    main()
