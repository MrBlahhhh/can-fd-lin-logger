#!/usr/bin/env python3
"""Produce the complete, offline function schematic used for reading and printing."""
from html import escape

from bus_sheets import can, lin
from check_sheets import check_html, expected_design
from host_sheets import controls, startup, storage, usb, usb_power, watchdog
from power_sheets import power_sheets
from schlib import ROOT, Sheet, text, references


def overview():
    s = Sheet("overview", 0, "Rev I bus logger", 655,
              "Select a block to open its circuit. Each drawing shows only the pins used for that function. "
              "A repeated designator refers to the same part. Dots join wires, bridges cross them, crosses mark unused pins "
              "and matching flags connect separated lines.")
    for name, cls in [("flow", "mk"), ("power", "mk r")]:
        s.items.append(f'<defs><marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" '
                       'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
                       f'<path class="{cls}" d="M0 0L10 5L0 10Z"/></marker></defs>')

    def arrow(x, y, x2, y2, text, power=False):
        cls, name = ("w r", "power") if power else ("w", "flow")
        start = "" if power else ' marker-start="url(#flow)"'
        s.wires.append(f'<polyline class="{cls}" points="{x},{y} {x2},{y2}"'
                       f'{start} marker-end="url(#{name})"/>')
        s.t("rail" if power else "net", (x+x2)//2 + (14 if x == x2 else 0),
            (y+y2)//2 + (4 if x == x2 else -10), text, "start" if x == x2 else "middle")

    def block(sid, num, x, y, title, sub, center=False):
        w, h = (252, 421) if center else (274, 102)
        cls = "b ovbox center" if center else "b ovbox"
        s.items.extend([f'<a class="ovlink" href="#{sid}">',
                        f'<rect class="{cls}" rx="8" x="{x}" y="{y}" width="{w}" height="{h}"/>',
                        text("net", x+18, y+25, f"{num:02d}"),
                        text("ovt", x+18, y+54, title),
                        text("note", x+18, y+79, sub)])
        if center:
            for dy, cls, message in [(132, "sub", "Start and reset"), (157, "note", "EN · BOOT · USB loader"),
                                     (212, "sub", "Live capture and microSD"), (237, "note", "16 MB flash · 8 MB PSRAM"),
                                     (292, "sub", "Transmit control"), (317, "note", "TX requests default low"),
                                     (340, "note", "GPIO4 requests LIN wake")]:
                s.t(cls, x+18, y+dy, message)
        s.items.append("</a>")

    block("input", 1, 24, 18, "Protect the input", "J1 · fuse and disconnect")
    block("rails", 2, 24, 164, "Generate the rails", "TP1–TP4 · 5 V and 3.3 V")
    block("startup", 3, 474, 40, "ESP32-S3", "U3 · ESPS3-32E-N16R8", True)
    block("storage", 12, 24, 284, "Log to microSD", "J7 · one-bit SDMMC")
    block("usb", 4, 24, 404, "USB-C data", "J6 · ESD and isolation")
    block("usbpower", 10, 24, 524, "Bench power from USB", "JP5 · open for data only")
    block("controls", 5, 463, 490, "Gate the requests", "U17 · TX     U19 · SPI CS")
    block("watchdog", 11, 902, 527, "Authorize transmission", "U16 + U21 · U18 timers")
    arrow(161, 120, 161, 164, "VIN_PROTECTED", True)
    arrow(298, 215, 474, 215, "3.3 V", True)
    arrow(298, 335, 474, 335, "SDMMC")
    arrow(298, 432, 474, 432, "D+ / D−")
    arrow(161, 506, 161, 524, "", True)
    s.wires.append('<polyline class="w r" points="24,575 9,575 9,215 24,215" marker-end="url(#power)"/>')
    s.wires.append('<polyline class="w" points="600,461 600,490" marker-end="url(#flow)"/>')
    s.t("net", 613, 479, "Requests")
    s.wires.append('<polyline class="w" points="902,565 737,565" marker-end="url(#flow)"/>')
    s.t("net", 818, 553, "TX_PERMIT", "middle")
    for i, (title, detail, signal) in enumerate([
            ("CAN 1 · FD or Classic", "J2 · MCP2518FD, TJA1051", "SPI A"),
            ("CAN 2 · Classic only", "J3 · TJA1051T/3", "TWAI"),
            ("CAN 3 · FD or Classic", "J4 · MCP2518FD, TJA1051", "SPI B"),
            ("LIN", "J5 · TLIN1029A-Q1", "UART")]):
        y = 41+91*i
        block(f"can{i+1}" if i < 3 else "lin", 6+i, 902, 31+124*i, title, detail)
        base = 82+124*i
        yy = y+41
        # Draw a short dogleg to keep each data link attached to its own block.
        s.wires.append(f'<polyline class="w" points="726,{yy} 818,{yy} 818,{base} 902,{base}" '
                       'marker-start="url(#flow)" marker-end="url(#flow)"/>')
        s.t("net", 773, yy-10, signal, "middle")
    s.t("rail", 326, 573, "Power rails")
    s.t("net", 326, 598, "Signal paths")
    s.t("note", 29, 645, "J1 is the sole vehicle return. USB floats.")
    s.t("note", 463, 637, "Use J2 or J4 for CAN FD.")
    return s


def section(sheets, i):
    s = sheets[i]
    links = []
    if i:
        links.append('<a href="#overview">↑ Overview</a>')
    if i > 1:
        links.append(f'<a href="#{sheets[i-1].sid}">← Previous</a>')
    if i+1 < len(sheets):
        links.append(f'<a href="#{sheets[i+1].sid}">Next →</a>')
    shortcuts = ""
    if not i:
        names = ("12 V", "Rails", "Reset", "USB", "Controls", "CAN 1", "CAN 2", "CAN 3", "LIN", "USB power", "Watchdog", "microSD")
        jumps = [f'<a href="#{sheet.sid}">{name}</a>' for name, sheet in zip(names, sheets[1:], strict=True)]
        shortcuts = '<nav class="jump" aria-label="Jump to circuit">' + "".join(jumps) + "</nav>"
    refs = references(s.refs) if i else "Select a circuit"
    return f"""<section class="sheet" id="{s.sid}">
<div class="tb"><span class="no">{s.no:02d}</span><h3>{escape(s.title)}</h3><span class="refs">{refs}</span></div>
{shortcuts}<figure class="sch"><div class="scroll">{s.svg()}</div>
<figcaption>{escape(s.caption)}</figcaption></figure>
<footer><span>BUS LOGGER / REV I &nbsp; · &nbsp; SHEET {i:02d}</span><nav>{''.join(links)}</nav></footer>
</section>"""


def main():
    sheets = [overview(), *power_sheets(Sheet), startup(), usb(), controls(), can(1), can(2), can(3), lin(),
              usb_power(), watchdog(), storage()]
    assert all(i == sheet.no for i, sheet in enumerate(sheets))
    css = (ROOT / "gen/sheets.css").read_text()
    body = "\n".join(section(sheets, i) for i in range(len(sheets)))
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rev I bus logger · Circuit schematics</title>
<style>{css}</style></head><body><main>
{body}
</main></body></html>
"""
    out = ROOT / "review/schematic.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    check_html(out, *expected_design())


if __name__ == "__main__":
    main()
