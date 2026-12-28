"""Rev I design source. Coordinate origin is the upper left of the PCB, in mm."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "bus-logger"
CAN_X = (34, 50.5, 67)
CAN_Y = 59.6
PWR_X = 16.1
LIN_X = 79.7
PORT_Y = 72.5
USB_X = 71.5
BOARD_W, BOARD_H = 92, 80
PARTS = []
R = "Resistor_SMD:R_0603_1608Metric"
C = "Capacitor_SMD:C_0603_1608Metric"
C8 = "Capacitor_SMD:C_0805_2012Metric"
SO8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
SO14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"
# CAN FD controller centers. CAN 1 sits left of U3, CAN 3 to its right.
FD_XY = {1: (36.6, 45.5), 3: (73.5, 43.5)}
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
    elif ref == "U3":
        footprint = "LoggerEdge:DOIT_ESPS3_32E"
    elif ref in ("JP4", "JP5"):
        footprint = "LoggerEdge:Header_2P_1mm1"
    elif ref in ("Y1","Y3"):
        footprint = "LoggerEdge:JWT_3225"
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
     10.85, 64, 90, mpn="0468002.NRHF")
raw, rtn, veh = "VBAT_FUSED", "EF_RTN", "VEH_OUT"
part("D2","SMCJ36CA","Diode_SMD:D_SMC",[raw,G],13.6,55.5,180,"AC AC","SMCJ36CA")
part("D1","SS36","Diode_SMD:D_SMC",[veh,G],20.725,42.65,90,"K A","SS36-E3/57T")
part("D10","SMBJ18A","Diode_SMD:D_SMB",[veh,G],12.25,47.8,180,"K A","SMBJ18A")
part("U13","TPS26600","Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask3x3mm_ThermalVias",
     [raw,raw,"EF_UV","","EF_OV",rtn,"",rtn,G,"","EF_ILIM","EF_DVDT","","",veh,veh,rtn],
     23,53,90,"IN IN UVLO NC OVP MODE SHDN RTN GND IMON ILIM DVDT NC FLT OUT OUT EP_RTN","TPS26600PWPR")
part("C12","4.7uF","Capacitor_SMD:C_1210_3225Metric",[raw,G],17.4,61.8,-90,mpn="4.7uF X7R 100V")
cap(13,"EF_DVDT",rtn,25.9,45.4,180)
cap(14,veh,G,17.9,49.7,90,"1uF")
# Block USB backfeed even below U13's reverse-comparator trip current.
part("D12","S2M","Diode_SMD:D_SMA",[P,veh],6.6,47.15,-90,"K A","S2M")
for n, a, b, y, r in ((29,veh,"BLEED_MID",44.35,180),(30,"BLEED_MID",G,41.75,0)):
    part(f"R{n}","1k","Resistor_SMD:R_1206_3216Metric",[a,b],12.9,y,r,mpn="1k 1% 1206")
part("C15","22uF","Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",[P,G],4.12,16.15,-90,"+ -",
     "50YXF22MEFCT15X11")
res(19,"130k",raw,"EF_UV",20.8,59.1)
res(20,"12k","EF_UV","EF_OV",23.2,61.5)
res(21,"10k","EF_OV",rtn,25.6,59.1)
res(22,"10k","EF_ILIM",rtn,26.25,47.3)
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
    part(f"TP{i+1}",name,"TestPoint:TestPoint_Pad_D1.5mm",[name], 11+3.7*i, 28.2, mpn="PCB pad")

group = "Core"
gpio = "GND VDD3V3 EN IO4 IO5 IO6 IO7 IO15 IO16 IO17 IO18 IO8 IO19 IO20 IO3 IO46 IO9 IO10 IO11 IO12 IO13 IO14 IO21 IO47 IO48 IO45 IO0 IO35 IO36 IO37 IO38 IO39 IO40 IO41 IO42 RXD0 TXD0 IO2 IO1 GND EP_GND"
core = {1:G,2:V,3:"EN",4:"LIN_WAKE",5:"TX_HEART",6:"LIN_RX",7:"B_MISO_CPU",8:"CS3_REQ",
        9:"B_SCK",10:"A_MOSI",11:"B_MOSI",12:"CS1_REQ",13:"USB_DM",14:"USB_DP",15:"JTAG_SEL",
        17:"SD_D0",18:"SD_CLK_SRC",19:"SD_CMD",20:"REQ1",21:"REQ2",22:"REQ3",23:"IRQ1_N",
        27:"BOOT_N",31:"A_SCK",32:"A_MISO",33:"TWAI_TX",34:"TWAI_RX",35:"IRQ3_N",36:"VEH_MON",37:"SD_CD_CPU",38:"REQ_LIN",39:"LIN_TX",40:G,41:G}
part("U3","ESPS3-32E-N16R8","RF_Module:ESP32-S3-WROOM-1U",
     [core.get(i,"") for i in range(1,42)],56,26.1,-90,gpio)
res(23,"220","B_MISO_CPU","B_MISO",56.79,14.55,90)
res(24,"33","SD_CLK_SRC","SD_CLK",43.1,22.925,180)
res(25,"10k","JTAG_SEL",V,42.69,26.05,180)
import usb_f
usb_f.add(part, cap, res)
group = "Storage"
sd = {"1":"SD_D2","2":"SD_D3","3":"SD_CMD","4":V,"5":"SD_CLK","6":G,
      "7":"SD_D0","8":"SD_D1","9":"SD_DETECT","10":G,"SH":G}
part("J7","microSD","Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5",
     sd,35.22,9.7,180,"DAT2 DAT3 CMD VDD CLK GND DAT0 DAT1 CD COMMON","DM3AT-SF-PEJM5")
for i,net in enumerate(("SD_D2","SD_D3","SD_CMD","SD_D0","SD_D1","SD_DETECT")):
    # The two active pull-ups sit directly on the SDMMC signal paths.
    pos = [(28,20.9,-90),(30,20.9,-90),(33.82,19.45,180),(43.9,20.15,0),
           (31.92,21.9,-90),(33.55,21.9,-90)][i]
    res(11+i,"10k",net,V,*pos)
cap(8,V,G,44.4,17.5,90)
cap(9,V,G,25.35,15.8,0,"10uF",C8)
# Limit contention from UART0 boot messages before GPIO43 becomes an input.
res(44,"2.2k","SD_DETECT","SD_CD_CPU",24.3,19.0)

group = "Interlock"
# TPS3808G01: open-drain reset. CT open, MR follows the physical ESP reset.
# Sense VEH_OUT independently of the logic supply and USB converter.
part("U16","TPS3808G01","Package_TO_SOT_SMD:SOT-23-6",
     ["VEH_OK",G,"EN","","VEH_SENSE",V],14.6,34.35,0,
     "RESET_N GND MR_N CT SENSE VDD","TPS3808G01DBVR-TP")
res(31,"180k",veh,"VEH_SENSE",19.7,32.25,180)
res(32,"10k","VEH_SENSE",G,19.7,34.5)
res(33,"10k","VEH_OK",V,13,31.0)
cap(23,V,G,16.6,31.65)
res(43,"10k","VEH_OK","VEH_MON",53.0,37.95)

# No direct connection between the processor and any MOSFET gate.
# 2.93 V trip. A 3.08 V part can stay in reset at U2's 3.168 V tolerance floor.
part("U21","TLV803S",SOT,[G,"VEH_OK",V],11.75,37.9,0,
     "GND RESET_N VDD","TLV803SDBZR")
cap(31,V,G,14.55,38.1,-90)
permit = "TX_PERMIT"
part("U17","74HC08",SO14,
     ["REQ1",permit,"TX_EN1","REQ2",permit,"TX_EN2",G,"TX_EN3",
      "REQ3",permit,"TX_EN_LIN","REQ_LIN",permit,V],49.75,45.35,0,
     "1A 1B 1Y 2A 2B 2Y GND 3Y 3A 3B 4Y 4A 4B VCC","74HC08D,653")
cap(24,V,G,55.1,42.25,-90)
for n,net,x,y in ((34,"REQ1",44.95,41.7),(35,"REQ2",44.95,46.9),
                  (36,"REQ3",55.15,48.85),(37,"REQ_LIN",55.15,45.5),
                  (38,"TX_HEART",23.0,32.9)):
    res(n,"10k",net,G,x,y,90)
# A high held through reset can trigger the first half only. The second
# half needs a falling edge with the first output high. Both expire.
part("U18","74HC123","Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
     [G,"TX_HEART","VEH_OK","",permit,"GND","WD_RC2",G,
      "TX_HEART","WD_ARM","VEH_OK","","WD_ARM","GND","WD_RC1",V],
     29.8,33.85,0,"1A 1B 1RD 1QN 2Q 2C 2RC GND 2A 2B 2RD 2QN 1Q 1C 1RC VCC","74HC123D,653")
cap(25,V,G,35.4,28.55)
res(39,"180k",V,"WD_RC1",37.2,31.6,180)
cap(26,"WD_RC1","GND",34.8,31.32,-90)
res(42,"180k",V,"WD_RC2",26.6,40.1)
cap(28,"WD_RC2","GND",24.85,36.4,90)
# Avoid the variable 47/48 voltage domain. GPIO8/15 low glitches are idle. GPIO18 can also pulse high, on MOSI only.
part("U19","74LVC2G14","Package_TO_SOT_SMD:SOT-363_SC-70-6",
     ["CS1_REQ",G,"CS3_REQ","CS3_N",V,"CS1_N"],41.8,35.9,0,
     "1A GND 2A 2Y VCC 1Y","74LVC2G14GW,125")
res(40,"10k","CS1_REQ",G,39.1,34.2,180)
res(41,"10k","CS3_REQ",G,38.85,38.1,180)
cap(27,V,G,44.45,35.9,90)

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
    irq, cs, osc1, clock = f"IRQ{i}_N", f"CS{i}_N", f"OSC{i}_IN", f"CLK{i}_SRC"
    cx, cy = FD_XY[i]
    part(f"U{8+i}","MCP2518FD",SO14,
         [tx,rx,"",irq,"",osc1,G,"","",bus+"_SCK",bus+"_MOSI",bus+"_MISO",cs,V],
         cx,cy,90,"TXCAN RXCAN CLKO INT_N OSC2 OSC1 VSS INT1 INT0_XSTBY SCK SDI SDO CS_N VDD",
         "MCP2518FDT-E/SL")
    cap(a+2,V,G,cx-6.3,cy-1.9,180)
    res(a+1,"10k",cs,V,cx-6.3,cy+.1)
    res(a+2,"10k",irq,V,cx-6.3,cy+1.9)
    # External clock drives OSC1. Leave OSC2 open.
    part(f"Y{i}","40MHz CMOS","Oscillator:JWT_3225",
         [V,G,clock,V],cx+2.3,cy+7.15,0,"OE GND OUT VDD","YF4040M00033T8188097")
    cap(a+5,V,G,cx-.65,cy+7.15,-90)
    res(a+5,"33",clock,osc1,cx+5.25,cy+5.85,90)
group = "LIN"
port(5,"LIN",LIN_X,["LIN",""])
part("U8","TLIN1029A-Q1",SO8,["LIN_RX","LIN_EN","","LIN_TXD",G,"LIN",veh,""],
     82,59,-90,"RXD EN NC TXD GND LIN VSUP NC","TLIN1029ADRQ1")
res(17,"5.1k","LIN_RX",V,83.5,53.5)
res(18,"5.1k","LIN_WAKE",G,87.55,36.05)
cap(10,veh,G,83.46,63.45)
cap(11,"LIN",G,81,65,180,"220pF")
# One half of the CAN part. 24 V standoff also covers a jump start.
part("D8","PESD2CANFD24V",SOT,["LIN","",G],77.6,67.3,90,"L NC GND","PESD2CANFD24V-T")
# U8 cannot listen with its driver off, so Q1 gates TXD. With the gate low it
# blocks LIN_TX and R404 holds TXD recessive. AO3400A is G, S, D in SOT-23.
part("Q1","AO3400A",SOT,["TX_EN_LIN","LIN_TX","LIN_TXD"],86,47,0,"G S D","AO3400A")
res(403,"5.1k","TX_EN_LIN",G,86,44.2)
res(404,"2.2k","LIN_TXD","LIN_HOLD",86,49.8)
shunt(4,"LIN_BIAS","LIN",84.5,67)
part("D9","BAV70",SOT,[veh,"","LIN_D"],87.5,54,
     0,"A NC K","BAV70")
part("R406","1k","Resistor_SMD:R_2512_6332Metric",["LIN_D","LIN_BIAS"],
     88.1,61,-90,mpn="1k 1% 2W 2512")
# Hold TXD recessive while a 3V3 fault pulls EN low in receive mode.
part("U20","TPS3808G01","Package_TO_SOT_SMD:SOT-23-6",
     ["LIN_EN",G,"LIN_WAKE","","LOGIC_SENSE",V],83.4,34.4,0,
     "RESET_N GND MR_N CT SENSE VDD","TPS3808G01DBVR-TP")
# 62k keeps the highest U20 release point below that same 3.168 V floor.
res(45,"62k",V,"LOGIC_SENSE",87.55,32.85)
res(46,"10k","LOGIC_SENSE",G,87.55,34.35)
cap(29,V,G,83.5,31.85)
res(47,"10k",V,"LIN_EN",79.7,33.1)
res(48,"33",V,"LIN_CHARGE",87.0,38)
part("D13","B5819W","Diode_SMD:D_SOD-123",["LIN_HOLD","LIN_CHARGE"],
     86,40.15,0,"K A","B5819W SL")
cap(30,"LIN_HOLD",G,82.45,42.4,0,"10uF",C8)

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
