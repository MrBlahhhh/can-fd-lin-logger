"""Rev I fixed full-speed peripheral. The USB connector and shield float with the host.

ADuM3160 Rev D pp. 9, 11–12. VBUS1 uses the internal regulator, VBUS2
and VDD2 use the logger's 3V3 directly. PIN is strapped to VDD2. Hardware reset
does not drop the host pull-up. Replug USB for fresh enumeration.
The copper gap provides functional separation only, not safety insulation.

Closing JP5 allows isolated USB bench power. Q5 ramps VBUS into U15, an isolated 9 V converter,
and D11 feeds that into VIN_PROTECTED. The transformer in U15 leaves no return
path to VBUS, D11 stops the vehicle rail reaching U15, and D12 separates VEH_OUT.
"""
JX = 71.5
HOST_GND = "USB_GND"
HOST_VBUS = "USB_VBUS"
HOST_VDD = "USB_3V3"
# Host copper on both inner planes. The tail holds Q5, the right arm U15 pins 1 and 2.
ISLAND = [(56, 1), (85, 1), (85, 7.7), (79.2, 7.7), (79.2, 19.9), (77.4, 19.9), (77.4, 22.9), (71, 22.9),
          (71, 12), (56, 12)]


def add(part, cap, res):
    v, g = "V3V3", "GND"
    cap(5, v, g, 63.915, 14.2)
    cap(6, v, g, 67.7, 14.55, 0, "22uF", "Capacitor_SMD:C_1206_3216Metric")
    res(2, "10k", "EN", v, 72.5, 24.93)
    cap(7, "EN", g, 69, 24.93, 180, "1uF")
    res(3, "10k", "BOOT_N", v, 46.6, 37.75, 90)
    for i, (net, tag) in enumerate((("EN", "RESET"), ("BOOT_N", "BOOT"))):
        part(f"SW{i+1}", tag, "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
             [net, g], 87.3, 12.6+9.0*i, 90, "A B", "TS-1187A-B-A-B")
    res(4, "2.2k", v, "LED_ACT", 19.9, 5.8)
    part("D4", "CARD", "LED_SMD:LED_0805_2012Metric", ["SD_DETECT", "LED_ACT"],
         22.5, 2.6, 180, "K A", "KT-0805G")

    usb = {a: HOST_VBUS for a in ("A4", "A9", "B4", "B9")}
    usb.update({a: HOST_GND for a in ("A1", "A12", "B1", "B12", "SH")})
    usb.update(A5="CC1", B5="CC2", A6="DP_PORT", B6="DP_PORT",
               A7="DM_PORT", B7="DM_PORT", A8="", B8="")
    part("J6", "USB-C DATA", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
         usb, JX, 3.3, 180, names={a: n or "SBU" for a, n in usb.items()},
         mpn="TYPE-C-31-M-12")
    res(5, "5.1k", "CC1", HOST_GND, 74.75, 9.65)
    res(6, "5.1k", "CC2", HOST_GND, 74.75, 11.35)
    part("U4", "SRV05-4", "Package_TO_SOT_SMD:SOT-23-6",
         ["DP_PORT", HOST_GND, "DM_PORT", "DM_PORT", HOST_VBUS, "DP_PORT"],
         68.15, 10.55, 0, "IO1 GND IO2 IO3 VCC IO4")
    part("U14", "ADuM3160BRWZ-RL", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
         [HOST_VBUS, HOST_GND, HOST_VDD, HOST_VDD, HOST_VDD, "UD_M", "UD_P",
          HOST_GND, g, "DD_P", "DD_M", v, v, v, g, v], 55, 6.3, 180,
         "VBUS1 GND1 VDD1 PDEN SPU UD- UD+ GND1 GND2 DD+ DD- PIN SPD VDD2 GND2 VBUS2")
    res(7, "24", "UD_P", "DP_PORT", 62.75, 2.9)
    res(8, "24", "UD_M", "DM_PORT", 62.75, 4.6)
    res(9, "24", "DD_P", "USB_DP", 47.25, 2.9, 180)
    res(10, "24", "DD_M", "USB_DM", 47.25, 4.6, 180)
    cap(16, HOST_VBUS, HOST_GND, 62.75, 10.8, value="1uF")
    cap(17, HOST_VDD, HOST_GND, 62.75, 8.15, value="1uF")
    cap(18, v, g, 47.25, 8.15, 180, value="1uF")
    cap(19, v, g, 47.25, 10.8, 180, value="1uF")

    # USB supply. U15 must not be hot plugged, so R26 and C21 turn Q5 on over
    # several ms. Its body diode only points from C20 back to VBUS.
    part("JP5", "USB BENCH", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
         [HOST_VBUS, "USB_FEED"], 72.45,21.68,90,"VBUS FEED","2.54mm 1x02 header (ship open)")
    part("Q5", "AO3401A", "Package_TO_SOT_SMD:SOT-23", ["USB_GATE", "USB_FEED", "USB_SW"],
         72.9, 14.9, 90, "G S D", "AO3401A")
    cap(21, "USB_GATE", "USB_FEED", 72.9, 17.9, value="1uF")
    res(26, "10k", HOST_GND, "USB_GATE", 75.9, 18.0, -90)
    cap(20, "USB_SW", HOST_GND, 75.9, 14.5, -90, "10uF", "Capacitor_SMD:C_0805_2012Metric")
    part("U15", "B0509S-3WR2", "Converter_DCDC:Converter_DCDC_muRata_CRE1xxxxxxSC_THT",
         {"1": "USB_SW", "2": HOST_GND, "4": g, "6": "VUSB_ISO"}, 83.3, 3.0, -90,
         {"1": "VIN", "2": "GND", "4": "0V", "6": "+VO"})
    cap(22, "VUSB_ISO", g, 82.35, 22.0, 180, "10uF", "Capacitor_SMD:C_0805_2012Metric")
    # U15 is unregulated and wants 5 to 10% of its 3 W rating as a minimum load.
    for i, y in ((27, 24.15), (28, 26.45)):
        part(f"R{i}", "1k", "Resistor_SMD:R_1206_3216Metric", ["VUSB_ISO", g],
             81.8, y, 180, mpn="1k 1% 1206")
    part("D11", "B5819W", "Diode_SMD:D_SOD-123", ["VIN_PROTECTED", "VUSB_ISO"],
         81.7, 28.75, 0, "K A", "B5819W SL")


def plane_outline(w, h, inset=1):
    """Cut the USB island out of *every* vehicle-side plane."""
    return [(inset, inset), (55, inset), (55, 13), (70, 13), (70, 23.9), (78.4, 23.9), (78.4, 20.9), (80.2, 20.9),
            (80.2, 8.7), (86, 8.7), (86, inset),
            (w-inset, inset), (w-inset, h-inset), (inset, h-inset)]


def lock(board):
    import pcbnew as k
    b, nets, mm, p = (board[key] for key in ("B", "NETS", "MM", "P"))
    join, escape, track, text = (board[key] for key in ("join", "escape", "track", "text"))
    for layer, net in ((k.In1_Cu, HOST_GND), (k.In2_Cu, HOST_VBUS)):
        zone = k.ZONE(b)
        zone.SetLayer(layer)
        zone.SetNet(nets[net])
        zone.SetZoneName(net+" isolated island")
        zone.SetLocalClearance(mm(.25))
        zone.SetPadConnection(k.ZONE_CONNECTION_FULL)
        poly = zone.Outline()
        poly.NewOutline()
        for x, y in ISLAND:
            poly.Append(mm(x), mm(y))
        b.Add(zone)
    text("RESET", 87.3, 17.1, .8)
    text("BOOT", 87.3, 26.3, .8)
    text("CARD", 22.05, 4.6, .85)
    text("USB", 63.3, 1.1, .8)

    join("R23", 1, "U3", 7, width=.22)
    join("U3", 2, "C5", 1, width=.60)
    for x, y in ((62.0, 14.2), (63.9, 15.25)):
        escape("C5", 1, x, y)
        next(t for t in b.GetTracks() if not isinstance(t, k.PCB_VIA)
             and t.GetEnd() == p(x, y)).SetWidth(mm(.50))

    escape("C6", 2, 69.175, 16.15)

    # Fixed data pairs, with series resistors next to the isolator.
    for pin, resistor, y in ((7, 7, 2.9), (6, 8, 4.6), (10, 9, 2.9), (11, 10, 4.6)):
        join("U14", pin, f"R{resistor}", 1, [(61.25 if pin < 9 else 48.75, y)])
    join("R9", 2, "U3", 14, [(45.6, 2.9), (44.35, 4.15), (44.35, 10.85),
                              (47.9, 14.4)])
    join("R10", 2, "U3", 13, [(45.45, 4.6), (45.0, 5.05), (45.0, 10.55),
                               (49.17, 14.72), (49.951, 14.72), (50.221, 14.99),
                               (50.221, 15.3), (49.951, 15.57), (49.44, 15.57), (49.17, 15.84)])
    join("R7", 2, "U4", 1, [(64.65, 2.9), (65.2, 3.45),
                            (65.2, 3.95), (65.365, 4.115), (66.075, 4.115), (66.24, 4.28),
                            (66.24, 4.88), (66.075, 5.045), (65.365, 5.045), (65.2, 5.21),
                            (65.2, 6.25), (65.365, 6.415), (66.075, 6.415), (66.24, 6.58),
                            (66.24, 7.18), (66.075, 7.345), (65.365, 7.345), (65.2, 7.51),
                            (65.2, 8.6), (66.2, 9.6)])
    join("R8", 2, "U4", 3, [(64.25, 4.6), (64.75, 5.1), (64.75, 10.4), (65.85, 11.5)])
    join("U4", 1, "U4", 6)
    join("U4", 3, "U4", 4)
    join("J6", "A7", "J6", "B7", [(71.25, 6.15), (72.25, 6.15)])
    points = [(71.75, 7.345), (71.75, 9.852), (71.15, 9.852), (71.15, 8.94), (70.75, 8.54)]
    for a, c in zip(points, points[1:]):
        track("DP_PORT", p(*a), p(*c), .2, k.F_Cu, True)
    join("J6", "B6", "U4", 6, [(70.75, 8.54), (69.69, 9.6)])
    join("J6", "B7", "U4", 4, [(72.25, 10.13), (70.88, 11.5)])
    join("J6", "A5", "R5", 1, [(72.75, 8.475)])
    escape("J6", "B5", 69.75, 5.6)
    escape("R6", 1, 72.85, 11.35)
    track("CC2", p(69.75, 5.6), p(72.85, 8.7), .2, k.B_Cu, True)
    track("CC2", p(72.85, 8.7), p(72.85, 11.35), .2, k.B_Cu, True)
    join("R5", 2, "R6", 2)
    escape("R5", 2, 76.6, 9.65)
    for ground, x in (("A1", 74.75), ("A12", 68.25)):
        escape("J6", ground, x, 8.72)
    escape("J6", "A4", 73.95, 8.65)
    escape("J6", "A9", 69.05, 8.67)
    escape("U4", 2, 66.0, 10.55)
    escape("U4", 5, 68.15, 10.55)
    escape("U14", 8, 57.9, 1.855)
    escape("U14", 2, 57.9, 9.475)
    escape("U14", 1, 57.9, 10.745)
    join("U14", 1, "C16", 1, width=.35)
    join("U14", 3, "C17", 1, width=.35)
    join("U14", 3, "U14", 4, width=.35)
    join("U14", 4, "U14", 5, width=.35)
    join("C16", 2, "C17", 2, width=.35)
    escape("C17", 2, 63.525, 9.475)
    join("U14", 12, "U14", 13, width=.35)
    join("U14", 13, "U14", 14, width=.35)
    join("U14", 14, "C18", 1, width=.35)
    join("U14", 16, "C19", 1, width=.35)

    # USB supply, soft start and converter input.
    def run(net, width, *points):
        for a, c in zip(points, points[1:]):
            track(net, p(*a), p(*c), width, k.F_Cu, True)
    join("Q5", 1, "C21", 1, [(71.95, 17.6)], .25)
    join("Q5", 2, "C21", 2, [(73.85, 17.6)], .5)
    join("C21", 1, "R26", 2, [(72.125, 19.0), (75.725, 19.0)], .25)
    # JP5.1 connects through its barrel to the VBUS island. Pin 2 runs
    # directly to the switch source, entirely on the host side.
    escape("Q5", 2, 74.75, 16.5)
    next(t for t in b.GetTracks() if not isinstance(t, k.PCB_VIA)
         and t.GetEnd() == p(74.75, 16.5)).SetWidth(mm(.5))
    track("USB_FEED",p(74.75,16.5),p(74.75,21.44),.55,k.B_Cu,True)
    track("USB_FEED",p(74.75,21.44),p(74.99,21.68),.55,k.B_Cu,True)
    text("BENCH", 78.62, 21.86, .8)
    join("Q5", 3, "C20", 1, [(75.5, 13.95)], .7)
    join("C20", 2, "R26", 1, width=.4)
    escape("C20", 2, 77.25, 15.45)
    escape("R26", 1, 77.25, 17.175)
    join("C20", 1, "U15", 1, [(76.55, 13.55), (77.95, 12.15), (77.95, 3.9), (78.85, 3.0)], 1)
    # Isolated 9 V down the pin side of U15, then through D11.
    join("U15", 6, "C22", 1, width=.6)
    join("C22", 1, "R27", 1, width=.6)
    join("R27", 1, "R28", 1, width=.6)
    join("R28", 1, "D11", 2, [(83.35, 27.2)], .6)

    # Keep the physical RESET switch accessible across the routing bottleneck
    # below JP5. Cross the VUSB_ISO trace on B.Cu, outside the host domain.
    escape("R2",1,72.4,24.05)
    escape("SW1",1,85.425,17.1)
    reset=[(72.4,24.05),(78.7,24.05),(80.05,25.4),(81.7,25.4),(85.425,21.675),(85.425,17.1)]
    for a,bp in zip(reset,reset[1:]):
        track("EN",p(*a),p(*bp),.20,k.B_Cu,True)
