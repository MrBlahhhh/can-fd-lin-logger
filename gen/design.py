"""Rev D design source. Coordinate origin is the upper left of the PCB, in mm."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "bus-logger"
CAN_X = (34, 50.5, 67)
CAN_Y = 43.6
PWR_X = 16.1
LIN_X = 79.7
PORT_Y = 56.5
USB_X = 48.535
BOARD_W, BOARD_H = 92, 64
PARTS = []
R = "Resistor_SMD:R_0603_1608Metric"
C = "Capacitor_SMD:C_0603_1608Metric"
C8 = "Capacitor_SMD:C_0805_2012Metric"
SO8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
SOT = "Package_TO_SOT_SMD:SOT-23"
G, V, B, P = "GND", "V3V3", "V5", "VIN_PROTECTED"


def part(ref, value, footprint, pins, x, y, angle=0, names="", mpn="", dnp=False):
    if isinstance(pins, list):
        pins = dict(enumerate(pins, 1))
    if isinstance(names, str):
        names = dict(enumerate(names.split(), 1))
    original = footprint
    if ref in ("J1","J2","J3","J4","J5","J6","U5","U7"):
        footprint = "LoggerEdge:" + footprint.split(":")[1] + ("_NoCenterLand" if ref.startswith("U") else "_Edge")
    PARTS.append(dict(source=original, ref=ref, value=value, footprint=footprint, x=x, y=y, rotation=angle,
                      pins={str(k): v for k, v in pins.items()},
                      names={str(k): v for k, v in names.items()}, mpn=mpn or value,
                      group=group, dnp=dnp))


def res(num, value, a, b, x, y, angle=0):
    part(f"R{num}", value, R, [a, b], x, y, angle, mpn=f"{value} 1% 0603")


def cap(num, a, b, x, y, angle=0, value="100nF", size=C):
    part(f"C{num}", value, size, [a, b], x, y, angle, mpn=value + " " +
         ("C0G" if value == "18pF" else "X7R") + (" 100V" if size.endswith("1210_3225Metric") else
          " 50V" if a == P or "pF" in value or value == "100nF" else " 10V"))


def port(idx, title, center, nets):
    n = len(nets)
    lib = f"Connector_Phoenix_MC:PhoenixContact_MC_1,5_{n}-G-3.5_1x0{n}_P3.50mm_Horizontal"
    part(f"J{idx}", title, lib, nets, center - 1.75*(n-1), PORT_Y,
         names={i: net or "NC" for i,net in enumerate(nets,1)},
         mpn={2:"1844210",3:"1844223",4:"1844236"}[n])


def tx_gate(i,src,dst,en,x,y):
    # An active-high gate per port disconnects the digital driver during reset.
    # The downstream pull-up gives a recessive TXD even with no firmware.
    part(f"U{8+i}","SN74LVC1G126","Package_TO_SOT_SMD:SOT-23-5",
         [en,src,G,dst,V],x,y,0,"OE A GND Y VCC","SN74LVC1G126DBVR")
    cap(i*100+7,V,G,x,y-2.9)
    res(i*100+3,"10k",en,G,x,y+3)
    res(i*100+4,"10k",dst,V,x-.6,y+4.8)
    res(i*100+5,"10k",src,V,x-2,y-5.4,90)


def shunt(i,first,second,x,y):
    part(f"JP{i}", "120R EN" if i<4 else "LIN BIAS",
         "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
         [first,second], x,y,90,"A B","2.54mm 1x02 header (ship open)")


group = "Power"
port(1, "12V INPUT", PWR_X, ["VBAT_IN", "", "", G])
part("F1", "2A T 63V", "Fuse:Fuse_1206_3216Metric", ["VBAT_IN","VBAT_FUSED"],
     10.85, 48, 90, mpn="0468002.NRHF")
raw, rtn = "VBAT_FUSED", "EF_RTN"
part("D2","SMCJ36CA","Diode_SMD:D_SMC",[raw,G],13.6,39.5,180,"AC AC","SMCJ36CA-E3/57T")
part("D1","SS36","Diode_SMD:D_SMC",[P,G],4,41.8,-90,"K A","SS36-E3/57T")
part("D10","SMCJ18A","Diode_SMD:D_SMC",[P,G],11,31.8,180,"K A","SMCJ18A-E3/57T")
part("U13","TPS26600","Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask3x3mm_ThermalVias",
     [raw,raw,"EF_UV","","EF_OV",rtn,"",rtn,G,"","EF_ILIM","EF_DVDT","","",P,P,rtn],
     23,37,90,"IN IN UVLO NC OVP MODE SHDN RTN GND IMON ILIM DVDT NC FLT OUT OUT EP_RTN","TPS26600PWPR")
part("C12","4.7uF","Capacitor_SMD:C_1210_3225Metric",[raw,G],17.4,45.8,-90,mpn="4.7uF X7R 100V")
cap(13,"EF_DVDT",rtn,22.6,31.3,180)
cap(14,P,G,17.9,33.7,90,"470nF","Capacitor_SMD:C_0805_2012Metric")
part("C15","22uF","Capacitor_SMD:CP_Elec_6.3x5.8",[P,G],4.12,17.15,-90,"+ -",
     "22uF 50V 105C SMD Al 6.3x5.8")
res(19,"130k",raw,"EF_UV",20.8,43.1)
res(20,"12k","EF_UV","EF_OV",23.2,45.5)
res(21,"10k","EF_OV",rtn,25.6,43.1)
res(22,"10k","EF_ILIM",rtn,26.2,31.3)
part("U1","TSR 1-2450","Converter_DCDC:Converter_DCDC_TRACO_TSR-1_THT",
     [P,G,B],13,23,0,"IN GND OUT")
part("U2","TSR 2-2433","Converter_DCDC:Converter_DCDC_TRACO_TSR2-xxxx_THT",
     [P,G,V],13,10,90,"IN GND OUT")
for i, (net,y) in enumerate(((B,23),(V,10))):
    cap(1+i*2,P,G,5,y+(2 if not i else 0),90,"4.7uF","Capacitor_SMD:C_1210_3225Metric")
    cap(2+i*2,net,G,24+2*i,y,-90,"22uF","Capacitor_SMD:C_1206_3216Metric")
res(1,"220",V,"LED_POWER",12,3)
part("D3","POWER","LED_SMD:LED_0805_2012Metric",[G,"LED_POWER"],17,3,180,"K A","KT-0805G")
for i, name in enumerate((G,P,B,V)):
    part(f"TP{i+1}",name,"TestPoint:TestPoint_Pad_D1.5mm",[name], 28+3.7*i, 28, mpn="PCB pad")

group = "Core"
gpio = "GND VDD3V3 EN IO4 IO5 IO6 IO7 IO15 IO16 IO17 IO18 IO8 IO19 IO20 IO3 IO46 IO9 IO10 IO11 IO12 IO13 IO14 IO21 IO47 IO48 IO45 IO0 IO35 IO36 IO37 IO38 IO39 IO40 IO41 IO42 RXD0 TXD0 IO2 IO1 GND EP_GND"
core = {1:G,2:V,3:"EN",4:"VBUS_MON",5:"ACT_N",6:"LIN_RX",7:"B_MISO_CPU",8:"B_MOSI",
        9:"B_SCK",10:"A_MOSI",12:"SD_DETECT",13:"USB_DM",14:"USB_DP",
        17:"SD_D0",18:"SD_CMD",19:"SD_CLK_SRC",20:"TX_EN1",21:"TX_EN2",22:"TX_EN3",23:"IRQ1_N",24:"CS1_N",25:"CS3_N",
        27:"BOOT_N",31:"A_SCK",32:"A_MISO",33:"TWAI_TX",34:"TWAI_RX",35:"IRQ3_N",38:"TX_EN_LIN",39:"LIN_TX",40:G,41:G}
part("U3","ESP32-S3-WROOM-1U-N16R8","RF_Module:ESP32-S3-WROOM-1U",
     [core.get(i,"") for i in range(1,42)],56,26.1,-90,gpio)
res(23,"220","B_MISO_CPU","B_MISO",56.79,14,90)
res(24,"33","SD_CLK_SRC","SD_CLK",43.1,24.195,180)
cap(5,V,G,63.14,10.5,90)
cap(6,V,G,65.8,11.5,90,"22uF","Capacitor_SMD:C_1206_3216Metric")
res(2,"10k","EN",V,69,13.5)
cap(7,"EN",G,69,15.5,0,"1uF")
res(3,"10k","BOOT_N",V,40,32)
for i,(net,tag) in enumerate((("EN","RESET"),("BOOT_N","BOOT"))):
    part(f"SW{i+1}",tag,"Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
         [net,G],71+9*i,6,0,"A B","TS-1187A-B-A-B")
res(4,"220",V,"LED_ACT",69,19)
part("D4","LOG","LED_SMD:LED_0805_2012Metric",["ACT_N","LED_ACT"],73,19,180,"K A","KT-0805G")
# Native USB, externally powered only. Sink CC resistors. No VBUS power path.
usb = {a:"USB_VBUS" for a in ("A4","A9","B4","B9")}
usb.update({a:G for a in ("A1","A12","B1","B12","SH")})
usb.update(A5="CC1",B5="CC2",A6="DP_PORT",B6="DP_PORT",A7="DM_PORT",B7="DM_PORT",A8="",B8="")
part("J6","USB-C DATA","Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
     usb,USB_X,3.3,180,names={a:n or "SBU" for a,n in usb.items()},mpn="TYPE-C-31-M-12")
res(5,"5.1k","CC1",G,54,10)
res(6,"5.1k","CC2",G,44.4,10.25,90)
res(7,"100k","USB_VBUS","VBUS_MON",57.5,5)
res(8,"130k","VBUS_MON",G,61.5,5)
part("U4","USBLC6-2SC6","Package_TO_SOT_SMD:SOT-23-6",
     ["DM_PORT",G,"DP_PORT","DP_ESD","USB_VBUS","DM_ESD"],USB_X,10.9,-90,
     "IO1 GND IO2 IO2 VBUS IO1")
res(9,"33","DP_ESD","USB_DP",47.585,14.65,-90)
res(10,"33","DM_ESD","USB_DM",49.485,14.65,-90)
group = "Storage"
sd = {"1":"SD_D2","2":"SD_D3","3":"SD_CMD","4":V,"5":"SD_CLK","6":G,
      "7":"SD_D0","8":"SD_D1","9":"SD_DETECT","10":G,"SH":G}
part("J7","microSD","Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5",
     sd,35.22,9.7,180,"DAT2 DAT3 CMD VDD CLK GND DAT0 DAT1 CD COMMON","DM3AT-SF-PEJM5")
for i,net in enumerate(("SD_D2","SD_D3","SD_CMD","SD_D0","SD_D1","SD_DETECT")):
    res(11+i,"10k",net,V,28+2.25*i,20.9,-90)
cap(8,V,G,44.4,17.5,90)
cap(9,V,G,25.35,15.8,0,"10uF",C8)

for i, x in enumerate(CAN_X,1):
    group = f"CAN {i}"
    a = 100*i
    y = CAN_Y
    lo,hi = f"CAN{i}_L",f"CAN{i}_H"
    port(1+i, "CAN 2 CLASSIC" if i==2 else f"CAN {i} FD", x+1, [lo, hi, G])
    rx, irq, cs, osc1, osc2 = (f"RX{i}",f"IRQ{i}_N",f"CS{i}_N",f"OSC{i}_IN",f"OSC{i}_OUT")
    tx = "TWAI_TX" if i==2 else f"TXCAN{i}"
    txd = f"TXD{i}"
    tx_gate(i,tx,txd,f"TX_EN{i}",x+(5.9 if i==2 else 7.65),y)
    part(f"D{i+4}","PESD2CANFD24V",SOT,[lo,hi,G],x-.75,y+8.0,90,"L H GND","PESD2CANFD24V-T")
    shunt(i,lo,f"TERM{i}",x-7.4,y+8)
    part(f"R{a+6}","120R","Resistor_SMD:R_1206_3216Metric",
         [f"TERM{i}",hi],x-2.5,y+4.55,0,mpn="120R 1% 0.25W 1206")
    if i==2:
        # Classical CAN via the S3 TWAI controller. The /3 variant has
        # a separate logic rail. U10 gates TXD while RXD stays live.
        part("U6","TJA1051T/3",SO8,[txd,G,B,"TWAI_RX",V,lo,hi,G],
             x-.75,y-1.5,-90,"TXD GND VCC RXD VIO CANL CANH S","TJA1051T/3/1J")
        cap(201,V,G,x-5.2,y+1.1,180)
        cap(203,B,G,x-.75,y-6.65)
        cap(204,B,G,x-5.48,y-5.15,180,"10uF",C8)
        continue
    bus = {1:"A",3:"B"}[i]
    # DS20006624B package drawing and table 1-1. VQFN has a different pinout.
    nets = [rx,"",irq,osc2,osc1,"",G,"","",G,rx,"",B,V,"",lo,hi,G,"",txd,"",
            bus+"_SCK",bus+"_MOSI",bus+"_MISO",cs,V,"",tx]
    labels = ("RXCAN CLKO INT_N OSC2 OSC1 NC VSS INT1 INT0_XSTBY GND RXD NC VCC VIO "
              "NC CANL CANH STBY NC TXD NC SCK SDI SDO CS_N VDD NC TXCAN")
    part(f"U{i+4}", "MCP251863", "Package_DFN_QFN:VQFN-28-1EP_5x5mm_P0.5mm_EP3.25x3.25mm",nets,
         x,y,-90,labels,"MCP251863T-E/9PX")
    cap(a+1,V,G,x-4.8,y+2.4,180)
    cap(a+2,V,G,x+4.2,y-1.325,90)
    cap(a+3,B,G,x-4.8,y+.25,180)
    cap(a+4,B,G,x-5.1,y-2.25,180,"10uF",C8)
    part(f"Y{i}","40MHz","Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
         [osc1,G,osc2,G],x-.25,y-5.55,0,"X1 GND X2 GND","ABM8G-40.000MHZ-18-D2Y-T")
    cap(a+5,osc1,G,x-3.55,y-5.55,90,"18pF")
    cap(a+6,osc2,G,x+3.35,y-5.55,-90,"18pF")
    res(a+1,"10k",cs,V,x+4,y+2.9,90)
    res(a+2,"10k",irq,V,x-5.7,y-5.65,90)
group = "LIN"
port(5,"LIN",LIN_X,["LIN",G])
part("U8","TLIN1029A-Q1",SO8,["LIN_RX","LIN_EN","","LIN_TXD",G,"LIN",P,""],
     82,43,-90,"RXD EN NC TXD GND LIN VSUP NC","TLIN1029ADRQ1")
res(17,"5.1k","LIN_RX",V,83.5,37.5)
res(18,"5.1k","LIN_EN",V,79,37.5)
cap(10,P,G,78,45.5,90)
cap(11,"LIN",G,81,49,180,"220pF")
part("D8","LIN TVS","Diode_SMD:D_SOD-323",[G,"LIN"],77.8,51.7,180,
     "GND LIN","PESD1LIN,115")
tx_gate(4,"LIN_TX","LIN_TXD","TX_EN_LIN",80,30)
shunt(4,"LIN_BIAS","LIN",84.5,51)
part("D9","BAS21","Package_TO_SOT_SMD:SOT-23",[P,"","LIN_D"],87.5,38,
     0,"A NC K","BAS21,215")
part("R406","1k","Resistor_SMD:R_2010_5025Metric",["LIN_D","LIN_BIAS"],
     87.5,45,-90,mpn="1k 1% 0.5W 2010")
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
