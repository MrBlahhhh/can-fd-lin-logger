"""Hand-placed reader schematics. Keep terminal and wire geometry in SVG coordinates
so check_sheets.py can verify the drawing independently of the layout helpers.
"""
import json
import re
from html import escape
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = {p["ref"]: p for p in json.loads((ROOT / "design.json").read_text())["parts"]}
RAILS = {"VBAT_IN", "VBAT_FUSED", "VEH_OUT", "VIN_PROTECTED", "V3V3", "V5", "USB_VBUS", "USB_FEED", "USB_SW", "VUSB_ISO"}
DISPLAY = {"V3V3": "3.3 V", "V5": "5 V"}


def text(cls, x, y, content, anchor="start"):
    return (f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">'
            f'{escape(str(content))}</text>')


def path(d, cls="s"):
    return f'<path class="{cls}" d="{d}"/>'


def references(refs):
    """Only abbreviate uninterrupted runs of actual designators."""
    names = []
    for ref in refs:
        prefix, number = re.fullmatch(r"([A-Z]+)([0-9]+)", ref).groups()
        names.append((prefix, int(number)))
    out = []
    for prefix, items in groupby(sorted(names), key=lambda t: t[0]):
        for _, group in groupby(enumerate(items), key=lambda t: t[1][1]-t[0]):
            run = [f"{prefix}{t[1]}" for i, t in group]
            out.append(f"{run[0]}–{run[-1]}" if len(run) > 2 else " · ".join(run))
    return " · ".join(out)


def value(ref):
    v = PARTS[ref]["value"]
    if ref.startswith("R"):
        return v.replace("R", "") + "Ω"
    return (v.replace("uF", " µF").replace("nF", " nF").replace("pF", " pF")
            .replace("MHz", " MHz").replace("120R EN", "120 Ω EN"))


class Sheet:
    def __init__(self, sid, no, title, h, caption):
        self.sid, self.no, self.title, self.h, self.caption = sid, no, title, h, caption
        self.wires, self.items, self.refs = [], [], set()

    def t(self, cls, x, y, content, anchor="start"):
        self.items.append(text(cls, x, y, content, anchor))

    def w(self, net, *points):
        assert len(points) > 1
        for (x, y), (xx, yy) in zip(points, points[1:]):
            assert (x == xx) != (y == yy), (net, points)
        cls = "w r" if net in RAILS else "w"
        pts = " ".join(f"{x},{y}" for x, y in points)
        self.wires.append(f'<polyline class="{cls}" data-net="{net}" points="{pts}"/>')

    def dot(self, net, x, y):
        cls = "dot r" if net in RAILS else "dot"
        self.items.append(f'<circle class="{cls}" data-net="{net}" cx="{x}" cy="{y}" r="3.5"/>')

    def port(self, net, x, y, content):
        self.items.append(f'<g data-port="{net}" data-x="{x}" data-y="{y}">{content}</g>')

    def gnd(self, x, y):
        self.port("GND", x, y, path(f"M{x} {y}v9m-10 0h20m-16 5h12m-9 5h6"))

    def rail(self, net, x, y):
        assert net in RAILS, net
        self.port(net, x, y, path(f"M{x} {y}v-11m-8 0h16", "w r") +
                  text("rail", x, y-18, DISPLAY.get(net, net), "middle"))

    def tag(self, net, x, y, side="r"):
        d = 1 if side == "r" else -1
        width = 8*len(net) + 13
        cls = " r" if net in RAILS else ""
        self.port(net, x, y, path(f"M{x} {y}l{10*d} -12h{width*d}v24h{-width*d}Z", "tag"+cls)
                  + text("tagt"+cls, x+d*(10+width//2), y+4, net, "middle"))

    def part(self, ref, pins, body):
        self.refs.add(ref)
        part = PARTS[ref]
        self.items.append(f'<g data-ref="{ref}" data-value="{escape(part["value"])}">')
        self.items.extend(body)
        for pin, x, y in pins:
            net = part["pins"][str(pin)]
            self.items.append(f'<circle data-pin="{pin}" data-net="{net}" cx="{x}" cy="{y}" r="0"/>')
        self.items.append("</g>")

    def ic(self, ref, x, y, w, h, sides, title=None, label=None):
        """Pins are (side, offset from top or left, physical pad numbers, pin name).
        Same-net stacked pins share a lead and print their physical numbers together.
        """
        tx, ty = label or (x+w//2, y+23)
        body = [f'<rect class="b ic" x="{x}" y="{y}" width="{w}" height="{h}" rx="5"/>',
                text("ref", tx, ty, ref, "middle")]
        title = value(ref) if title is None else title
        if title:
            body.append(text("icname", tx, ty+18, title, "middle"))
        pins = []
        for side, off, pin, name in sides:
            p = str(pin).split(",")
            nets = {PARTS[ref]["pins"][n] for n in p}
            assert len(nets) == 1, (ref, p, nets)
            dx, dy = {"l": (-1, 0), "r": (1, 0), "t": (0, -1), "b": (0, 1)}[side]
            ax = x + (w if dx == 1 else 0) if dx else x + off
            ay = y + (h if dy == 1 else 0) if dy else y + off
            ex, ey = ax+20*dx, ay+20*dy
            body.append(path(f"M{ax} {ay}L{ex} {ey}"))
            pins.extend((n, ex, ey) for n in p)
            if dx:
                body.append(text("pnm", ax-dx*9, ay+4, name, "start" if dx < 0 else "end"))
                body.append(text("pn", ax+dx*4, ay-(9 if nets == {""} else 6), pin, "end" if dx < 0 else "start"))
            else:
                body.append(text("pnm", ax, ay-dy*15+4, name, "middle"))
                body.append(text("pn", ax+5, ay+dy*10+4, pin))
            if nets == {""}:
                body.append(path(f"M{ex-4} {ey-4}l8 8m0 -8l-8 8", "nc"))
        self.part(ref, pins, body)

    def two(self, ref, x, y, direction="v", label=None, title=None):
        """60-unit two-terminal symbols. Pin 1 is top, bottom, left or right."""
        dx, dy, turn = {"v": (0, 1, 90), "u": (0, -1, -90),
                        "h": (1, 0, 0), "l": (-1, 0, 180)}[direction]
        if label is None:
            label = (x+16, y-3, "start") if dy else (x, y-32, "middle")
        a, b, anchor = label
        pins = [(1, x-30*dx, y-30*dy), (2, x+30*dx, y+30*dy)]
        body = [f'<g transform="translate({x} {y}) rotate({turn})">']
        if ref.startswith("R"):
            body.append(path("M-30 0H-16l3 -6 5 12 5 -12 6 12 5 -12 5 12 3 -6H30"))
        elif ref.startswith("C"):
            body.append(path("M-30 0H-4m0 -11v22M4 -11v22M4 0H30"))
            if ref == "C15":
                body.append(path("M-18 -8h8m-4 -4v8"))
        elif ref.startswith("F"):
            body.append(path("M-30 0H30M-16 -6h32v12h-32Z"))
        elif ref.startswith(("SW", "JP")):
            body.append(path("M-30 0H-12M12 0H30M-12 0a3 3 0 1 0 6 0a3 3 0 1 0 -6 0"
                             "M6 0a3 3 0 1 0 6 0a3 3 0 1 0 -6 0"))
            body.append(path("M-9 9H9m-9 0v6" if ref.startswith("SW") else "M-7 -2L8 -13"))
        elif ref == "D8":
            # One line of PESD2CANFD24V. Pin 1 is the bus, pin 3 the common.
            body += [path("M-30 0H-13M-17 -10h4v20h4M-12 0H12M13 0H30M9 -10h4v20h4"),
                     path("M-12 0L-2 -8V8ZM12 0L2 -8V8Z", "f"),
                     path("M-4 -27l8 8m0 -8l-8 8", "nc")]
            pins = [pins[0], (3, *pins[1][1:]), (2, x+23*dy, y-23*dx)]
        elif ref == "D2":
            body.append(path("M-30 0H-10M10 0H30M-4 -10h4v20h4"))
            body.append(path("M-10 -8V8L0 0ZM10 -8V8L0 0Z", "f"))
        elif ref.startswith("D"):
            # Pins 1/2 are K/A on D1, D3, D4, D10, D11, D12 and D13. D9 has A/NC/K.
            if ref == "D9":
                body.append('<g transform="rotate(180)">')
            body.append(path("M-30 0H-7M7 0H30"))
            body.append(path("M7 -9V9L-7 0Z", "f"))
            body.append(path({"D1": "M-11 -6v-4h4v20h4v-4",
                              "D11": "M-11 -6v-4h4v20h4v-4",
                              "D13": "M-11 -6v-4h4v20h4v-4",
                              "D10": "M-11 -10h4v20h4"}
                             .get(ref, "M-7 -10V10")))
            if ref in ("D3", "D4"):
                body.append(path("M-4 12l-8 8m0 -5v5h5M5 12l-8 8m0 -5v5h5"))
            if ref == "D9":
                body.append("</g>")
            if ref == "D9":
                pins[1:] = [(3, x+30*dx, y+30*dy)]
                pins.append((2, x+23*dy, y-23*dx))
                body.append(path("M-4 -27l8 8m0 -8l-8 8", "nc"))
        else:
            raise ValueError(ref)
        body.extend(["</g>", text("ref", a, b, ref, anchor),
                     text("val", a, b+16, title or value(ref), anchor)])
        if ref in {"D8", "D9"}:
            for pin, px, py in pins:
                if pin == 2:
                    body.append(text("pn", px, py-10, pin, "middle"))
                else:
                    body.append(text("pn", px-8, py+(11 if py < y else -4), pin, "end"))
        self.part(ref, pins, body)

    def crossover(self, x, y):
        """A small bridge at a crossing without an electrical junction."""
        arc = f"M{x} {y-6}a6 6 0 0 1 0 12"
        self.items.extend([path(f"M{x} {y-6}v12", "clear"), path(f"M{x-4} {y}h8", "w"),
                           path(arc, "clear bridge"), path(arc, "w")])

    def tp(self, ref, x, y):
        self.part(ref, [(1, x, y)], [f'<circle class="b" cx="{x}" cy="{y}" r="5"/>',
                                    text("ref", x, y-13, ref, "middle")])

    def svg(self):
        drawing = "\n".join(self.wires+self.items)
        return (f'<svg viewBox="0 0 1200 {self.h}" role="img" aria-label="{escape(self.title)}">\n'
                f'{drawing}\n</svg>')
