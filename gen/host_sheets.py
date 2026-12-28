"""Reset, microSD, isolated USB, source selection and the live logger's transmit interlock."""
from schlib import Sheet, path, text


def host_ground(s, x, y):
    # Distinguish the host return from the vehicle-ground bar symbol.
    s.port("USB_GND", x, y, path(f"M{x} {y}v7m-9 0h18l-9 11Z")
           + text("net", x, y+33, "USB_GND", "middle"))


def startup():
    s = Sheet("startup", 3, "Reset, boot selection and module supplies", 612,
              "Press RESET to pull EN low. Hold BOOT while releasing RESET to select the ROM loader. "
              "The power LED is on sheet 2. The card switch drives D4 on sheet 12.")
    s.ic("U3", 446, 177, 328, 335, [
        ("t", 151, 2, "3V3"), ("l", 94, 3, "EN"), ("l", 264, 27, "IO0"),
        ("b", 146, "1,40,41", "GND + EP"),
        ("r", 154, "24,25", "IO47, 48"), ("r", 181, 15, "IO3"), ("r", 208, 16, "IO46"),
        ("r", 235, 26, "IO45"), ("r", 262, "28,29,30", "IO35–37")], label=(610, 224))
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
        if net == "EN":
            s.w(net, (319, y), (319, y-32))
            s.dot(net, 319, y)
            s.tag(net, 319, y-32)
        else:
            s.t("net", 346, y-10, net)
        s.gnd(x, y+94)
    s.two("C7", 204, 335)
    s.w("EN", (204, 271), (204, 305))
    s.dot("EN", 204, 271)
    s.gnd(204, 365)
    s.t("sub", 53, 62, "Manual reset and boot selection")
    s.t("note", 53, 91, "R2 and C7 delay the rising EN edge.")
    s.t("sub", 841, 97, "Native USB for programming")
    s.t("note", 841, 125, "GPIO43 becomes card detect after boot.")
    s.t("note", 841, 148, "GPIO44 reads vehicle power status.")
    s.t("note", 841, 171, "Keep both UART0 pins as inputs in use.")
    s.rail("V3V3", 1066, 298)
    s.two("R25", 1066, 328, "u")
    s.w("JTAG_SEL", (794, 358), (1066, 358))
    s.t("net", 894, 348, "JTAG_SEL")
    s.t("sub", 881, 413, "Pins left open")
    s.t("note", 881, 442, "IO35–37 are reserved for PSRAM.")
    s.t("note", 881, 465, "IO45 and IO46 use internal straps.")
    s.t("note", 881, 488, "IO47 and IO48 have no pull-ups.")
    s.t("note", 881, 511, "See sheet 5 for chip selects.")
    return s


def usb():
    s = Sheet("usb", 4, "Isolate the full-speed USB-C port", 655,
              "The host powers the cable side of U14. Leave JP5 open for data only. See sheet 10 for bench power. "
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


def controls():
    s = Sheet("controls", 5, "Select CAN controllers and gate transmission", 644,
              "U19 uses Schmitt inputs. A high request pulls its SPI select low. U17 passes a transmit request only "
              "while TX_PERMIT is high. See sheet 11 for the interlock and sheets 6–9 for the individual drivers.")
    s.t("sub", 32, 37, "Active-high requests from the ESP32")
    s.t("note", 32, 60, "R34–R37, R40 and R41 hold the requests low if U3 releases its pins.")
    s.ic("U3", 32, 77, 160, 429, [
        ("r", 58, 12, "IO8"), ("r", 108, 8, "IO15"),
        ("r", 272, 20, "IO12"), ("r", 317, 21, "IO13"),
        ("r", 362, 22, "IO14"), ("r", 407, 38, "IO2")],
        title="ESP32-S3", label=(112, 273))

    s.ic("U19", 798, 56, 246, 148, [
        ("t", 52, 5, "VCC"), ("b", 170, 2, "GND"),
        ("l", 79, 1, "1A"), ("r", 79, 6, "1Y"),
        ("l", 129, 3, "2A"), ("r", 129, 4, "2Y")], label=(948, 79))
    s.rail("V3V3", 850, 36)
    s.gnd(968, 224)
    s.rail("V3V3", 688, 35)
    s.two("C27", 688, 65)
    s.gnd(688, 95)

    s.ic("U17", 798, 275, 246, 274, [
        ("t", 52, 14, "VCC"), ("b", 180, 7, "GND"),
        ("l", 74, 1, "1A"), ("r", 74, 3, "1Y"),
        ("l", 119, 4, "2A"), ("r", 119, 6, "2Y"),
        ("l", 164, 9, "3A"), ("r", 164, 8, "3Y"),
        ("l", 209, 12, "4A"), ("r", 209, 11, "4Y"),
        ("l", 252, "2,5,10,13", "1B, 2B, 3B, 4B")], label=(948, 298))
    s.rail("V3V3", 850, 255)
    s.gnd(978, 569)
    s.rail("V3V3", 1101, 240)
    s.two("C24", 1101, 270)
    s.gnd(1101, 300)
    s.t("sub", 232, 306, "One hardware permission line for all four buses")
    s.tag("TX_PERMIT", 691, 527, "l")
    s.w("TX_PERMIT", (691, 527), (778, 527))

    # A pull-down bank for each function. Cross later request rows only
    # at a bridge and flag every corresponding active output on the right.
    for rows, base, pitch, ground_y in [
            ([("CS1_REQ", "CS1_N", 135, 40), ("CS3_REQ", "CS3_N", 185, 41)], 437, 116, 263),
            ([("REQ1", "TX_EN1", 349, 34), ("REQ2", "TX_EN2", 394, 35),
              ("REQ3", "TX_EN3", 439, 36), ("REQ_LIN", "TX_EN_LIN", 484, 37)], 328, 74, 586)]:
        for i, (net, out, y, res) in enumerate(rows):
            x = base + pitch*i
            s.w(net, (212, y), (778, y))
            s.t("net", 241, y-10, net)
            s.w(net, (x, y), (x, ground_y-60))
            s.dot(net, x, y)
            s.two(f"R{res}", x, ground_y-30)
            s.gnd(x, ground_y)
            for _, _, row, _ in rows[i+1:]:
                s.crossover(x, row)
            s.w(out, (1064, y), (1084, y))
            s.tag(out, 1084, y)
    return s


def watchdog():
    s = Sheet("watchdog", 11, "Monitor vehicle power and time the heartbeat", 652,
              "U16 checks EN and vehicle voltage. U21 checks 3.3 V. Either can clear both timers. "
              "A rising heartbeat arms U18. A falling edge while WD_ARM is high starts TX_PERMIT. "
              "Permission expires when the heartbeat stops.")
    s.t("sub", 34, 35, "Vehicle supply and reset")
    s.ic("U16", 200, 96, 196, 154, [
        ("t", 49, 6, "VDD"), ("b", 98, 2, "GND"),
        ("l", 70, 5, "SENSE"), ("l", 117, 3, "MR_N"),
        ("r", 70, 1, "RESET_N"), ("r", 117, 4, "CT")], label=(331, 116))
    s.rail("V3V3", 249, 76)
    s.gnd(298, 270)
    s.rail("VEH_OUT", 60, 81)
    s.two("R31", 60, 111)
    s.w("VEH_SENSE", (60, 141), (60, 196))
    s.w("VEH_SENSE", (60, 166), (180, 166))
    s.t("net", 80, 157, "VEH_SENSE")
    s.dot("VEH_SENSE", 60, 166)
    s.two("R32", 60, 226)
    s.gnd(60, 256)
    s.tag("EN", 160, 213, "l")
    s.w("EN", (160, 213), (180, 213))
    s.rail("V3V3", 158, 69)
    s.two("C23", 158, 99, label=(173, 69, "start"))
    s.gnd(158, 129)
    s.rail("V3V3", 458, 70)
    s.two("R33", 458, 100, "u")
    s.w("VEH_OK", (458, 130), (458, 166))
    s.dot("VEH_OK", 458, 166)
    s.w("VEH_OK", (416, 166), (492, 166))
    s.tag("VEH_OK", 492, 166)
    s.t("note", 434, 218, "CT stays open.")
    s.ic("U21", 338, 311, 145, 78, [
        ("t", 34, 3, "VDD"), ("l", 55, 1, "GND"),
        ("r", 55, 2, "RESET_N")], label=(431, 328))
    s.rail("V3V3", 372, 291)
    s.gnd(318, 366)
    s.w("VEH_OK", (503, 366), (514, 366))
    s.tag("VEH_OK", 514, 366)
    s.rail("V3V3", 244, 313)
    s.two("C31", 244, 343)
    s.gnd(244, 373)

    s.ic("U3", 40, 355, 170, 161, [
        ("r", 69, 36, "IO44"), ("r", 122, 5, "IO5")], title="ESP32-S3")
    s.w("VEH_MON", (230, 424), (342, 424))
    s.t("net", 245, 415, "VEH_MON")
    s.two("R43", 372, 424, "l", label=(380, 448, "middle"))
    s.w("VEH_OK", (402, 424), (433, 424))
    s.tag("VEH_OK", 433, 424)
    s.w("TX_HEART", (230, 477), (411, 477))
    s.tag("TX_HEART", 411, 477)
    s.w("TX_HEART", (295, 477), (295, 494))
    s.dot("TX_HEART", 295, 477)
    s.two("R38", 295, 524)
    s.gnd(295, 554)
    s.t("sub", 40, 580, "Sense before D12")
    s.t("note", 40, 605, "Keep GPIO44 as an input. Allow for the supervisor release delay.")
    s.t("note", 40, 627, "Toggle GPIO5 only under live control. Bench-check the timeout.")

    s.t("sub", 635, 35, "Two retriggerable timers")
    s.ic("U18", 744, 171, 257, 342, [
        ("t", 41, 16, "VCC"), ("b", 41, 8, "GND"),
        ("t", 102, 14, "1C"), ("t", 196, 15, "1RC"),
        ("l", 90, 1, "1A"), ("l", 130, 2, "1B"), ("l", 170, 3, "1RD"),
        ("r", 90, 13, "1Q"), ("r", 130, 4, "1QN"),
        ("l", 214, 9, "2A"), ("l", 254, 10, "2B"), ("l", 294, 11, "2RD"),
        ("r", 214, 5, "2Q"), ("r", 254, 12, "2QN"),
        ("b", 102, 6, "2C"), ("b", 196, 7, "2RC")], label=(876, 209))
    s.rail("V3V3", 785, 151)
    s.gnd(785, 533)
    s.rail("V3V3", 659, 91)
    s.two("C25", 659, 121)
    s.gnd(659, 151)
    s.w("GND", (724, 261), (696, 261))
    s.gnd(696, 261)
    for y, net in [(301, "TX_HEART"), (341, "VEH_OK"), (385, "TX_HEART"),
                   (425, "WD_ARM"), (465, "VEH_OK")]:
        s.tag(net, 685, y, "l")
        s.w(net, (685, y), (724, y))
    for y, net in [(261, "WD_ARM"), (385, "TX_PERMIT")]:
        s.w(net, (1021, y), (1062, y))
        s.tag(net, 1062, y)
    for i, y, end, cap, res in [(1, 99, 151, "C26", "R39"), (2, 593, 533, "C28", "R42")]:
        s.two(cap, 893, y, "l")
        s.w("GND", (846, end), (846, y))
        s.w("GND", (822, y), (863, y))
        s.dot("GND", 846, y)
        s.gnd(822, y)
        s.w(f"WD_RC{i}", (923, y), (974, y))
        s.w(f"WD_RC{i}", (940, end), (940, y))
        s.dot(f"WD_RC{i}", 940, y)
        s.two(res, 1004, y, "l")
        s.w("V3V3", (1034, y), (1080, y), (1080, y-27))
        s.rail("V3V3", 1080, y-27)
    return s


def usb_power():
    s = Sheet("usbpower", 10, "Select isolated bench power", 520,
              "Leave JP5 open for normal vehicle use. Change the shunt only with power disconnected. "
              "Close it for a high-current 5 V bench supply. The converter cannot read a port’s available current.")
    s.t("sub", 48, 45, "Host · USB cable side")
    s.t("sub", 868, 45, "Logger · protected rail")
    s.rail("USB_VBUS", 65, 115)
    s.w("USB_VBUS", (65, 115), (65, 150), (108, 150))
    s.two("JP5", 138, 150, "h", title="open")
    s.w("USB_FEED", (168, 150), (310, 150))
    s.t("rail", 208, 137, "USB_FEED")
    s.two("C21", 230, 200, "u")
    s.w("USB_FEED", (230, 150), (230, 170))
    s.dot("USB_FEED", 230, 150)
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
    s.t("sub", 48, 415, "Separate grounds and two supply paths")
    s.t("note", 48, 442, "U15 isolates the grounds. D11 blocks current from TP2 into U15.")
    s.t("note", 48, 465, "D12 on sheet 1 opposes reverse current from TP2 toward J1.")
    s.t("sub", 660, 415, "3 W converter limit")
    s.t("note", 660, 442, "R27 and R28 preload U15. Budget for radio startup.")
    s.t("note", 660, 465, "USB alone cannot enable transmission or supply LIN bias.")
    return s


def storage():
    s = Sheet("storage", 12, "microSD storage and card detection", 625,
              "Use one-bit SDMMC. D4 reports card switch closure. "
              "GPIO43 is ROM TXD0 during boot. Configure it as an input before reading the switch. "
              "Key-off can interrupt a write.")
    s.ic("U3", 42, 138, 154, 240, [
        ("r", 68, 18, "IO10"), ("r", 114, 19, "IO11"),
        ("r", 160, 17, "IO9"), ("r", 206, 37, "IO43")], title="ESP32-S3")
    s.ic("J7", 1006, 166, 155, 369, [
        ("t", 79, 4, "VDD"), ("l", 40, 5, "CLK"), ("l", 86, 3, "CMD"),
        ("l", 132, 7, "DAT0"), ("l", 178, 9, "CD"), ("l", 231, 8, "DAT1"),
        ("l", 277, 1, "DAT2"), ("l", 323, 2, "DAT3"),
        ("b", 41, "6,SH", "GND"), ("b", 114, 10, "COMMON")], label=(1110, 228))
    s.gnd(1047, 555)
    s.gnd(1120, 555)
    s.two("R24", 348, 206, "h")
    s.w("SD_CLK_SRC", (216, 206), (318, 206))
    s.t("net", 230, 196, "SD_CLK_SRC")
    s.w("SD_CLK", (378, 206), (986, 206))
    s.t("net", 891, 196, "SD_CLK →")
    s.rail("V3V3", 612, 47)
    s.w("V3V3", (397, 64), (1085, 64), (1085, 146))
    s.w("V3V3", (612, 47), (612, 64))
    s.dot("V3V3", 612, 64)
    for ref, x in [("C8", 947), ("C9", 1023)]:
        s.two(ref, x, 105)
        s.w("V3V3", (x, 64), (x, 75))
        s.dot("V3V3", x, 64)
        s.gnd(x, 135)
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
            if name == "DETECT":
                s.w("SD_CD_CPU", (216, y), (318, y))
                s.t("net", 230, y-10, "SD_CD_CPU")
                s.two("R44", 348, y, "l", label=(348, y+25, "middle"))
                s.w(net, (378, y), (986, y))
            else:
                s.w(net, (216, y), (986, y))
            s.w(net, (x, 151), (x, y))
            s.dot(net, x, y)
        else:
            s.w(net, (x, 151), (x, y), (986, y))
        s.t("net", 891, y-10, net)
    s.dot("V3V3", 872, 64)
    s.w("V3V3", (872, 64), (872, 68))
    s.two("R4", 872, 98)
    s.w("LED_ACT", (872, 128), (872, 134))
    s.two("D4", 872, 164, "u", label=(900, 161, "start"))
    s.w("SD_DETECT", (872, 194), (872, 344))
    for y in (206, 252, 298):
        s.crossover(872, y)
    s.dot("SD_DETECT", 872, 344)
    s.t("sub", 55, 445, "Clock and card detect")
    s.t("note", 55, 473, "R24 damps the clock at its source.")
    s.t("note", 55, 498, "R16 pulls CD high with no card inserted.")
    s.t("note", 55, 523, "R44 limits ROM TX current when CD closes.")
    s.t("note", 55, 548, "R11, R12 and R15 bias the unused data pins.")
    return s
