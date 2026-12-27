"""One-bit SDMMC on F.Cu. Tune between pad centres including the R24 span."""
def lock(board):
    join=board['join']
    join("R24",1,"U3",18,width=.22)
    join("J7",5,"R24",2,[(36.845,19.35),(37.095,19.6),(37.883,19.6),
                          (38.133,19.85),(38.133,20.45),(37.883,20.7),
                          (37.095,20.7),(36.845,20.95),(36.845,21.9),
                          (37.87,22.925)],.22)
    join("J7",3,"R13",1,width=.22)
    join("R13",1,"U3",19,[(34.645,20.65),(38.19,24.195)],.22)
    join("J7",7,"R14",1,[(39.045,21.35),(39.345,21.65),(39.695,21.65),
                          (39.995,21.35),(39.995,20.295),(40.245,20.045),
                          (40.705,20.045),(40.955,20.295),(40.955,21.35),
                          (41.255,21.65),(41.655,21.65),(41.955,21.35),
                          (41.955,20.45),(42.255,20.15)],.22)
    join("R14",1,"U3",17,[(43.075,21.355),(43.375,21.655)],.22)


def check(pcb):
    """Measure the active one-bit paths, without counting unused pins or detect."""
    import pcbnew as k
    from math import dist
    lengths = {}
    for net in ('SD_CMD','SD_D0','SD_CLK_SRC','SD_CLK'):
        traces=[t for t in pcb.GetTracks() if t.GetNetname()==net]
        assert traces and all(not isinstance(t,k.PCB_VIA) and t.IsLocked()
                              and t.GetLayer()==k.F_Cu and t.GetWidth()==k.FromMM(.22) for t in traces)
        ends = set()
        for t in traces:
            ends.symmetric_difference_update([tuple(t.GetStart()),tuple(t.GetEnd())])
        pads = {tuple(p.GetPosition()) for f in pcb.GetFootprints() for p in f.Pads()
                if p.GetNetname()==net and f.GetReference() not in ("R13","R14")}
        assert ends==pads and len(ends)==2, net
        lengths[net]=sum(dist(t.GetStart(),t.GetEnd()) for t in traces)/k.FromMM(1)
    pads=[p.GetPosition() for p in pcb.FindFootprintByReference("R24").Pads()]
    lengths["R24 span"]=dist(*pads)/k.FromMM(1)
    lengths["CLK total"]=lengths["SD_CLK_SRC"]+lengths["SD_CLK"]+lengths["R24 span"]
    assert max(abs(lengths[k]-lengths["CLK total"]) for k in ("SD_D0","SD_CMD")) < .05
    return lengths
