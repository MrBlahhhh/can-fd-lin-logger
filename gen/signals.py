"""Measure actual paths and sample In1 returns. This is not an impedance solver."""
from math import ceil, dist
from collections import Counter
import pcbnew as k
from design import NAME, ROOT
from fault_screen import HOST
import planes


def isolation(pcb):
    """Separate projected copper on every layer. This is functional isolation only."""
    island = [(56,1),(85,1),(85,7.7),(79.2,7.7),(79.2,19.9),(77.4,19.9),(77.4,22.9),(71,22.9),(71,12),(56,12)]
    main = [(1,1),(55,1),(55,13),(70,13),(70,23.9),(78.4,23.9),(78.4,20.9),(80.2,20.9),(80.2,8.7),(86,8.7),(86,1),
            (91,1),(91,79),(1,79)]
    outlines={(k.In1_Cu,"USB_GND"):island, (k.In2_Cu,"USB_VBUS"):island,
              (k.B_Cu,"EF_RTN"):[(17.5,46),(29,46),(29,61),(17.5,61)],
              (k.In2_Cu,"V3V3"):main,
              **{(layer,"GND"):main for layer in (k.F_Cu,k.B_Cu,k.In1_Cu)}}
    for z in pcb.Zones():
        assert z.Outline().OutlineCount()==1
        poly=z.Outline().Outline(0)
        assert [planes.mmxy(poly.CPoint(i)) for i in range(poly.PointCount())] == outlines.pop((z.GetLayer(),z.GetNetname()))
    assert not outlines
    # Reserve 0.8 mm around the host island even under the isolator and U15.
    # The island runs to the board edge here because J6 overhangs it.
    region = [(x,-5 if y==1 else y) for x,y in island]
    edges = list(zip(region,region[1:]+region[:1]))
    def inside(p):
        return sum((a[1]>p[1])!=(b[1]>p[1]) and
                   p[0]<a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1]) for a,b in edges)%2==1
    def edge_gap(a,b):
        return min(planes.sd(a,b,c,d) for c,d in edges)
    for f in pcb.GetFootprints():
        for pad in f.Pads():
            bb=pad.GetBoundingBox()
            x,y,r,b=map(k.ToMM,(bb.GetX(),bb.GetY(),bb.GetRight(),bb.GetBottom()))
            box=[(x,y),(r,y),(r,b),(x,b)]
            gap=min(edge_gap(p,q) for p,q in zip(box,box[1:]+box[:1]))
            if pad.GetNetname() in HOST or f.GetReference()=="J6":
                assert all(map(inside,box)) and gap>0, (f.GetReference(),pad.GetNumber())
            else:
                assert not any(map(inside,box)) and gap>=.8, (f.GetReference(),pad.GetNumber(),gap)
    for t in pcb.GetTracks():
        a,b=planes.mmxy(t.GetStart()),planes.mmxy(t.GetEnd())
        radius=k.ToMM(t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth())/2
        if t.GetNetname() in HOST:
            assert inside(a) and inside(b) and edge_gap(a,b)>=radius, (t.GetNetname(),a,b)
        else:
            assert not isinstance(t,k.PCB_ARC)
            assert not inside(a) and edge_gap(a,b)>=radius+.8, (t.GetNetname(),a,b)


def check(pcb):
    isolation(pcb)
    mm = k.FromMM
    groups = {"USB_GND":{"UD_P","UD_M","DP_PORT","DM_PORT"},
              "GND":{"USB_DP","USB_DM","DD_P","DD_M","SD_CLK","SD_CLK_SRC","SD_CMD","SD_D0"}}
    refs = {z.GetNetname():z.GetFilledPolysList(k.In1_Cu)
            for z in pcb.Zones() if z.GetLayer()==k.In1_Cu}
    counts = Counter()
    holes = Counter()
    for track in pcb.GetTracks():
        n = track.GetNetname()
        a,b = track.GetStart(),track.GetEnd()
        for g,nets in groups.items():
            if n in nets:
                steps = ceil(dist(a,b)/mm(.025))
                for i in range(steps+1):
                    p=k.VECTOR2I(round(a.x+(b.x-a.x)*i/steps),round(a.y+(b.y-a.y)*i/steps))
                    counts[n] += 1
                    if not refs[g].Contains(p):
                        holes[n] += 1
    print("Ground samples",sum(counts.values()),"missing",dict(holes))
    assert not holes
    assert set(counts) == set.union(*groups.values())
    return sum(counts.values())

if __name__ == "__main__":
    pcb = k.LoadBoard(str(ROOT / (NAME+".kicad_pcb")))
    check(pcb)
