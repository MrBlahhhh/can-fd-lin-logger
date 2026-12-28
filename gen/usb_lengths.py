"""Verify the actual USB centre-line geometry on a saved Rev H board."""
from collections import defaultdict
from math import dist

import pcbnew as k
import planes


def check(pcb):
    """Read actual routed centre-lines in mm, excluding the identical 0603 bodies.

    A6 and B6 have a tee; A7 runs through B7. Walking the endpoints from
    each reversible connector contact avoids counting inactive stubs, or
    counting a common run twice. The isolator regenerates the signal, so
    its two sides must be checked independently.
    """

    def xy(point):
        return point.x, point.y

    def pin(ref, number):
        fp = pcb.FindFootprintByReference(ref)
        return xy(next(q for q in fp.Pads() if q.GetNumber() == str(number)).GetPosition())

    graph = defaultdict(list)
    data = {"UD_P", "UD_M", "DD_P", "DD_M", "DP_PORT", "DM_PORT", "USB_DP", "USB_DM"}
    segments = defaultdict(list)
    for t in pcb.GetTracks():
        if t.GetNetname() not in data:
            continue
        if isinstance(t, k.PCB_VIA) or t.GetLayer() != k.F_Cu or not t.IsLocked():
            raise ValueError("Unexpected layer, via or unlocked segment on "+t.GetNetname())
        if t.GetWidth() != k.FromMM(.2):
            raise ValueError("Unexpected USB trace width on "+t.GetNetname())
        segments[t.GetNetname()].append((planes.mmxy(t.GetStart()), planes.mmxy(t.GetEnd())))
        a, b = xy(t.GetStart()), xy(t.GetEnd())
        graph[a].append(b)
        graph[b].append(a)

    def length(start, end):
        pending = [(start, 0.0)]
        visited = set()
        while pending:
            node, total = pending.pop()
            if node == end:
                return total / k.FromMM(1)
            if node in visited:
                raise ValueError("Unexpected loop in USB data tracks")
            visited.add(node)
            pending.extend((q, total+dist(node, q)) for q in graph[node] if q not in visited)
        raise ValueError(f"No continuous USB centre-line from {start} to {end}")

    def path(ref, n, r, u14):
        return length(pin(ref, n), pin(r, 2)) + length(pin(r, 1), pin("U14", u14))

    lengths = {
        "J6 A": (path("J6", "A6", "R7", 7), path("J6", "A7", "R8", 6)),
        "J6 B": (path("J6", "B6", "R7", 7), path("J6", "B7", "R8", 6)),
        "U3": (path("U3", 14, "R9", 10), path("U3", 13, "R10", 11)),
    }

    for name, (plus, minus) in lengths.items():
        if abs(plus-minus) > .15:
            raise ValueError(f"USB skew over 0.15 mm at {name}: {plus} / {minus}")
    # Check geometric trace clearance, not impedance. The pad fanouts and
    # meanders intentionally vary the gap. KiCad DRC checks the pad edges.
    for plus, minus in (("UD_P", "UD_M"), ("DD_P", "DD_M"),
                        ("DP_PORT", "DM_PORT"), ("USB_DP", "USB_DM")):
        gap = min(planes.sd(a, b, c, d) for a, b in segments[plus] for c, d in segments[minus]) - .2
        if gap < .19999:
            raise ValueError(f"USB trace gap {gap} mm at {plus}/{minus}")
    return lengths
