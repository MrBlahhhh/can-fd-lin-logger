"""Rev H design source. Coordinate origin is the upper left of the PCB, in mm."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "bus-logger"
CAN_X = (34, 50.5, 67)
CAN_Y = 43.6
PWR_X = 16.1
LIN_X = 79.7
PORT_Y = 56.5
USB_X = 71.5
BOARD_W, BOARD_H = 92, 64
PARTS = []
R = "Resistor_SMD:R_0603_1608Metric"
C = "Capacitor_SMD:C_0603_1608Metric"
C8 = "Capacitor_SMD:C_0805_2012Metric"
SO8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
SO14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"
# CAN FD controller centers. CAN 1 sits left of U3, CAN 3 to its right.
FD_XY = {1: (36.6, 32.3), 3: (74.6, 30)}
SOT = "Package_TO_SOT_SMD:SOT-23"
G, V, B, P = "GND", "V3V3", "V5", "VIN_PROTECTED"


def part(ref, value, footprint, pins, x, y, angle=0, names="", mpn="", dnp=False):
    if isinstance(pins, list):
        pins = dict(enumerate(pins, 1))
    if isinstance(names, str):
        names = dict(enumerate(names.split(), 1))
    original = footprint
    if ref in ("U1", "U2", "U15"):
        footprint = "LoggerEdge:EVISUN_" + value
    elif ref == "U13":
        footprint = "LoggerEdge:TPS26600_PWP16"
    elif ref in ("J1","J2","J3","J4","J5","J6"):
        footprint = "LoggerEdge:" + footprint.split(":")[1] + "_Edge"
    PARTS.append(dict(source=original, ref=ref, value=value, footprint=footprint, x=x, y=y, rotation=angle,
                      pins={str(k): v for k, v in pins.items()},
                      names={str(k): v for k, v in names.items()}, mpn=mpn or value,
                      group=group, dnp=dnp))


def res(num, value, a, b, x, y, angle=0):
    part(f"R{num}", value, R, [a, b], x, y, angle, mpn=f"{value} 1% 0603")


def cap(num, a, b, x, y, angle=0, value="100nF", size=C):
    # The X5R values are JLCPCB Basic parts, rated 25 V on the 3.3 V and 5 V rails.
    rating = {"18pF": "C0G 50V", "4.7uF": "X7R 100V", "1uF": "X5R 50V",
              "10uF": "X5R 25V", "22uF": "X5R 25V"}.get(value, "X7R 50V")
    part(f"C{num}", value, size, [a, b], x, y, angle, mpn=f"{value} {rating}")


def port(idx, title, center, nets):
    n = len(nets)
    lib = f"Connector_Phoenix_MC:PhoenixContact_MC_1,5_{n}-G-3.5_1x0{n}_P3.50mm_Horizontal"
    part(f"J{idx}", title, lib, nets, center - 1.75*(n-1), PORT_Y,
         names={i: net or "NC" for i,net in enumerate(nets,1)},
         mpn=f"KF2EDGR-3.5-{n}P")


def shunt(i,first,second,x,y):
    part(f"JP{i}", "LIN BIAS",
         "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
         [first,second], x,y,90,"A B","2.54mm 1x02 header (ship open)")


group = "Power"
port(1, "12V INPUT", PWR_X, ["VBAT_IN", "", "", G])
part("F1", "2A T 63V", "Fuse:Fuse_1206_3216Metric", ["VBAT_IN","VBAT_FUSED"],
     10.85, 48, 90, mpn="0468002.NRHF")
raw, rtn, veh = "VBAT_FUSED", "EF_RTN", "VEH_OUT"
part("D2","SMCJ36CA","Diode_SMD:D_SMC",[raw,G],13.6,39.5,180,"AC AC","SMCJ36CA")
part("D1","SS36","Diode_SMD:D_SMC",[veh,G],4,41.8,-90,"K A","SS36-E3/57T")
part("D10","SMBJ18A","Diode_SMD:D_SMB",[veh,G],12.25,31.8,180,"K A","SMBJ18A")
part("U13","TPS26600","Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask3x3mm_ThermalVias",
     [raw,raw,"EF_UV","","EF_OV",rtn,"",rtn,G,"","EF_ILIM","EF_DVDT","","",veh,veh,rtn],
     23,37,90,"IN IN UVLO NC OVP MODE SHDN RTN GND IMON ILIM DVDT NC FLT OUT OUT EP_RTN","TPS26600PWPR")
part("C12","4.7uF","Capacitor_SMD:C_1210_3225Metric",[raw,G],17.4,45.8,-90,mpn="4.7uF X7R 100V")
cap(13,"EF_DVDT",rtn,22.6,31.3,180)
cap(14,veh,G,17.9,33.7,90,"1uF")
# Block USB backfeed even below U13's reverse-comparator trip current.
part("D12","S2M","Diode_SMD:D_SMA",[P,veh],6.6,31.15,-90,"K A","S2M")
for n, a, b, x in ((29,veh,"BLEED_MID",17.7),(30,"BLEED_MID",G,23)):
    part(f"R{n}","1k","Resistor_SMD:R_1206_3216Metric",[a,b],x,28.1,mpn="1k 1% 1206")
part("C15","22uF","Capacitor_SMD:CP_Elec_6.3x5.8",[P,G],4.12,17.15,-90,"+ -",
     "22uF 50V 105C SMD Al 6.3x5.8")
res(19,"130k",raw,"EF_UV",20.8,43.1)
res(20,"12k","EF_UV","EF_OV",23.2,45.5)
res(21,"10k","EF_OV",rtn,25.6,43.1)
res(22,"10k","EF_ILIM",rtn,26.2,31.3)
# LM78xx-pinout switching modules. The 2 A body extends below its pin row,
# the 1 A body above. Keep the two footprints distinct.
part("U1","K7805-1000R3","Converter_DCDC:Converter_DCDC_TRACO_TSR-1_THT",
     [P,G,B],13,23,0,"IN GND OUT")
part("U2","K7803-2000R3","Converter_DCDC:Converter_DCDC_RECOM_R-78B-2.0_THT",
     [P,G,V],13,10,0,"IN GND OUT")
for i, (net,y) in enumerate(((B,23),(V,10))):
    cap(1+i*2,P,G,5,y+(2 if not i else 0),90,"4.7uF","Capacitor_SMD:C_1210_3225Metric")
    cap(2+i*2,net,G,24-.55*i,y,-90,"22uF","Capacitor_SMD:C_1206_3216Metric")
res(1,"220",V,"LED_POWER",12,3)
part("D3","POWER","LED_SMD:LED_0805_2012Metric",[G,"LED_POWER"],17,3,180,"K A","KT-0805G")
for i, name in enumerate((G,P,B,V)):
    part(f"TP{i+1}",name,"TestPoint:TestPoint_Pad_D1.5mm",[name], 28+3.7*i, 26.3, mpn="PCB pad")

group = "Core"
gpio = "GND VDD3V3 EN IO4 IO5 IO6 IO7 IO15 IO16 IO17 IO18 IO8 IO19 IO20 IO3 IO46 IO9 IO10 IO11 IO12 IO13 IO14 IO21 IO47 IO48 IO45 IO0 IO35 IO36 IO37 IO38 IO39 IO40 IO41 IO42 RXD0 TXD0 IO2 IO1 GND EP_GND"
core = {1:G,2:V,3:"EN",4:"LIN_EN",5:"ACT_N",6:"LIN_RX",7:"B_MISO_CPU",8:"B_MOSI",
        9:"B_SCK",10:"A_MOSI",12:"TX_HEART",13:"USB_DM",14:"USB_DP",15:"JTAG_SEL",
        17:"VEH_MON",18:"CS1_REQ",19:"CS3_REQ",20:"REQ1",21:"REQ2",22:"REQ3",23:"IRQ1_N",
        27:"BOOT_N",31:"A_SCK",32:"A_MISO",33:"TWAI_TX",34:"TWAI_RX",35:"IRQ3_N",38:"REQ_LIN",39:"LIN_TX",40:G,41:G}
part("U3","ESPS3-32E-N16R8","RF_Module:ESP32-S3-WROOM-1U",
     [core.get(i,"") for i in range(1,42)],56,26.1,-90,gpio)
res(23,"220","B_MISO_CPU","B_MISO",56.79,14.55,90)
res(25,"10k","JTAG_SEL",V,42.69,26.05,180)
import usb_f
usb_f.add(part, cap, res)
group = "Interlock"
# TPS3808G01: open-drain reset. CT open, MR follows the physical ESP reset.
# Sense VEH_OUT independently of the logic supply and USB converter.
part("U16","TPS3808G01","Package_TO_SOT_SMD:SOT-23-6",
     ["VEH_OK",G,"EN","","VEH_SENSE",V],25.6,17.85,0,
     "RESET_N GND MR_N CT SENSE VDD","TPS3808G01DBVR")
res(31,"180k",veh,"VEH_SENSE",27.65,20.65,180)
res(32,"10k","VEH_SENSE",G,29.25,18.0)
res(33,"10k","VEH_OK",V,24,14.5)
cap(23,V,G,27.6,15.15)
res(43,"10k","VEH_OK","VEH_MON",41.25,12.52)

# No direct connection between the processor and any MOSFET gate.
permit = "TX_PERMIT"
part("U17","74HC08",SO14,
     ["REQ1",permit,"TX_EN1","REQ2",permit,"TX_EN2",G,"TX_EN3",
      "REQ3",permit,"TX_EN_LIN","REQ_LIN",permit,V],36.75,18.35,0,
     "1A 1B 1Y 2A 2B 2Y GND 3Y 3A 3B 4Y 4A 4B VCC","74HC08D,653")
cap(24,V,G,42.1,15.25,-90)
for n,net,x,y in ((34,"REQ1",31.95,14.7),(35,"REQ2",31.95,19.9),
                  (36,"REQ3",42.15,21.85),(37,"REQ_LIN",42.15,18.5),
                  (38,"TX_HEART",24.0,5.9)):
    res(n,"10k",net,G,x,y,90)
# A high held through reset can trigger the first half only. The second
# half needs a falling edge with the first output high. Both expire.
part("U18","74HC123","Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
     [G,"TX_HEART","VEH_OK","",permit,"GND","WD_RC2",G,
      "TX_HEART","WD_ARM","VEH_OK","","WD_ARM","GND","WD_RC1",V],
     30.8,6.85,0,"1A 1B 1RD 1QN 2Q 2C 2RC GND 2A 2B 2RD 2QN 1Q 1C 1RC VCC","74HC123D,653")
cap(25,V,G,36.4,1.55)
res(39,"180k",V,"WD_RC1",38.2,4.6,180)
cap(26,"WD_RC1","GND",35.8,4.32,-90)
res(42,"180k",V,"WD_RC2",27.6,13.1)
cap(28,"WD_RC2","GND",25.85,9.4,90)
# Avoid the variable 47/48 voltage domain. GPIO10/11 low glitches are idle.
part("U19","74LVC2G04","Package_TO_SOT_SMD:SOT-363_SC-70-6",
     ["CS1_REQ",G,"CS3_REQ","CS3_N",V,"CS1_N"],39.8,9.9,0,
     "1A GND 2A 2Y VCC 1Y","74LVC2G04GW,125")
res(40,"10k","CS1_REQ",G,37.1,8.2,180)
res(41,"10k","CS3_REQ",G,36.85,12.1,180)
cap(27,V,G,42.45,9.9,90)

for i, x in enumerate(CAN_X,1):
    group = f"CAN {i}"
    a = 100*i
    y = CAN_Y
    lo,hi = f"CAN{i}_L",f"CAN{i}_H"
    port(1+i, "CAN 2 CLASSIC" if i==2 else f"CAN {i} FD", x+1, [lo, hi, ""])
    tx, rx = ("TWAI_TX", "TWAI_RX") if i == 2 else (f"TXCAN{i}", f"RXCAN{i}")
    part(f"D{i+4}","PESD2CANFD24V",SOT,[lo,hi,G],x-.75,y+8.0,90,"L H GND","PESD2CANFD24V-T")
    # The same /3 transceiver on every port. S has an internal pulldown that
    # would enable the driver. R103-R303 hold it high while Q2-Q4
    # invert the enable, including the ESP32's documented LOW boot glitch.
    part(f"U{i+4}","TJA1051T/3",SO8,[tx,G,B,rx,V,lo,hi,f"SILENT{i}"],
         x-.75,y-1.5,-90,"TXD GND VCC RXD VIO CANL CANH S","TJA1051T/3/1J")
    cap(a+1,V,G,x-5.2,y+1.1,180)
    cap(a+3,B,G,x-(1.4 if i==1 else .75),y-6.65)
    cap(a+4,B,G,x-5.48,y-5.15,180,"10uF",C8)
    res(a+3,"5.1k",f"SILENT{i}",V,x+4.4,y+2.3)
    part(f"Q{i+1}","AO3400A",SOT,[f"TX_EN{i}",G,f"SILENT{i}"],
         x+4.45,y+5.05,180,"G S D","AO3400A")
    res(a+7,"5.1k",f"TX_EN{i}",G,x+7.54,y+4.9,-90)
    res(a+4,"10k",tx,V,x+(7.4 if i==1 else 5),y-.4,90)
    if i==2:
        continue
    # MCP2518FD in SOIC-14, DS20006027 pin table.
    bus = {1:"A",3:"B"}[i]
    irq, cs, osc1, osc2 = f"IRQ{i}_N", f"CS{i}_N", f"OSC{i}_IN", f"OSC{i}_OUT"
    cx, cy = FD_XY[i]
    part(f"U{8+i}","MCP2518FD",SO14,
         [tx,rx,"",irq,osc2,osc1,G,"","",bus+"_SCK",bus+"_MOSI",bus+"_MISO",cs,V],
         cx,cy,90,"TXCAN RXCAN CLKO INT_N OSC2 OSC1 VSS INT1 INT0_XSTBY SCK SDI SDO CS_N VDD",
         "MCP2518FDT-E/SL")
    cap(a+2,V,G,cx-6.3,cy-1.9,180)
    res(a+1,"10k",cs,V,cx-6.3,cy+.1)
    res(a+2,"10k",irq,V,cx-6.3,cy+1.9)
    # 12 pF crystal. 18 pF each side in series plus about 3 pF of pin and trace.
    part(f"Y{i}","40MHz","Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
         [osc1,G,osc2,G],cx+2.3,cy+6.2,90,"X1 GND X2 GND","SX32Y040000BC1T001")
    cap(a+5,osc1,G,cx+5.6,cy+7.6,-90,"18pF")
    cap(a+6,osc2,G,cx-.95,cy+4.6,180,"18pF")
group = "LIN"
port(5,"LIN",LIN_X,["LIN",""])
part("U8","TLIN1029A-Q1",SO8,["LIN_RX","LIN_EN","","LIN_TXD",G,"LIN",veh,""],
     82,43,-90,"RXD EN NC TXD GND LIN VSUP NC","TLIN1029ADRQ1")
res(17,"5.1k","LIN_RX",V,83.5,37.5)
res(18,"5.1k","LIN_EN",G,83.6,35.9)
cap(10,veh,G,78,45.5,90)
cap(11,"LIN",G,81,49,180,"220pF")
# One half of the CAN part. 24 V standoff also covers a jump start.
part("D8","PESD2CANFD24V",SOT,["LIN","",G],77.6,51.3,90,"L NC GND","PESD2CANFD24V-T")
# U8 cannot listen with its driver off, so Q1 gates TXD. With the gate low it
# blocks LIN_TX and R404 holds TXD recessive. AO3400A is G, S, D in SOT-23.
part("Q1","AO3400A",SOT,["TX_EN_LIN","LIN_TX","LIN_TXD"],86,31,0,"G S D","AO3400A")
res(403,"5.1k","TX_EN_LIN",G,86,28.2)
res(404,"10k","LIN_TXD",V,86,33.8)
shunt(4,"LIN_BIAS","LIN",84.5,51)
part("D9","BAV70",SOT,[veh,"","LIN_D"],87.5,38,
     0,"A NC K","BAV70")
part("R406","1k","Resistor_SMD:R_2512_6332Metric",["LIN_D","LIN_BIAS"],
     88.1,45,-90,mpn="1k 1% 2W 2512")
if __name__ == "__main__":
    assert len({p["ref"] for p in PARTS}) == len(PARTS)
    (ROOT/"design.json").write_text(json.dumps({"parts":PARTS}, indent=2)+"\n")
    libs = sorted({p["footprint"].split(":")[0] for p in PARTS})
    with (ROOT/"fp-lib-table").open("w") as out:
        print("(fp_lib_table\n  (version 7)",file=out)
        for lib in libs:
            if lib == "LoggerEdge":
                print('  (lib (name "LoggerEdge")(type "KiCad")(uri "${KIPRJMOD}/LoggerEdge.pretty")(options "")(descr "KiCad edge variants"))',file=out)
                continue
            print(f'  (lib (name "{lib}")(type "KiCad")(uri "${{KICAD10_FOOTPRINT_DIR}}/{lib}.pretty")(options "")(descr ""))',file=out)
        print(")",file=out)
    print(len(PARTS),"components")
