"""Hand-positioned boot, USB and one-bit SDMMC circuits, with the corresponding U3 pins."""
from schlib import Sheet


def startup():
    s = Sheet("startup", 3, "Reset, boot selection and log indicator", 612,
              "Press RESET to pull EN low. Hold BOOT while releasing RESET to select the ROM loader. "
              "GPIO5 sinks current through D4 when the firmware asserts ACT_N. The power LED is on sheet 2.")
    s.ic("U3", 446, 177, 328, 335, [
        ("t", 151, 2, "3V3"), ("l", 94, 3, "EN"), ("l", 264, 27, "IO0"),
        ("b", 146, "1,40,41", "GND + EP"), ("r", 94, 5, "IO5"),
        ("r", 154, 11, "IO18"), ("r", 181, 15, "IO3"), ("r", 208, 16, "IO46"),
        ("r", 235, 26, "IO45"), ("r", 262, "28,29,30", "IO35–37"),
        ("r", 289, "36,37", "RXD0 / TXD0")], label=(610, 224))
    s.t("note", 481, 331, "16 MB flash")
    s.t("note", 481, 356, "8 MB PSRAM")
    s.t("note", 481, 381, "External antenna")
    s.gnd(592, 532)
    s.rail("V3V3", 597, 51)
    s.w("V3V3", (597, 51), (597, 157))
    s.w("V3V3", (390, 75), (597, 75))
    s.dot("V3V3", 597, 75)
    for ref, x in [("C5", 390), ("C6", 490)]:
        s.two(ref, x, 116)
        s.w("V3V3", (x, 75), (x, 86))
        s.gnd(x, 146)
    s.dot("V3V3", 490, 75)
    for n, (net, x, y) in enumerate([("EN", 106, 271), ("BOOT_N", 275, 441)]):
        s.rail("V3V3", x, y-103)
        s.two(f"R{2+n}", x, y-73, "u")
        s.two(f"SW{n+1}", x, y+64)
        s.w(net, (x, y-43), (x, y+34))
        s.w(net, (x, y), (426, y))
        s.dot(net, x, y)
        s.t("net", 346, y-10, net)
        s.gnd(x, y+94)
    s.two("C7", 204, 335)
    s.w("EN", (204, 271), (204, 305))
    s.dot("EN", 204, 271)
    s.gnd(204, 365)
    s.t("sub", 53, 62, "Manual reset and boot selection")
    s.t("note", 53, 91, "R2 and C7 delay the rising EN edge.")
    s.rail("V3V3", 971, 62)
    s.two("R4", 971, 113)
    s.two("D4", 971, 203, "u", label=(1004, 200, "start"))
    s.w("V3V3", (971, 62), (971, 83))
    s.w("LED_ACT", (971, 143), (971, 173))
    s.w("ACT_N", (971, 233), (971, 271), (794, 271))
    s.t("net", 862, 261, "ACT_N")
    s.t("sub", 881, 356, "Pins left open")
    s.t("note", 881, 388, "IO35–37 are reserved for PSRAM.")
    s.t("note", 881, 411, "The UART0 pads are unused.")
    s.t("note", 881, 434, "Other GPIOs appear with their")
    s.t("note", 881, 457, "individual bus circuits.")
    return s


def usb():
    s = Sheet("usb", 4, "Connect USB data and sense VBUS", 592,
              "Power the logger at J1. J6 supplies the VBUS sense divider and the reference for U4. "
              "R5 and R6 identify a USB device in either plug orientation. GPIO19 carries D− and GPIO20 carries D+.")
    s.ic("J6", 42, 49, 152, 465, [
        ("r", 65, "A4,A9,B4,B9", "VBUS"),
        ("r", 225, "A6,B6", "D+"), ("r", 305, "A7,B7", "D−"),
        ("r", 367, "A5", "CC1"), ("r", 430, "B5", "CC2"),
        ("r", 133, "A8,B8", "SBU"), ("b", 53, "A1,A12,B1,B12,SH", "GND")])
    s.gnd(95, 534)
    s.ic("U4", 490, 150, 176, 90, [
        ("t", 88, 5, "VBUS"), ("r", 45, 2, "GND"),
        ("b", 36, "3,4", "IO2, IO3"), ("b", 140, "1,6", "IO1, IO4")], label=(560, 190))
    s.w("GND", (686, 195), (704, 195))
    s.gnd(704, 195)
    s.ic("U3", 1008, 49, 144, 355, [
        ("l", 65, 4, "IO4"), ("l", 225, 14, "IO20"), ("l", 305, 13, "IO19")],
        title="ESP32-S3")
    s.w("USB_VBUS", (214, 114), (688, 114))
    s.w("USB_VBUS", (578, 114), (578, 130))
    s.dot("USB_VBUS", 578, 114)
    s.t("rail", 373, 104, "USB_VBUS")
    s.two("R7", 718, 114, "h")
    s.two("R8", 850, 175)
    s.w("VBUS_MON", (748, 114), (988, 114))
    s.w("VBUS_MON", (850, 114), (850, 145))
    s.dot("VBUS_MON", 850, 114)
    s.gnd(850, 205)
    s.t("net", 881, 104, "VBUS_MON")
    for i, name in enumerate(["DP", "DM"]):
        y = 274+i*80
        s.w(name+"_PORT", (214, y), (780, y))
        x = 526+i*104
        s.w(name+"_PORT", (x, 260), (x, y))
        s.dot(name+"_PORT", x, y)
        s.t("net", 335, y-10, name+"_PORT")
        s.two(f"R{9+i}", 810, y, "h")
        s.w("USB_"+name, (840, y), (988, y))
        s.t("net", 890, y-10, "USB_"+name)
    s.crossover(630, 274)
    for i, x in enumerate([407, 288]):
        y = 416+i*63
        s.w(f"CC{i+1}", (214, y), (x, y), (x, 491))
        s.two(f"R{5+i}", x, 521)
        s.gnd(x, 551)
    s.t("sub", 690, 484, "Native USB 2.0")
    s.t("note", 690, 512, "Each data line uses two channels of U4 and has 33 Ω in series.")
    s.t("note", 690, 536, "USB_VBUS does not supply the 5 V or 3.3 V rail.")
    return s


def storage():
    s = Sheet("storage", 5, "Write captures to microSD", 625,
              "The card runs in one-bit SDMMC mode. Only DAT0 carries payload data. R11, R12 and R15 hold the unused "
              "data lines high. Closing the card switch connects CD to COMMON and pulls GPIO8 low.")
    s.ic("U3", 42, 138, 154, 240, [
        ("r", 68, 19, "IO11"), ("r", 114, 18, "IO10"),
        ("r", 160, 17, "IO9"), ("r", 206, 12, "IO8")], title="ESP32-S3")
    s.ic("J7", 1006, 138, 155, 397, [
        ("t", 79, 4, "VDD"), ("l", 68, 5, "CLK"), ("l", 114, 3, "CMD"),
        ("l", 160, 7, "DAT0"), ("l", 206, 9, "CD"), ("l", 259, 8, "DAT1"),
        ("l", 305, 1, "DAT2"), ("l", 351, 2, "DAT3"),
        ("b", 41, "6,SH", "GND"), ("b", 114, 10, "COMMON")], label=(1110, 228))
    s.gnd(1047, 555)
    s.gnd(1120, 555)
    s.two("R24", 348, 206, "h")
    s.w("SD_CLK_SRC", (216, 206), (318, 206))
    s.t("net", 230, 196, "SD_CLK_SRC")
    s.w("SD_CLK", (378, 206), (986, 206))
    s.t("net", 869, 196, "SD_CLK →")
    s.rail("V3V3", 612, 47)
    s.w("V3V3", (397, 64), (1085, 64), (1085, 118))
    s.w("V3V3", (612, 47), (612, 64))
    s.dot("V3V3", 612, 64)
    for ref, x in [("C8", 900), ("C9", 991)]:
        s.two(ref, x, 115)
        s.w("V3V3", (x, 64), (x, 85))
        s.dot("V3V3", x, 64)
        s.gnd(x, 145)
    for i, (res, name, y) in enumerate([(13, "CMD", 252), (14, "D0", 298), (16, "DETECT", 344),
                                       (15, "D1", 397), (11, "D2", 443), (12, "D3", 489)]):
        x = 397+82*i
        s.two(f"R{res}", x, 121, "u")
        s.w("V3V3", (x, 64), (x, 91))
        if i:
            s.dot("V3V3", x, 64)
        net = "SD_"+name
        for row in (206, 252, 298, 344, 397, 443):
            if row < y:
                s.crossover(x, row)
        if i < 3:
            s.w(net, (216, y), (986, y))
            s.w(net, (x, 151), (x, y))
            s.dot(net, x, y)
        else:
            s.w(net, (x, 151), (x, y), (986, y))
        s.t("net", 869, y-10, net)
    s.t("sub", 80, 469, "Clock and card detect")
    s.t("note", 80, 497, "R24 sits at the clock source to damp fast edges.")
    s.t("note", 80, 522, "R16 pulls the detect input high with no card inserted.")
    s.t("note", 80, 547, "The socket shield and switch common share ground.")
    return s
