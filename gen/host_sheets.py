"""Hand-positioned boot, USB, USB supply and one-bit SDMMC circuits, with the corresponding U3 pins."""
from schlib import Sheet, path, text


def host_ground(s, x, y):
    # Distinguish the host return from the vehicle-ground bar symbol.
    s.port("USB_GND", x, y, path(f"M{x} {y}v7m-9 0h18l-9 11Z")
           + text("net", x, y+33, "USB_GND", "middle"))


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
    s.t("note", 481, 381, "ESP32-S3")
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
    s.rail("V3V3", 1066, 298)
    s.two("R25", 1066, 328, "u")
    s.w("JTAG_SEL", (794, 358), (1066, 358))
    s.t("net", 894, 348, "JTAG_SEL")
    s.t("sub", 881, 413, "Pins left open")
    s.t("note", 881, 442, "IO35–37 are reserved for PSRAM.")
    s.t("note", 881, 465, "The UART0 pads are unused.")
    s.t("note", 881, 488, "Other GPIOs appear with their")
    s.t("note", 881, 511, "individual bus circuits.")
    return s


def usb():
    s = Sheet("usb", 4, "Isolate the full-speed USB-C port", 655,
              "The host powers the cable side of U14. Sheet 10 shows how VBUS can also run the logger. "
              "PIN stays high on reset. Replug J6 after reset or entering download mode if the host misses the device.")

    s.t("sub", 29, 32, "Host · USB cable side")
    s.t("sub", 802, 32, "Logger · 3.3 V side")
    s.ic("J6", 29, 57, 148, 530, [
        ("r", 63, "A4,A9,B4,B9", "VBUS"), ("r", 149, "A8,B8", "SBU"),
        ("r", 316, "A6,B6", "D+"), ("r", 392, "A7,B7", "D−"),
        ("r", 440, "A5", "CC1"), ("r", 489, "B5", "CC2"),
        ("b", 50, "A1,A12,B1,B12,SH", "GND + SH")])
    host_ground(s, 79, 607)
    s.ic("U4", 251, 172, 165, 103, [
        ("t", 79, 5, "VBUS"), ("r", 53, 2, "GND"),
        ("b", 34, "1,6", "IO1, IO4"), ("b", 125, "3,4", "IO2, IO3")],
        label=(303, 213))
    s.w("USB_GND", (436, 225), (445, 225))
    host_ground(s, 445, 225)
    s.ic("U14", 601, 150, 224, 356, [
        ("t", 41, 1, "VBUS1"), ("l", 80, 3, "VDD1"),
        ("l", 108, 4, "PDEN"), ("l", 136, 5, "SPU"),
        ("l", 223, 7, "UD+"), ("l", 299, 6, "UD−"), ("b", 53, "2,8", "GND1"),
        ("t", 163, "14,16", "VDD2 + VBUS2"), ("r", 80, 13, "SPD"),
        ("r", 136, 12, "PIN"), ("r", 223, 10, "DD+"), ("r", 299, 11, "DD−"),
        ("b", 171, "9,15", "GND2")], label=(713, 193))
    s.items.append('<path class="s" stroke-dasharray="5 5" d="M713 231V490"/>')
    host_ground(s, 654, 526)
    s.gnd(772, 526)
    s.ic("U3", 1054, 260, 120, 222,
         [("l", 113, 14, "IO20"), ("l", 189, 13, "IO19")], title="ESP32-S3")

    # No power symbol or return crosses the isolation barrier.
    s.w("USB_VBUS", (197, 120), (642, 120), (642, 130))
    s.rail("USB_VBUS", 420, 120)
    s.dot("USB_VBUS", 420, 120)
    s.w("USB_VBUS", (330, 120), (330, 152))
    s.dot("USB_VBUS", 330, 120)
    s.two("C16", 498, 150)
    s.dot("USB_VBUS", 498, 120)
    host_ground(s, 498, 180)
    s.two("C17", 498, 260)
    s.w("USB_3V3", (498, 230), (581, 230))
    s.w("USB_3V3", (570, 230), (570, 286), (581, 286))
    s.w("USB_3V3", (570, 258), (581, 258))
    for y in (230, 258):
        s.dot("USB_3V3", 570, y)
    host_ground(s, 498, 290)

    s.rail("V3V3", 1060, 87)
    s.w("V3V3", (1060, 87), (1060, 120), (764, 120), (764, 130))
    s.w("V3V3", (877, 120), (877, 230), (845, 230))
    s.dot("V3V3", 877, 120)
    for ref, x in (("C18", 953), ("C19", 1060)):
        s.two(ref, x, 161)
        s.w("V3V3", (x, 120), (x, 131))
        s.dot("V3V3", x, 120)
        s.gnd(x, 191)
    s.w("V3V3", (845, 286), (877, 286), (877, 230))
    s.dot("V3V3", 877, 230)

    for i, suffix in enumerate(("P", "M")):
        y = 373+76*i
        port, bus = "D"+suffix+"_PORT", "USB_D"+suffix
        s.w(port, (197, y), (468, y))
        x = 285+91*i
        s.w(port, (x, 295), (x, y))
        s.dot(port, x, y)
        s.t("net", 220, y-10, port)
        s.two(f"R{7+i}", 498, y, "l")
        s.w("UD_"+suffix, (528, y), (581, y))
        s.w("DD_"+suffix, (845, y), (883, y))
        s.two(f"R{9+i}", 913, y, "h")
        s.w(bus, (943, y), (1034, y))
        s.t("net", 956, y-10, bus)
    s.crossover(376, 373)
    for i, x in enumerate([399, 283]):
        net, y = f"CC{i+1}", 497+49*i
        s.w(net, (197, y), (x, y), (x, 551))
        s.two(f"R{5+i}", x, 581)
        host_ground(s, x, 611)
    s.t("sub", 598, 593, "Two separate returns")
    s.t("note", 598, 618, "The shield, CC resistors and U4 return to USB_GND.")
    s.t("note", 598, 640, "SPU and SPD select 12 Mbit/s. PIN enables the host-side pull-up.")
    return s


def storage():
    s = Sheet("storage", 5, "Write captures to microSD", 625,
              "The card runs in one-bit SDMMC mode. Only DAT0 carries payload data. R11, R12 and R15 hold the unused "
              "data lines high. Closing the card switch connects CD to COMMON and pulls GPIO8 low.")
    s.ic("U3", 42, 138, 154, 240, [
        ("r", 68, 18, "IO10"), ("r", 114, 19, "IO11"),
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


def usb_power():
    s = Sheet("usbpower", 10, "Power the logger from USB", 520,
              "Q5 ramps the USB supply into U15, an isolated 5 V to 9 V converter. D11 joins its output to the protected rail "
              "at TP2. When J1 is live its rail sits above U15's output, so D11 turns off and the vehicle carries the load.")
    s.t("sub", 48, 45, "Host · USB cable side")
    s.t("sub", 868, 45, "Logger · protected rail")
    s.rail("USB_VBUS", 90, 115)
    s.w("USB_VBUS", (90, 115), (90, 150), (310, 150))
    s.two("C21", 230, 200, "u")
    s.w("USB_VBUS", (230, 150), (230, 170))
    s.dot("USB_VBUS", 230, 150)
    s.ic("Q5", 330, 110, 130, 80, [("l", 40, 2, "S"), ("r", 40, 3, "D"), ("b", 65, 1, "G")])
    s.w("USB_GATE", (395, 210), (395, 270))
    s.w("USB_GATE", (230, 230), (230, 255), (395, 255))
    s.dot("USB_GATE", 395, 255)
    s.t("net", 270, 246, "USB_GATE")
    s.two("R26", 395, 300, "u")
    host_ground(s, 395, 330)
    s.w("USB_SW", (480, 150), (620, 150))
    s.t("rail", 550, 137, "USB_SW", "middle")
    s.two("C20", 515, 200)
    s.w("USB_SW", (515, 150), (515, 170))
    s.dot("USB_SW", 515, 150)
    host_ground(s, 515, 230)
    s.ic("U15", 640, 80, 180, 200, [
        ("l", 70, 1, "VIN"), ("l", 150, 2, "GND"), ("r", 70, 6, "+VO"), ("r", 150, 4, "0V")])
    s.items.append('<path class="s" stroke-dasharray="5 5" d="M730 130V270"/>')
    s.w("USB_GND", (620, 230), (595, 230))
    host_ground(s, 595, 230)
    s.gnd(840, 230)
    s.w("VUSB_ISO", (840, 150), (1050, 150))
    s.t("rail", 940, 137, "VUSB_ISO", "middle")
    for ref, x in (("C22", 895), ("R27", 965), ("R28", 1030)):
        s.two(ref, x, 200)
        s.w("VUSB_ISO", (x, 150), (x, 170))
        s.dot("VUSB_ISO", x, 150)
        s.gnd(x, 230)
    s.two("D11", 1080, 150, "l")
    s.w("VIN_PROTECTED", (1110, 150), (1135, 150), (1135, 95))
    s.rail("VIN_PROTECTED", 1135, 95)
    s.t("sub", 48, 415, "Nothing flows back to the host")
    s.t("note", 48, 442, "Power crosses U15's transformer one way. The grounds stay separate.")
    s.t("note", 48, 465, "D11 blocks the vehicle rail. U13 on sheet 1 keeps USB power off J1.")
    s.t("sub", 660, 415, "3 W limit")
    s.t("note", 660, 442, "Logging draws about 0.4 A. Hold back Wi-Fi and card bursts.")
    s.t("note", 660, 465, "R27 and R28 give U15 its minimum load.")
    return s
