"""Rev F five-way plug coding. Millimetres. X right, Y into board, Z above the PCB.
Generate from this directory with Python and build123d. Source datums in README.md.
"""
import json
from pathlib import Path
from itertools import product
import math
from collections import Counter
import struct

HERE = Path(__file__).resolve().parent
# Nominal component-side board face at Z=0. Header projects 0.40 beyond the PCB.
PCB = 1.60
PITCH = 3.50
NOSE = 6.60
STANDOFF = 0.40
# Replace the following assumptions with measurements on mated parts before fitting.
HEIGHT = 12.50
TOP = 8.60            # Top of plug case above board at bond area
BOND = 0.15           # Thickness including adhesive
SADDLE = 1.40         # Leading edge back from plug shoulder
OUT = 12.50           # Outer face of front panel, from PCB edge
THICK = 3.50
XY = 0.50             # Per side of plug ONLY. Includes thin retaining tape.
KEY = 0.40            # Per side of fin and tooth
BOTTOM = TOP - HEIGHT
BASE = TOP + BOND
ARM = 7.50
FLOOR = -7.00
ROOF = BASE + 15.0
HALF = 1.70           # Key fin width is 3.4
CAP = 3.35            # 6.7-wide adhesive foot fits all plugs
END = 4.40            # Side tooth reaches 4.4 from centre
LENGTH = 13.10
TAB = 21.80           # Grip projects beyond panel and wire face
RIB = 1.00
# (designator, circuits, centre X, side of profile facing from wires, rib centre Z)
PORTS = [('J1', 4, 16.1, -1, 4.8), ('J2', 3, 35.0, +1, 4.8),
         ('J3', 3, 51.5, -1, 8.0), ('J4', 3, 68.0, +1, 8.0),
         ('J5', 2, 79.7, -1, 11.2)]


def width(port):
    return port[1]*PITCH + .8


def rectangles(port, opening, allowance=0., reduced=False):
    """Axial profile. Punches include perimeter clearances. Each is x1,x2,z1,z2."""
    _, _, _, side, level = port
    g = (KEY if opening else 0) + allowance
    side_gap = XY if opening else 0
    w = width(port)/2 + side_gap + allowance
    # The leading housing may be narrower than the body. Use a deliberately
    # reduced body for wrong-key checks, also shrinking both sides by 0.65 mm.
    floor = BOTTOM - side_gap - allowance
    if reduced:
        floor += 1.25
        w -= .65
    h = BASE + 3.0
    return [
        (-w, w, floor, BASE+g if opening or reduced else TOP),
        (-CAP-g, CAP+g, BASE-g, h+g),
        (-HALF-g, HALF+g, h-g, BASE+LENGTH+g),
        (-(END if side < 0 else HALF)-g, (END if side > 0 else HALF)+g,
         BASE+level-RIB-g, BASE+level+RIB+g)]


def fits(source, destination, inverted=False, allowance=0., reduced=False):
    """Exact lateral fit intervals for a straight insertion at *all* vertical offsets.
    The aperture has a single horizontal interval at every height. Available X
    ranges can change only at pairs of coincident horizontal edges. Test those
    critical heights and one interior point of each open interval.
    """
    profile = rectangles(source, False, -allowance, reduced)
    if inverted:
        profile = [(-b, -a, -d, -c) for a,b,c,d in profile]
    hole = rectangles(destination, True, allowance)
    ys = sorted(set(y for rec in hole for y in rec[2:]))
    bands = []
    for y1,y2 in zip(ys,ys[1:]):
        active = [(x1,x2) for x1,x2,a,b in hole if a <= (y1+y2)/2 <= b]
        assert active and all(a < 0 < b for a,b in active)
        bands.append((min(a for a,b in active), max(b for a,b in active), y1,y2))
    offsets = sorted({round(y-z, 6) for y in ys for rec in profile for z in rec[2:]})
    results = []
    for offset in [0.0]+offsets+[(a+b)/2 for a,b in zip(offsets,offsets[1:])]:
        lo, hi = -math.inf, math.inf
        for a,b,c,d in profile:
            c, d = c+offset, d+offset
            if c < ys[0]-1e-6 or d > ys[-1]+1e-6:
                break
            for x1,x2,y1,y2 in bands:
                if d>y1+1e-6 and c<y2-1e-6:
                    lo,hi = max(lo,x1-a), min(hi,x2-b)
        else:
            if hi>=lo-1e-6:
                results.append((lo,hi,offset))
    return results


def verify():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    board = {p['ref']:p for p in json.loads((HERE.parent/'design.json').read_text())['parts']}
    gaps = []
    for ref,n,x,*_ in PORTS:
        p = board[ref]
        assert p['mpn'] == f'KF2EDGR-3.5-{n}P' and p['rotation'] == 0
        assert abs(p['x']+(n-1)*PITCH/2 - x) < 1e-6 and p['y']==56.5
        assert abs(p['y'] + 9.20 - 1.30 - 64 - STANDOFF) < 1e-6
    for a,b in zip(PORTS,PORTS[1:]):
        gaps.append(round(b[2]-a[2]-(width(a)+width(b))/2 - 2*XY,3))
    assert min(gaps)>=1
    print('Web widths',gaps)
    for inverted in (False,True):
        for p,q in product(PORTS, repeat=2):
            wanted = p==q and not inverted
            nominal = fits(p,q,inverted)
            assert bool(nominal)==wanted, (p,q,inverted,nominal)
            if wanted:
                assert any(a<=0<=b and z==0 for a,b,z in nominal)
            adverse = fits(p,q,inverted,-.12 if wanted else .12,reduced=not wanted)
            assert bool(adverse)==wanted,(p,q,inverted,adverse)
            if wanted:
                assert any(a<=0<=b and z==0 for a,b,z in adverse)
                assert max(max(abs(a),abs(b)) for a,b,z in nominal)<PITCH/2
                loose = fits(p,q,allowance=.12,reduced=True)
                assert max(max(abs(a),abs(b)) for a,b,z in loose) < PITCH/2
    # A quarter turn puts the entire plug+fin height across the port.
    assert BASE+LENGTH-(BOTTOM+1.25)-.24 > max(width(p) for p in PORTS)+2*(XY+.12)
    margin = OUT - STANDOFF - SADDLE - NOSE
    assert margin>3.0 and THICK>=3.0
    print(f'5 matched, 20 cross-port and 25 inverted blocked/accepted as intended; '
          f'{margin:.2f} mm nose stand-off when leading key hits panel.')


def mesh_check(path):
    data = path.read_bytes()
    n, = struct.unpack_from('<I',data,80)
    assert 84+50*n == len(data)
    edges = Counter()
    for i in range(n):
        v = tuple(round(x,5) for x in struct.unpack_from('<9f',data,96+i*50))
        a,b,c = v[:3],v[3:6],v[6:]
        for begin,end in ((a,b),(b,c),(c,a)):
            assert begin!=end
            edges[begin,end] += 1
    assert edges and all(count == edges[b,a] == 1 for (a,b),count in edges.items()), path


def generate():
    import build123d as cad

    def box(left,right,inner,outer,low,high):
        # Use positive distances out from PCB edge, opposite STEP Y.
        return cad.Box(right-left,outer-inner,high-low).translate(
            ((left+right)/2,-(inner+outer)/2,(low+high)/2))

    def prism(rect,x,inner,outer):
        a,b,c,d = rect
        return box(x+a,x+b,inner,outer,c,d)

    def single(shape, name):
        assert shape.is_valid and len(shape.solids())==1 and shape.volume>0, name
        shape.label = name
        # Lay the wire-facing flat end on the print bed.
        print_part = shape.rotate(cad.Axis.X,90)
        print_part = print_part.translate(-print_part.bounding_box().min)
        assert cad.export_stl(print_part, HERE/(name+'.stl'),tolerance=.03)
        mesh_check(HERE/(name+'.stl'))
        return shape

    guide = box(0,92,OUT-THICK,OUT,FLOOR,ROOF)
    for x,a,b in [(4,0,ARM), (88,92-ARM,92)]:
        guide += box(a,b,-7.5,OUT-1,FLOOR,-PCB)
        guide -= cad.Cylinder(1.70,12).translate((x,4,FLOOR))
    for port in PORTS:
        for rect in rectangles(port,True):
            guide -= prism(rect,port[2],OUT-THICK-1,OUT+1)
    guide = single(guide.clean(),'guide')
    single(guide & box(27.5,42.5,0,OUT+1,FLOOR-1,ROOF+1),'coupon-J2')

    keys = []
    for p in PORTS:
        foot,stem,tooth = [prism(r,0,STANDOFF+SADDLE,TAB)
                           for r in rectangles(p,False)[1:]]
        slot = box(-CAP-1,CAP+1,7.2,10.6,BASE+.85,BASE+2.10)
        key = single((foot+stem+tooth-slot).clean(),'key-'+p[0])
        for q in PORTS:
            collision = guide & key.translate((q[2],0,0))
            volume = collision.volume if collision else 0.
            assert (volume>.01)==(p!=q), (p,q,volume)
        mated = key.translate((p[2],0,0))
        mated.label = key.label
        keys.append(mated)
        body = prism(rectangles(p,False)[0],p[2],STANDOFF,STANDOFF+14.7)
        assert not (guide & body)
    assembly = cad.Compound(children=[guide,*keys], label='Rev F keyed harness')
    out = HERE/'keying.step'
    assert cad.export_step(assembly,out)
    loaded = cad.import_step(out)
    assert loaded.is_valid and len(loaded.solids())==6
    assert abs(loaded.volume-assembly.volume)<.01
    print('CAD pair tests passed. STEP round trip preserved six solids and volume.')
    print(f'Guide plus five keys, solid volume {assembly.volume/1000:.2f} cm^3.')


if __name__=='__main__':
    import sys
    verify()
    if '--check-only' in sys.argv:
        for name in ['guide','coupon-J2']+['key-'+p[0] for p in PORTS]:
            mesh_check(HERE/(name+'.stl'))
        print('Seven STL meshes have closed, paired edges.')
    else:
        generate()
