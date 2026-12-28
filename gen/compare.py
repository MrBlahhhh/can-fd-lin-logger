"""Compare net names, layers, widths, endpoints and via geometry independently of UUIDs."""
import sys
import pcbnew as k


def geometry(filename):
    pcb = k.LoadBoard(filename)
    shapes = []
    for track in pcb.GetTracks():
        via = isinstance(track, k.PCB_VIA)
        drill = track.GetDrillValue() if via else 0
        a,b = sorted((tuple(track.GetStart()),tuple(track.GetEnd())))
        shapes.append((track.GetNetname(),track.GetLayer(),a,b,track.GetWidth(k.F_Cu) if via else track.GetWidth(),drill))
    return sorted(shapes)


saved, rebuilt = map(geometry,sys.argv[1:3])
if saved != rebuilt:
    raise SystemExit("Track or via geometry changed from the checked board")
print(f"Reproduced all {len(saved)} track segments and vias.")
