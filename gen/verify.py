"""Check the saved board and an independently specified wiring contract."""
from collections import defaultdict
import csv
from pathlib import Path
import json
import pcbnew as k
import planes, logo
from design import ROOT, NAME, PARTS

pcb = k.LoadBoard(str(ROOT/(NAME+".kicad_pcb")))
parts = {f.GetReference(): f for f in pcb.GetFootprints()}
manifest = {p["ref"]: p for p in PARTS}
if not __debug__:
    raise RuntimeError("Run with assertions enabled")
assert json.loads((ROOT/"design.json").read_text())["parts"] == PARTS
assert pcb.GetCopperLayerCount() == 4
assert set(parts) == set(manifest) | {"H1","H2","H3","H4","LOGO1"}
logo.verify(pcb)
assert len(PARTS) == 127
pins = {}
for ref, f in parts.items():
    for p in f.Pads():
        if p.GetNumber():
            name = p.GetNetname()
            name = "" if name.startswith("unconnected-(") else name
            pin = (ref,p.GetNumber())
            assert pins.setdefault(pin,name) == name, pin
            assert manifest[ref]["pins"][pin[1]] == name, pin
assert len(pins) == 417


def check(ref, *nets, start=1):
    for n, expected in enumerate(nets,start):
        assert pins[ref,str(n)] == expected, (ref,n,expected,pins[ref,str(n)])


g, v, vin = "GND","V3V3","VIN_PROTECTED"
check("J1","VBAT_IN","","",g)
check("F1","VBAT_IN","VBAT_FUSED")
check("D1",vin,g)
check("D10",vin,g)
check("D2","VBAT_FUSED",g)
check("U13","VBAT_FUSED","VBAT_FUSED","EF_UV","","EF_OV","EF_RTN","","EF_RTN",
      g,"","EF_ILIM","EF_DVDT","","",vin,vin,"EF_RTN")
assert len([p for p in parts["U13"].Pads() if p.GetNumber()=="17" and p.GetAttribute()==k.PAD_ATTRIB_PTH]) == 15
assert any(z.GetLayer()==k.B_Cu and z.GetNetname()=="EF_RTN"
           and z.GetFilledPolysList(k.B_Cu).OutlineCount()==1 for z in pcb.Zones())
for layer in (k.F_Cu,k.B_Cu):
    assert any(z.GetLayer()==layer and z.GetNetname()==g and
               z.GetFilledPolysList(layer).OutlineCount()>0 for z in pcb.Zones())
# Keep clear of module bodies on either face, except the direct pad exits.
for t in pcb.GetTracks():
    for box, allowed in [((9.79,7.85,11.5,9.0),{vin,v}), ((9.74,18.05,11.6,7.55),{vin,"V5"})]:
        if planes.recthit(planes.mmxy(t.GetStart()),planes.mmxy(t.GetEnd()),box,0):
            assert t.GetLayer()==k.F_Cu and t.IsLocked() and not isinstance(t,k.PCB_VIA)
            assert t.GetNetname() in allowed and k.ToMM(t.GetLength()) < 4
check("U3","B_MISO_CPU","B_MOSI","B_SCK","A_MOSI","",start=7)
check("U3","IRQ1_N","CS1_N","CS3_N",start=23)
# 1U-N16R16VA changes the IO voltage of GPIO47 and GPIO48 to 1.8 V.
module = "ESPS3-32E-N16R8"
assert parts["U3"].GetValue() == parts["U3"].GetField("MPN").GetText() == module
assert manifest["U3"]["mpn"] == module
check("U3","A_SCK","A_MISO","TWAI_TX","TWAI_RX","IRQ3_N",start=31)
check("R23","B_MISO_CPU","B_MISO")
check("R24","SD_CLK_SRC","SD_CLK")
assert parts["R23"].GetValue()=="220" and parts["R24"].GetValue()=="33"
check("U3",g,v,"EN","LIN_EN")
check("U3",g,g,start=40)
check("R25","JTAG_SEL",v)
check("R5","CC1","USB_GND")
check("R6","CC2","USB_GND")
check("R7","UD_P","DP_PORT")
check("R8","UD_M","DM_PORT")
assert all(parts[f"R{i}"].GetValue()=="24" for i in range(7,11))
check("R17","LIN_RX",v)
check("R18","LIN_EN",g)
assert all(parts[f"R{i}"].GetValue()=="5.1k" for i in (5,6,17,18))
check("U1",vin,g,"V5")
check("U2",vin,g,v)
check("U3","USB_DM","USB_DP",start=13)
check("U3","SD_D0","SD_CLK_SRC","SD_CMD","TX_EN1","TX_EN2","TX_EN3",start=17)
check("U3","TX_EN_LIN","LIN_TX",start=38)
check("U3","LIN_RX",start=6)
check("J7","SD_D2","SD_D3","SD_CMD",v,"SD_CLK",g,"SD_D0","SD_D1","SD_DETECT",g)
check("J5","LIN","")
check("U8","LIN_RX","LIN_EN","","LIN_TXD",g,"LIN",vin,"")
check("D8","LIN","",g)
# Each USB data line uses two channels of the array.
check("U4","DP_PORT","USB_GND","DM_PORT","DM_PORT","USB_VBUS","DP_PORT")
check("U14","USB_VBUS","USB_GND","USB_3V3","USB_3V3","USB_3V3","UD_M","UD_P","USB_GND",g,"DD_P","DD_M",v,v,v,g,v)
for i in range(16,20): assert parts[f"C{i}"].GetValue()=="1uF"
# USB supply. VBUS only reaches the logger through Q5, the transformer in U15
# and D11, whose cathode is on the vehicle rail. AO3401A in SOT-23 is G-S-D.
check("Q5","USB_GATE","USB_VBUS","USB_SW")
check("C21","USB_GATE","USB_VBUS")
check("R26","USB_GND","USB_GATE")
check("C20","USB_SW","USB_GND")
assert {n: p for (ref,n),p in pins.items() if ref=="U15"} == {"1":"USB_SW","2":"USB_GND","4":g,"6":"VUSB_ISO"}
check("C22","VUSB_ISO",g)
check("R27","VUSB_ISO",g)
check("R28","VUSB_ISO",g)
check("D11",vin,"VUSB_ISO")
assert [manifest[r]["mpn"] for r in ("Q5","U15","D11")] == ["AO3401A","B0509S-3WR2","B5819W SL"]
assert [parts[r].GetValue() for r in ("C20","C21","C22","R26","R27","R28")] == ["10uF","1uF","10uF","10k","1k","1k"]
check("R9","DD_P","USB_DP")
check("R10","DD_M","USB_DM")
# LIN transmit gate: gate, source, drain.
check("Q1","TX_EN_LIN","LIN_TX","LIN_TXD")
check("R403","TX_EN_LIN",g)
check("R404","LIN_TXD",v)
assert parts["R403"].GetValue() == "5.1k" and parts["R404"].GetValue() == "10k"
check("D9",vin,"","LIN_D")
check("R406","LIN_D","LIN_BIAS")
check("JP4","LIN_BIAS","LIN")


def own_via(ref, number):
    """A top-side track from this ground pad straight to a ground via."""
    pad = parts[ref].FindPadByNumber(number).GetPosition()
    near = lambda a, b: (a-b).EuclideanNorm() < 1000  # 1 um, the importer rounds to 1 nm.
    ground = [t for t in pcb.GetTracks() if t.GetNetname()==g]
    vias = [t.GetPosition() for t in ground if isinstance(t,k.PCB_VIA)]
    for t in ground:
        if isinstance(t,k.PCB_VIA) or t.GetLayer()!=k.F_Cu:
            continue
        for a,b in ((t.GetStart(),t.GetEnd()),(t.GetEnd(),t.GetStart())):
            if near(a,pad) and any(near(b,v) for v in vias):
                return True
    return False


for i in (1,2,3):
    u=f"U{i+4}"
    lo,hi,silent=f"CAN{i}_L",f"CAN{i}_H",f"SILENT{i}"
    tx,rx = ("TWAI_TX","TWAI_RX") if i==2 else (f"TXCAN{i}",f"RXCAN{i}")
    # One transceiver type on all three ports. The /3 has VIO on pin 5. Pin 8
    # high is silent, and its internal pull is down, so R103-R303 must pull up.
    check(u,tx,g,"V5",rx,v,lo,hi,silent)
    assert len(list(parts[u].Pads()))==8
    assert parts[u].GetField("MPN").GetText()=="TJA1051T/3/1J"
    assert parts[u].GetValue()=="TJA1051T/3"
    assert parts[u].GetFPID().GetLibItemName()=="SOIC-8_3.9x4.9mm_P1.27mm"
    check(f"R{i}03",silent,v)
    check(f"R{i}04",tx,v)
    assert parts[f"R{i}03"].GetValue()=="5.1k" and parts[f"R{i}04"].GetValue()=="10k"
    check(f"C{i}01",v,g)
    check(f"C{i}03","V5",g)
    check(f"C{i}04","V5",g)
    assert parts[f"C{i}01"].GetValue()==parts[f"C{i}03"].GetValue()=="100nF"
    assert own_via(f"C{i}01","2") and own_via(f"C{i}03","2") and own_via(u,"2")
    check(f"J{i+1}",lo,hi,"")
    check(f"D{i+4}",lo,hi,g)
    check(f"Q{i+1}",f"TX_EN{i}",g,silent)
    check(f"R{i}07",f"TX_EN{i}",g)
    assert parts[f"R{i}07"].GetValue()=="5.1k"
    if i==2:
        assert not ({"Y2","U10","C202","C205","C206","R201","R202"} & set(parts))
        assert not ({"CS2_N","IRQ2_N","OSC2_IN","OSC2_OUT","TXCAN2","RXCAN2"} & set(pins.values()))
        continue
    bus={1:"A",3:"B"}[i]
    m=f"U{i+8}"
    check(f"R{i}01",f"CS{i}_N",v)
    check(f"R{i}02",f"IRQ{i}_N",v)
    check(f"C{i}02",v,g)
    check(f"C{i}05",f"OSC{i}_IN",g)
    check(f"C{i}06",f"OSC{i}_OUT",g)
    assert parts[f"C{i}05"].GetValue()==parts[f"C{i}06"].GetValue()=="18pF"
    check(f"Y{i}",f"OSC{i}_IN",g,f"OSC{i}_OUT",g)
    check(m,tx,rx,"",f"IRQ{i}_N",f"OSC{i}_OUT",f"OSC{i}_IN",g,"","",
          bus+"_SCK",bus+"_MOSI",bus+"_MISO",f"CS{i}_N",v)
    assert len(list(parts[m].Pads()))==14 and manifest[m]["mpn"]=="MCP2518FDT-E/SL"
    assert own_via(m,"7") and own_via(f"C{i}02","2")
# Exact membership catches accidental bus sharing, driver bypasses and
# transceiver-only nets accidentally attached to the 5 V logic domain.
for net, expected in {
    "USB_VBUS":{"J6","U4","U14","C16","Q5","C21"}, "USB_SW":{"Q5","C20","U15"},
    "USB_GATE":{"Q5","C21","R26"}, "VUSB_ISO":{"U15","C22","R27","R28","D11"},
    "TWAI_TX":{"U3","R204","U6"}, "LIN_TX":{"U3","Q1"}, "LIN_TXD":{"Q1","R404","U8"},
    "TWAI_RX":{"U6","U3"}, "TX_EN_LIN":{"U3","Q1","R403"},
    **{f"SILENT{i}":{f"Q{i+1}",f"U{i+4}",f"R{i}03"} for i in (1,2,3)},
    **{f"{d}CAN{i}":{f"U{i+8}",f"U{i+4}"} | ({f"R{i}04"} if d=="TX" else set())
       for i in (1,3) for d in ("TX","RX")},
    "A_SCK":{"U3","U9"}, "A_MOSI":{"U3","U9"}, "A_MISO":{"U3","U9"},
    "B_SCK":{"U3","U11"}, "B_MOSI":{"U3","U11"},
    "B_MISO":{"U11","R23"}, "B_MISO_CPU":{"R23","U3"},
    **{f"CAN{i}_{hl}":{f"U{i+4}",f"D{i+4}",f"J{i+1}"} for i in (1,2,3) for hl in "LH"},
    **{f"TX_EN{i}":{"U3",f"Q{i+1}",f"R{i}07"} for i in (1,2,3)}
}.items():
    assert {ref for (ref,pin),name in pins.items() if name==net} == expected, net
# Individual CAN and USB trace pairs remain on the top.
pairs = {f"CAN{i}_{p}" for i in (1,2,3) for p in "HL"}
pairs |= {"USB_DM","USB_DP","DM_PORT","DP_PORT"}
pairs |= {f"OSC{i}_{suffix}" for i in (1,3) for suffix in ("IN","OUT")}
seen = set()
for track in pcb.GetTracks():
    if track.GetNetname() in pairs:
        assert track.GetLayer()==k.F_Cu and not isinstance(track,k.PCB_VIA)
        seen.add(track.GetNetname())
    if not isinstance(track,k.PCB_VIA):
        assert track.GetLayer() in (k.F_Cu,k.B_Cu)
assert seen == pairs
import usb_lengths, sd_f
usb = usb_lengths.check(pcb)
sd = sd_f.check(pcb)
print("USB D+/D− (mm)",usb)
print("SDMMC (mm)",sd)

# A Phoenix MC 1,5 body extends 2.45 mm beyond each end pin, the fitted KEFA part 2.25 mm.
# The gaps are for the wider one, since the pads accept both.
clearances = []
last = None
for i,n in enumerate((4,3,3,3,2),1):
    j=parts[f"J{i}"]
    assert j.GetOrientationDegrees()==0
    x = [k.ToMM(j.FindPadByNumber(str(m)).GetX()) for m in range(1,n+1)]
    assert all(abs(b-a-3.50)<1e-5 for a,b in zip(x,x[1:]))
    if last is not None:
        clearances.append(round(x[0]-last-4.90,2))
    last = x[-1]
assert min(clearances) >= 1.5
rows=defaultdict(list)
for p in PARTS:
    rows[(p["mpn"],p["value"] if not p["ref"].startswith("J") else "",
          p["footprint"], "copper" if p["ref"].startswith("TP") else "DNP" if p["dnp"] else "fit")].append(p["ref"])
with (ROOT/"review/bom.csv").open("w",newline="") as file:
    writer=csv.writer(file,lineterminator="\n")
    writer.writerow(["Manufacturer part or specification","Value","Footprint","Fit","Quantity","References"])
    for row, refs in sorted(rows.items()):
        writer.writerow([*row,len(refs)," ".join(refs)])
    for plug, refs in (("KF2EDGKD-3.5-4P","J1"),("KF2EDGKD-3.5-3P","J2 J3 J4"),("KF2EDGKD-3.5-2P","J5")):
        writer.writerow([plug,"KEFA push-in spring plug","removable cable plug","harness",len(refs.split()),refs])
print("Verified 127 components, 417 pins, one-way isolated USB supply, two independent SPI buses, native TWAI, silent-by-default CAN, gated LIN, bypass returns and CAN/USB layers.")
print("Header body gaps (mm)",clearances)
