"""One traceable signal path per harness port. The two FD channels share a layout."""
from schlib import Sheet, text, path


def bypass(s, ref, x, y, net):
    s.rail(net, x, y-30)
    s.two(ref, x, y)
    s.gnd(x, y+30)


def tx_gate(s, n, tx, y):
    """In-line gate. y is the data line, y+60 is its active-high enable."""
    oe = f"TX_EN{n}" if n < 4 else "TX_EN_LIN"
    out = f"TXD{n}" if n < 4 else "LIN_TXD"
    s.ic(f"U{n+8}", 334, y-66, 142, 160, [
        ("l", 66, 2, "A"), ("l", 126, 1, "OE"), ("r", 66, 4, "Y"),
        ("t", 71, 5, "VCC"), ("b", 71, 3, "GND")],
        label=(405, y+2))
    s.rail("V3V3", 405, y-86)
    s.gnd(405, y+114)
    s.w(tx, (165, y), (314, y))
    s.w(out, (496, y), (584, y))
    s.t("net", 550, y-9, out, "end")
    # Pull-ups on both sides hold a recessive data level when the gate is off.
    for i, net, x in [(5, tx, 205), (4, out, 557)]:
        s.two(f"R{n}0{i}", x, y-45, "u", label=(x-15, y-48, "end") if i == 4 else None)
        s.rail("V3V3", x, y-75)
        s.w(net, (x, y-15), (x, y))
        s.dot(net, x, y)
    s.two(f"R{n}03", 252, y+99)
    s.w(oe, (252, y+60), (252, y+69))
    s.dot(oe, 252, y+60)
    s.gnd(252, y+129)
    if n in (1, 3):
        s.tag(oe, 235, y+60, "l")
        s.w(oe, (235, y+60), (314, y+60))
    else:
        s.w(oe, (165, y+60), (314, y+60))
        s.t("net", 181, y+51, oe)


def can_plug(s, n, y):
    """Transceiver outputs, termination branch, dual clamp and actual plug pin order."""
    lo, hi, term = f"CAN{n}_L", f"CAN{n}_H", f"TERM{n}"
    s.ic(f"J{n+1}", 1056, y-72, 126, 263, [
        ("l", 72, 1, "L"), ("l", 218, 2, "H"), ("l", 244, 3, "GND")],
        title="CLASSICAL" if n == 2 else "CAN FD")
    s.w("GND", (1036, y+172), (1014, y+172), (1014, y+196))
    s.gnd(1014, y+196)
    s.w(lo, (779, y), (1036, y))
    s.w(hi, (779, y+146), (1036, y+146))
    s.t("net", 884, y-9, lo)
    s.t("net", 884, y+137, hi)
    s.two(f"JP{n}", 827, y+38, title="open")
    s.two(f"R{n}06", 827, y+105)
    s.w(lo, (827, y), (827, y+8))
    s.w(term, (827, y+68), (827, y+75))
    s.w(hi, (827, y+135), (827, y+146))
    s.dot(lo, 827, y)
    s.dot(hi, 827, y+146)
    # Tap both lines from the outside. The TVS is drawn between them so
    # neither tap crosses its neighbour on the way to the connector.
    s.ic(f"D{n+4}", 911, y+37, 78, 72, [
        ("t", 39, 1, "L"), ("b", 39, 2, "H"), ("r", 36, 3, "G")],
        title="", label=(935, y+78))
    s.t("val", 901, y+187, f"D{n+4} · PESD2CANFD24V", "middle")
    s.w(lo, (950, y), (950, y+17))
    s.w(hi, (950, y+129), (950, y+146))
    s.dot(lo, 950, y)
    s.dot(hi, 950, y+146)
    s.w("GND", (1009, y+73), (1020, y+73))
    s.gnd(1020, y+73)


def spi(s, n):
    a = n == 1
    host = "A" if a else "B"
    s.ic("U3", 18, 54, 130, 252, [
        ("r", 67, 24 if a else 25, "IO47" if a else "IO48"),
        ("r", 101, 23 if a else 35, "IO21" if a else "IO42"),
        ("r", 135, 31 if a else 9, "IO38" if a else "IO16"),
        ("r", 169, 10 if a else 8, "IO17" if a else "IO15"),
        ("r", 203, 32 if a else 7, "IO39" if a else "IO7"),
        ("r", 232, 20 if a else 22, "IO12" if a else "IO14")], title="ESP32-S3")
    s.ic(f"U{n+4}", 426, 54, 150, 234, [
        ("l", 67, 25, "CS_N"), ("l", 101, 3, "INT_N"),
        ("l", 135, 22, "SCK"), ("l", 169, 23, "SDI"), ("l", 203, 24, "SDO"),
        ("r", 94, 5, "OSC1"), ("r", 184, 4, "OSC2"),
        ("t", 39, 26, "VDD"), ("b", 84, 7, "VSS")],
        label=(523, 80))
    s.rail("V3V3", 465, 34)
    s.gnd(510, 308)
    for i, net in enumerate([f"CS{n}_N", f"IRQ{n}_N", f"{host}_SCK", f"{host}_MOSI", f"{host}_MISO"]):
        y = 121+34*i
        if i == 4 and not a:
            s.two("R23", 286, y, "h", label=(286, 284, "middle"))
            s.w("B_MISO_CPU", (168, y), (256, y))
            s.w("B_MISO", (316, y), (406, y))
            s.t("net", 175, y-7, "B_MISO_CPU")
        else:
            s.w(net, (168, y), (406, y))
        s.t("net", 361, y-8, net, "middle")
        if i < 2:
            x = 190+85*i
            s.two(f"R{n}0{i+1}", x, 68, "u")
            s.rail("V3V3", x, 38)
            s.w(net, (x, 98), (x, y))
            s.dot(net, x, y)
    s.crossover(275, 121)
    s.w(f"TX_EN{n}", (168, 286), (186, 286))
    s.tag(f"TX_EN{n}", 186, 286)
    s.t("sub", 634, 54, "40 MHz clock")
    # Case pads 2 and 4 share the ground lead. The load caps go to GND.
    s.part(f"Y{n}", [(1, 676, 163), (3, 676, 223), (2, 640, 193), (4, 640, 193)], [
        path("M676 163V181M664 181H688M664 205H688M676 205V223"
             "M661 186H691V200H661ZM640 193H653M653 178V208"),
        text("ref", 701, 198, f"Y{n}"), text("pn", 682, 177, "1"),
        text("pn", 682, 220, "3"), text("pn", 634, 186, "2,4", "end")])
    s.gnd(640, 193)
    for i, (side, y) in enumerate([("IN", 148), ("OUT", 238)]):
        net = f"OSC{n}_{side}"
        s.w(net, (596, y), (734, y))
        s.w(net, (676, y), (676, y+15 if not i else y-15))
        s.dot(net, 676, y)
        s.two(f"C{n}0{5+i}", 764, y, "h")
        s.gnd(794, y)


def can(n):
    classic = n == 2
    title = f"CAN {n}  ·  " + ("Classical CAN via TWAI" if classic else f"CAN FD via SPI {'A' if n == 1 else 'B'}")
    note = {1: "GPIO12 enables U9. The MCP251863 sends TXCAN through the gate and reads RXD directly.",
            2: "GPIO13 enables U10. GPIO41 receives directly from U6. Use J3 only on a Classical CAN network.",
            3: "GPIO14 enables U11. R23 separates the SPI B return from GPIO7 during startup."}[n]
    s = Sheet(f"can{n}", 5+n, title, 650,
              f"{note} Leave JP{n} open unless J{n+1} is a bus endpoint that needs 120 Ω termination.")
    y = 289 if classic else 414
    tx = "TWAI_TX" if classic else f"TXCAN{n}"
    rx = "TWAI_RX" if classic else f"RX{n}"
    if classic:
        s.ic("U3", 19, y-72, 126, 266, [
            ("r", 72, 33, "IO40"), ("r", 132, 21, "IO13"), ("r", 230, 34, "IO41")], title="ESP32-S3")
        s.t("sub", 40, 71, "Transmit enable")
        s.t("note", 40, 99, "R203 holds OE low while GPIO13 floats.")
        s.t("note", 40, 121, "R204 holds TXD high when U10 is off.")
        s.t("sub", 604, 71, "Logic and bus supplies")
        s.t("note", 604, 99, "U6 uses 3.3 V on VIO and 5 V on VCC.")
        s.t("note", 604, 121, "Pin 8 selects normal mode.")
        s.t("sub", 62, 559, "U10 and U6 bypass")
        for i, cap in enumerate([207, 201, 203, 204]):
            bypass(s, f"C{cap}", 410+176*i, 588, "V3V3" if i < 2 else "V5")
    else:
        spi(s, n)
        s.t("sub", 823, 36, "Logic and bus supplies")
        for i, cap in enumerate([1, 2, 7, 3, 4]):
            x = 823+77*i
            bypass(s, f"C{100*n+cap}", x, 120, "V3V3" if i < 3 else "V5")
        s.ic(f"U{4+n}", 866, 214, 223, 89, [
            ("l", 24, 2, "CLKO"), ("l", 49, 8, "INT1"), ("l", 74, 9, "INT0"),
            ("r", 49, "6,12,15,19,21,27", "NC")], title="unused", label=(998, 248))
        s.ic(f"U{4+n}", 19, y-65, 126, 264, [
            ("r", 65, 28, "TXCAN"), ("r", 223, 1, "RXCAN")], title="MCP251863")
        s.t("note", 82, y+49, "Controller", "middle")
    tx_gate(s, n, tx, y)
    s.t("net", 221, y-9, tx)
    s.ic(f"U{4+n}", 604, y-64, 155, 259, [
        ("l", 64, 1 if classic else 20, "TXD"), ("l", 222, 4 if classic else 11, "RXD"),
        ("t", 42, 5 if classic else 14, "VIO"), ("t", 113, 3 if classic else 13, "VCC"),
        ("r", 64, 6 if classic else 16, "CANL"), ("r", 210, 7 if classic else 17, "CANH"),
        ("b", 40, 8 if classic else 18, "S" if classic else "STBY"),
        ("b", 116, 2 if classic else 10, "GND")], label=(682, y+35))
    s.t("note", 682, y+89, "Transceiver", "middle")
    s.rail("V3V3", 646, y-84)
    s.rail("V5", 717, y-84)
    s.gnd(644, y+215)
    s.gnd(720, y+215)
    s.w(rx, (165, y+158), (584, y+158))
    s.t("net", 503, y+147, f"← {rx}")
    can_plug(s, n, y)
    return s


def lin():
    s = Sheet("lin", 9, "Receive and drive LIN", 630,
              "GPIO2 enables U12. U8 sends the bus state back to GPIO6 even during transmission. "
              "Leave JP4 open on a vehicle bus. Fit it only when this board supplies the commander pull-up.")
    s.ic("U3", 19, 244, 126, 305, [
        ("r", 86, 39, "IO1"), ("r", 146, 38, "IO2"), ("r", 261, 6, "IO6")], title="ESP32-S3")
    tx_gate(s, 4, "LIN_TX", 330)
    s.t("net", 228, 321, "LIN_TX")
    s.ic("U8", 604, 262, 183, 287, [
        ("l", 68, 4, "TXD"), ("l", 243, 1, "RXD"),
        ("t", 40, 2, "EN"), ("t", 128, 7, "VSUP"),
        ("r", 68, 6, "LIN"), ("r", 191, "3,8", "NC"), ("b", 90, 5, "GND")],
        label=(696, 384))
    s.gnd(694, 569)
    s.two("R18", 644, 186, "u")
    s.rail("V3V3", 644, 156)
    s.w("LIN_EN", (644, 216), (644, 242))
    s.rail("VIN_PROTECTED", 732, 116)
    s.w("VIN_PROTECTED", (732, 116), (732, 242))
    s.w("VIN_PROTECTED", (732, 137), (784, 137), (784, 156))
    s.dot("VIN_PROTECTED", 732, 137)
    s.two("C10", 784, 186)
    s.gnd(784, 216)
    s.two("R17", 513, 436, "u")
    s.rail("V3V3", 513, 406)
    s.w("LIN_RX", (513, 466), (513, 505))
    s.dot("LIN_RX", 513, 505)
    s.w("LIN_RX", (165, 505), (584, 505))
    s.t("net", 332, 495, "← LIN_RX")
    s.t("sub", 46, 59, "UART and transmit control")
    s.t("note", 46, 87, "R17 pulls the receive line high.")
    s.t("note", 46, 110, "R18 keeps the transceiver enabled.")
    s.t("note", 46, 133, "R403 keeps the transmit gate off at reset.")
    bypass(s, "C407", 405, 113, "V3V3")
    s.t("note", 405, 186, "U12 bypass", "middle")
    s.ic("J5", 1060, 254, 116, 208, [
        ("l", 76, 1, "LIN"), ("l", 172, 2, "GND")])
    s.w("GND", (1040, 426), (1025, 426), (1025, 466))
    s.gnd(1025, 466)
    s.w("LIN", (807, 330), (1040, 330))
    s.t("net", 857, 321, "LIN")
    s.rail("VIN_PROTECTED", 941, 47)
    s.two("D9", 941, 89, label=(977, 86, "start"))
    s.w("VIN_PROTECTED", (941, 47), (941, 59))
    s.two("R406", 941, 177)
    s.w("LIN_D", (941, 119), (941, 147))
    s.two("JP4", 941, 266, title="open")
    s.w("LIN_BIAS", (941, 207), (941, 236))
    s.w("LIN", (941, 296), (941, 330))
    s.dot("LIN", 941, 330)
    s.t("sub", 1055, 141, "Commander")
    s.t("sub", 1055, 162, "bias")
    for x, ref in [(849, "C11"), (941, "D8")]:
        s.w("LIN", (x, 330), (x, 384))
        if x != 941:
            s.dot("LIN", x, 330)
        s.two(ref, x, 414, "u" if ref == "D8" else "v", title="PESD1LIN" if ref == "D8" else None)
        s.gnd(x, 444)
    s.t("note", 843, 538, "D8 pin 2 goes to LIN. Pin 1 goes to GND.")
    s.t("note", 843, 561, "D9 pin 2 is unused.")
    return s
