"""Reader-facing circuits from the harness to the protected node and both rails."""


def power_sheets(Sheet):
    s = Sheet('input', 1, 'Protect the 12 V input', 610,
              'Feed J1 from a fused, surge-suppressed 9–16 V accessory circuit and leave pins 2 and 3 empty. '
              'U13 protects VEH_OUT. D12 isolates that node from USB power at TP2. R29 and R30 discharge the vehicle sense rail.')

    # Keep the complete high-side path on one line, with the clamps on their
    # respective sides of the disconnect. The two sets of GND symbols are common.
    s.ic('J1', 20, 65, 110, 200, [
        ('r', 70, 1, 'VBAT_IN'), ('r', 105, 2, 'NC'),
        ('r', 140, 3, 'NC'), ('r', 175, 4, 'GND')])
    s.two('F1', 205, 135, 'h')
    s.ic('U13', 566, 65, 206, 397, [
        ('l', 70, '1,2', 'IN'), ('l', 114, 4, 'NC'),
        ('l', 146, 7, 'SHDN'), ('l', 178, 13, 'NC'),
        ('l', 217, 3, 'UVLO'), ('l', 335, 5, 'OVP'),
        ('b', 44, 6, 'MODE'), ('b', 103, 8, 'RTN'), ('b', 160, 17, 'EP_RTN'),
        ('r', 70, '15,16', 'OUT'), ('r', 114, 10, 'IMON'),
        ('r', 146, 14, 'FLT'), ('r', 265, 11, 'ILIM'),
        ('r', 315, 12, 'DVDT'), ('r', 365, 9, 'GND')])
    s.w('VBAT_IN', (150, 135), (175, 135))
    s.w('VBAT_FUSED', (235, 135), (546, 135))
    s.t('rail', 360, 121, 'VBAT_FUSED', 'middle')
    for ref, x in [('D2', 267), ('C12', 365)]:
        s.two(ref, x, 215, 'v')
        s.w('VBAT_FUSED', (x, 135), (x, 185))
        s.dot('VBAT_FUSED', x, 135)
        s.w('GND', (x, 245), (x, 302))
    s.w('GND', (150, 240), (175, 240), (175, 302), (365, 302))
    s.dot('GND', 267, 302)
    s.w('GND', (267, 302), (267, 320))
    s.gnd(267, 320)

    s.w('VEH_OUT', (792, 135), (1022, 135))
    s.w('VEH_OUT', (904, 135), (904, 80))
    s.dot('VEH_OUT', 904, 135)
    s.rail('VEH_OUT', 904, 80)
    s.two('D12', 1052, 135, 'l')
    s.w('VIN_PROTECTED', (1082, 135), (1110, 135))
    s.w('VIN_PROTECTED', (1110, 135), (1110, 80))
    s.rail('VIN_PROTECTED', 1110, 80)
    for ref, x in [('D1', 824), ('D10', 904), ('C14', 994), ('C15', 1110)]:
        net = 'VIN_PROTECTED' if ref == 'C15' else 'VEH_OUT'
        s.two(ref, x, 201, 'v')
        s.w(net, (x, 135), (x, 171))
        if x != 904:
            s.dot(net, x, 135)
        s.w('GND', (x, 231), (x, 266))
    s.w('GND', (824, 266), (1110, 266))
    for x in (904, 954, 994):
        s.dot('GND', x, 266)
    s.w('GND', (954, 266), (954, 280))
    s.gnd(954, 280)

    s.rail('VEH_OUT', 1128, 361)
    s.two('R29', 1128, 391)
    s.w('BLEED_MID', (1128, 421), (1128, 464))
    s.two('R30', 1128, 494)
    s.gnd(1128, 524)

    # Draw the entire threshold ladder and its local return. Pin 9 alone
    # connects directly to system ground. The exposed pad belongs to EF_RTN.
    s.two('R19', 448, 208, 'v')
    s.two('R20', 448, 340, 'v')
    s.two('R21', 448, 465, 'v')
    s.w('VBAT_FUSED', (448, 135), (448, 178))
    s.dot('VBAT_FUSED', 448, 135)
    s.w('EF_UV', (448, 238), (448, 310))
    s.w('EF_OV', (448, 370), (448, 435))
    for net, y in [('EF_UV', 282), ('EF_OV', 400)]:
        s.w(net, (448, y), (546, y))
        s.dot(net, 448, y)
        s.t('net', 492, y - 9, net, 'middle')
    s.t('sub', 105, 414, 'Typical input thresholds', 'start')
    s.t('note', 105, 441, 'Start at 8.22 V on a rising input.', 'start')
    s.t('note', 105, 465, 'Stop below 7.60 V or above 18.09 V.', 'start')
    s.t('note', 105, 489, 'All voltages relative to U13 RTN.', 'start')

    for ref, net, x, y in [('R22', 'EF_ILIM', 1040, 330), ('C13', 'EF_DVDT', 895, 380)]:
        s.two(ref, x, 456, 'v')
        s.w(net, (792, y), (x, y), (x, 426))
        s.t('net', 847, y - 9, net, 'middle')
        s.w('EF_RTN', (x, 486), (x, 535))
    s.w('GND', (792, 430), (819, 430), (819, 466))
    s.gnd(819, 466)
    s.w('EF_RTN', (448, 495), (448, 535), (1040, 535))
    for x in (610, 669, 726):
        s.w('EF_RTN', (x, 482), (x, 535))
        s.dot('EF_RTN', x, 535)
    s.dot('EF_RTN', 895, 535)
    s.t('net', 493, 526, 'EF_RTN', 'middle')
    s.t('note', 744, 568, 'Keep this local return separate from system ground.', 'middle')

    rails = Sheet('rails', 2, 'Generate 5 V and 3.3 V', 615,
                  'Both converters draw from the protected rail at TP2. D12 feeds it from J1 and D11 feeds it from U15 when JP5 is fitted. '
                  'Use TP1 as the ground reference when checking TP2, TP3 and TP4.')
    _draw_rails(rails)
    return [s, rails]


def _draw_rails(s):
    # A shared input spine makes the parallel topology explicit. Use the same
    # spacing in the two rows so a reader can compare the converter circuits.
    s.rail('VIN_PROTECTED', 125, 78)
    s.w('VIN_PROTECTED', (125, 78), (125, 390), (371, 390))
    s.w('VIN_PROTECTED', (125, 110), (371, 110))
    s.dot('VIN_PROTECTED', 125, 110)
    s.tp('TP2', 298, 64)
    s.w('VIN_PROTECTED', (298, 64), (298, 110))
    s.dot('VIN_PROTECTED', 298, 110)
    for y, ref, cin, cout, tp, net in [
            (110, 'U1', 'C1', 'C2', 'TP3', 'V5'),
            (390, 'U2', 'C3', 'C4', 'TP4', 'V3V3')]:
        s.ic(ref, 391, y - 65, 208, 133, [
            ('l', 65, 1, 'IN'), ('b', 104, 2, 'GND'), ('r', 65, 3, 'OUT')])
        s.w(net, (619, y), (1080, y), (1080, y - 40))
        s.rail(net, 1080, y - 40)
        s.tp(tp, 805, y - 45)
        s.w(net, (805, y - 45), (805, y))
        s.dot(net, 805, y)
        for cap, x, supply in [(cin, 224, 'VIN_PROTECTED'), (cout, 699, net)]:
            s.two(cap, x, y + 69, 'v')
            s.w(supply, (x, y), (x, y + 39))
            s.dot(supply, x, y)
            s.w('GND', (x, y + 99), (x, y + 130))
        s.w('GND', (224, y + 130), (699, y + 130))
        s.w('GND', (495, y + 88), (495, y + 150))
        s.dot('GND', 495, y + 130)
        s.gnd(495, y + 150)

    s.tp('TP1', 332, 207)
    s.w('GND', (332, 207), (332, 240))
    s.dot('GND', 332, 240)
    s.t('sub', 805, 164, '5 V  ·  1 A converter', 'start')
    s.t('note', 805, 190, 'CAN transceiver supplies on U5, U6 and U7', 'start')
    s.t('sub', 805, 444, '3.3 V  ·  2 A converter', 'start')
    s.t('note', 805, 470, 'ESP32, interlock and bus logic', 'start')
    s.two('R1', 1080, 442, 'v')
    s.two('D3', 1080, 526, 'u', label=(1112, 523, 'start'))
    s.w('V3V3', (1080, 390), (1080, 412))
    s.dot('V3V3', 1080, 390)
    s.w('LED_POWER', (1080, 472), (1080, 496))
    s.w('GND', (1080, 556), (1080, 573))
    s.gnd(1080, 573)
