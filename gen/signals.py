"""Measure actual paths and sample In1 returns. This is not an impedance solver."""
from math import ceil, dist
from collections import Counter
import pcbnew as k
from design import NAME, ROOT
from fault_screen import HOST
import planes


def isolation(pcb):
    """Separate projected copper on every layer. This is functional isolation only."""
    island = [(56,1),(77,1),(77,12),(56,12)]
    main = [(1,1),(55,1),(55,13),(78,13),(78,1),(91,1),(91,63),(1,63)]
    outlines={(k.In1_Cu,"USB_GND"):island, (k.In2_Cu,"USB_VBUS"):island,
              (k.B_Cu,"EF_RTN"):[(17.5,30),(29,30),(29,45),(17.5,45)],
              (k.In2_Cu,"V3V3"):main,
              **{(layer,"GND"):main for layer in (k.F_Cu,k.B_Cu,k.In1_Cu)}}
    for z in pcb.Zones():
        assert z.Outline().OutlineCount()==1
        poly=z.Outline().Outline(0)
        assert [planes.mmxy(poly.CPoint(i)) for i in range(poly.PointCount())] == outlines.pop((z.GetLayer(),z.GetNetname()))
    assert not outlines
    # Reserve 0.8 mm around the host island even under the isolator body.
    for f in pcb.GetFootprints():
        for pad in f.Pads():
            bb=pad.GetBoundingBox()
            x,y,r,b=map(k.ToMM,(bb.GetX(),bb.GetY(),bb.GetRight(),bb.GetBottom()))
            if pad.GetNetname() in HOST or f.GetReference()=="J6":
                assert 56<=x and r<=77 and b<=12, (f.GetReference(),pad.GetNumber())
            else:
                assert r<=55.2 or x>=77.8 or y>=12.8, (f.GetReference(),pad.GetNumber())
    for t in pcb.GetTracks():
        a,b=planes.mmxy(t.GetStart()),planes.mmxy(t.GetEnd())
        radius=k.ToMM(t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth())/2
        if t.GetNetname() in HOST:
            assert all(56+radius<=x<=77-radius and y<=12-radius for x,y in (a,b)), (a,b)
        else:
            assert not isinstance(t,k.PCB_ARC)
            assert not planes.recthit(a,b,(56,0,21,12),radius+.8), (t.GetNetname(),a,b)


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
