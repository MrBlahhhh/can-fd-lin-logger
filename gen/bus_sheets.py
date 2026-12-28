"""One traceable signal path per harness port. The two FD channels share a layout."""
from schlib import Sheet


def bypass(s, ref, x, y, net):
    s.rail(net, x, y-30)
    s.two(ref, x, y)
    s.gnd(x, y+30)


def silent(s, n, y):
    """Pin 8 of the transceiver. y is the pin height."""
    net = f"SILENT{n}"
    enable = f"TX_EN{n}"
    s.ic(f"Q{n+1}", 345, y-36, 130, 70,
         [("l",36,1,"G"), ("b",65,2,"S"), ("r",36,3,"D")], label=(410,y-16))
    s.gnd(410,y+54)
    s.tag(enable, 275, y, "l")
    s.w(enable, (275,y), (325,y))
    s.w(enable, (303,y), (303,y+37), (289,y+37))
    s.dot(enable,303,y)
    s.two(f"R{n}07",259,y+37,"l",label=(267,y+57,"middle"))
    s.w("GND", (229, y+37), (204, y+37))
    s.gnd(204,y+37)
    s.w(net, (495,y), (584,y))
    s.dot(net,549,y)
    s.w(net, (549,y), (549,y-12))
    s.two(f"R{n}03",549,y-42,"u",label=(533,y-45,"end"))
    s.w("V3V3", (549,y-72), (549,y-112))
    s.crossover(549, y-79)
    s.rail("V3V3",549,y-112)


def tx_pullup(s, ref, net, x, y, label=None):
    """Hold the data line recessive with nothing driving it."""
    s.two(ref, x, y-45, "u", label=label)
    s.rail("V3V3", x, y-75)
    s.w(net, (x, y-15), (x, y))
    s.dot(net, x, y)


def lin_gate(s, y):
    """Q1 in line. y is the data line, y+60 is its active-high enable."""
    s.ic("Q1", 334, y-66, 142, 160, [
        ("l", 66, 2, "S"), ("l", 126, 1, "G"), ("r", 66, 3, "D")], label=(405, y-2))
    s.w("LIN_TX", (165, y), (314, y))
    s.w("LIN_TXD", (496, y), (584, y))
    s.t("net", 550, y-9, "LIN_TXD", "end")
    s.two("R404", 574, y-45, "u", label=(559, y-48, "end"))
    s.tag("LIN_HOLD", 574, y-75, "l")
    s.w("LIN_TXD", (574, y-15), (574, y))
    s.dot("LIN_TXD", 574, y)
    s.two("R403", 252, y+99)
    s.w("TX_EN_LIN", (252, y+60), (252, y+69))
    s.dot("TX_EN_LIN", 252, y+60)
    s.gnd(252, y+129)
    s.w("TX_EN_LIN", (245, y+60), (314, y+60))
    s.tag("TX_EN_LIN", 245, y+60, "l")


def can_plug(s, n, y):
    """Transceiver outputs, dual clamp and actual plug pin order."""
    lo, hi = f"CAN{n}_L", f"CAN{n}_H"
    s.ic(f"J{n+1}", 1056, y-72, 126, 263, [
        ("l", 72, 1, "L"), ("l", 218, 2, "H"), ("l", 244, 3, "NC")],
        title="CLASSICAL" if n == 2 else "CAN FD")
    s.w(lo, (779, y), (1036, y))
    s.w(hi, (779, y+146), (1036, y+146))
    s.t("net", 884, y-9, lo)
    s.t("net", 884, y+137, hi)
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
    s.ic("U3", 18, 54, 130, 232, [
        ("r", 101, 23 if a else 35, "IO21" if a else "IO42"),
        ("r", 135, 31 if a else 9, "IO38" if a else "IO16"),
        ("r", 169, 10 if a else 11, "IO17" if a else "IO18"),
        ("r", 203, 32 if a else 7, "IO39" if a else "IO7")], title="ESP32-S3")
    s.ic(f"U{n+8}", 426, 54, 150, 234, [
        ("l", 67, 13, "CS_N"), ("l", 101, 4, "INT_N"),
        ("l", 135, 10, "SCK"), ("l", 169, 11, "SDI"), ("l", 203, 12, "SDO"),
        ("r", 94, 6, "OSC1"), ("r", 184, 5, "OSC2"),
        ("t", 39, 14, "VDD"), ("b", 84, 7, "VSS")],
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
        elif i == 0:
            s.tag(net, 237, y, "l")
            s.w(net, (237, y), (406, y))
        else:
            s.w(net, (168, y), (406, y))
        if i:
            s.t("net", 361, y-8, net, "middle")
        if i < 2:
            x = 348 if i == 0 else 268
            s.two(f"R{n}0{i+1}", x, 68, "u")
            s.rail("V3V3", x, 38)
            s.w(net, (x, 98), (x, y))
            s.dot(net, x, y)
    s.crossover(268, 121)
    # OE and VDD both go to 3.3 V. External CMOS clock into OSC1 only.
    s.ic(f"Y{n}", 726, 95, 120, 146, [
        ("l", 53, 3, "OUT"), ("t", 26, 1, "OE"), ("t", 94, 4, "VDD"),
        ("b", 64, 2, "GND")], title="40 MHz CMOS", label=(786, 179))
    s.rail("V3V3", 752, 75)
    s.rail("V3V3", 820, 75)
    s.gnd(790, 261)
    s.two(f"R{n}05", 652, 148, "l")
    s.w(f"OSC{n}_IN", (596, 148), (622, 148))
    s.w(f"CLK{n}_SRC", (682, 148), (706, 148))
    bypass(s, f"C{n}05", 654, 230, "V3V3")


def can(n):
    classic = n == 2
    title = f"CAN {n}  ·  " + ("Classical CAN via TWAI" if classic else f"CAN FD via SPI {'A' if n == 1 else 'B'}")
    note = (f"U17 on sheet 5 requires REQ{n} and TX_PERMIT high to turn on Q{n+1} and pull S low. "
            + ("A two-node link needs one receiver that can acknowledge frames." if classic else
               "U19 inverts the chip select request."))
    s = Sheet(f"can{n}", 5+n, title, 650,
              f"{note} Leave J{n+1}.3 empty. Terminate only at the two ends of the cable.")
    y = 289 if classic else 414
    tx = "TWAI_TX" if classic else f"TXCAN{n}"
    rx = "TWAI_RX" if classic else f"RXCAN{n}"
    if classic:
        s.ic("U3", 19, y-72, 126, 266, [
            ("r", 72, 33, "IO40"), ("r", 230, 34, "IO41")], title="ESP32-S3")
        s.t("sub", 40, 71, "Silent at startup")
        s.t("note", 40, 99, "R203 holds S high when Q3 is off.")
        s.t("note", 40, 121, "R204 holds TXD high while GPIO40 floats.")
        s.t("sub", 604, 71, "Logic and bus supplies")
        s.t("note", 604, 99, "U6 uses 3.3 V on VIO and 5 V on VCC.")
        s.t("note", 604, 121, "RXD stays live in silent mode.")
        s.t("sub", 62, 559, "U6 bypass")
        for i, cap in enumerate([201, 203, 204]):
            bypass(s, f"C{cap}", 410+176*i, 588, "V3V3" if i < 1 else "V5")
    else:
        spi(s, n)
        s.t("sub", 878, 36, "Logic and bus supplies")
        for i, cap in enumerate([1, 2, 3, 4]):
            x = 892+78*i
            bypass(s, f"C{100*n+cap}", x, 120, "V3V3" if i < 2 else "V5")
        s.ic(f"U{8+n}", 912, 214, 223, 89, [
            ("l", 24, 3, "CLKO"), ("l", 49, 8, "INT1"), ("l", 74, 9, "INT0")],
            title="unused", label=(1044, 248))
        s.ic(f"U{8+n}", 19, y-65, 126, 264, [
            ("r", 65, 1, "TXCAN"), ("r", 223, 2, "RXCAN")])
        s.t("note", 82, y+49, "Controller", "middle")
    s.w(tx, (165, y), (584, y))
    tx_pullup(s, f"R{n}04", tx, 330, y)
    silent(s, n, y+79)
    s.t("net", 221, y-9, tx)
    s.ic(f"U{4+n}", 604, y-64, 155, 259, [
        ("l", 64, 1, "TXD"), ("l", 143, 8, "S"), ("l", 222, 4, "RXD"),
        ("t", 42, 5, "VIO"), ("t", 113, 3, "VCC"),
        ("r", 64, 6, "CANL"), ("r", 210, 7, "CANH"),
        ("b", 116, 2, "GND")], label=(682, y+35))
    s.t("note", 682, y+110, "Transceiver", "middle")
    s.rail("V3V3", 646, y-84)
    s.rail("V5", 717, y-84)
    s.gnd(720, y+215)
    s.w(rx, (165, y+158), (584, y+158))
    s.t("net", 503, y+147, f"← {rx}")
    can_plug(s, n, y)
    return s


def lin():
    s = Sheet("lin", 9, "Receive and drive LIN", 685,
              "U20 delays wake after GPIO4 goes high and inhibits U8 on low logic voltage. "
              "U17 gates GPIO2 with TX_PERMIT. D13 and C30 sustain the TXD pull-up briefly. "
              "Close JP4 only for bench commander bias.")
    s.ic("U3", 19, 263, 126, 262, [
        ("r", 13, 4, "IO4"), ("r", 67, 39, "IO1"), ("r", 242, 6, "IO6")], title="ESP32-S3", label=(82,441))
    lin_gate(s, 330)
    s.t("net", 228, 321, "LIN_TX")
    s.ic("U8", 604, 262, 183, 287, [
        ("l", 68, 4, "TXD"), ("l", 243, 1, "RXD"),
        ("t", 40, 2, "EN"), ("t", 128, 7, "VSUP"),
        ("r", 68, 6, "LIN"), ("r", 191, "3,8", "NC"), ("b", 90, 5, "GND")],
        label=(696, 384))
    s.gnd(694, 569)
    s.w("LIN_WAKE", (165, 276), (201, 276))
    s.tag("LIN_WAKE", 201, 276)
    s.ic("U20", 207, 58, 198, 144, [
        ("t", 49, 6, "VDD"), ("b", 98, 2, "GND"),
        ("l", 50, 3, "MR_N"), ("l", 110, 5, "SENSE"),
        ("r", 68, 1, "RESET_N"), ("r", 113, 4, "CT")], label=(338, 80))
    s.rail("V3V3", 256, 38)
    s.gnd(305, 222)
    s.rail("V3V3", 44, 44)
    s.two("R45", 44, 74, label=(60, 62, "start"))
    s.w("LOGIC_SENSE", (44, 104), (44, 175))
    s.w("LOGIC_SENSE", (44, 168), (187, 168))
    s.t("net", 54, 158, "LOGIC_SENSE")
    s.dot("LOGIC_SENSE", 44, 168)
    s.two("R46", 44, 205)
    s.gnd(44, 235)
    s.w("LIN_WAKE", (148, 108), (187, 108))
    s.tag("LIN_WAKE", 148, 108, "l")
    s.dot("LIN_WAKE", 169, 108)
    s.w("LIN_WAKE", (169, 108), (169, 175))
    s.crossover(169, 168)
    s.two("R18", 169, 205, label=(154, 201, "end"))
    s.gnd(169, 235)
    s.w("LIN_EN", (425, 126), (644, 126), (644, 242))
    s.t("net", 457, 117, "LIN_EN")
    s.dot("LIN_EN", 566, 126)
    s.w("LIN_EN", (566, 126), (566, 100))
    s.two("R47", 566, 70)
    s.rail("V3V3", 566, 40)
    bypass(s, "C29", 463, 194, "V3V3")
    s.rail("VEH_OUT", 732, 116)
    s.w("VEH_OUT", (732, 116), (732, 242))
    s.w("VEH_OUT", (732, 137), (784, 137), (784, 156))
    s.dot("VEH_OUT", 732, 137)
    s.two("C10", 784, 186)
    s.gnd(784, 216)
    s.two("R17", 513, 436, "u")
    s.rail("V3V3", 513, 406)
    s.w("LIN_RX", (513, 466), (513, 505))
    s.dot("LIN_RX", 513, 505)
    s.w("LIN_RX", (165, 505), (584, 505))
    s.t("net", 332, 495, "← LIN_RX")
    y = 585
    s.rail("V3V3", 79, y-21)
    s.w("V3V3", (79, y-21), (79, y), (142, y))
    s.two("R48", 172, y, "h")
    s.w("LIN_CHARGE", (202, y), (350, y))
    s.t("net", 276, y-10, "LIN_CHARGE", "middle")
    s.two("D13", 380, y, "l")
    s.w("LIN_HOLD", (410, y), (475, y))
    s.tag("LIN_HOLD", 475, y)
    s.dot("LIN_HOLD", 451, y)
    s.w("LIN_HOLD", (451, y), (451, y+8))
    s.two("C30", 451, y+38)
    s.gnd(451, y+68)
    s.ic("J5", 1060, 254, 116, 208, [
        ("l", 76, 1, "LIN"), ("l", 172, 2, "NC")])
    s.w("LIN", (807, 330), (1040, 330))
    s.t("net", 857, 321, "LIN")
    s.rail("VEH_OUT", 941, 47)
    s.two("D9", 941, 89, label=(977, 86, "start"))
    s.w("VEH_OUT", (941, 47), (941, 59))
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
        s.two(ref, x, 414, label=(977, 411, "start") if ref == "D8" else None,
              title="TVS" if ref == "D8" else None)
        s.gnd(x, 444)
    s.t("note", 843, 538, "D8 is one half of a PESD2CANFD24V.")
    s.t("note", 843, 561, "D8 pin 2 and D9 pin 2 are unused.")
    return s
