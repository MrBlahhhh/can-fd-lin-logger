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
assert len(PARTS) == 121
pins = {}
for ref, f in parts.items():
    for p in f.Pads():
        if p.GetNumber():
            name = p.GetNetname()
            name = "" if name.startswith("unconnected-(") else name
            pin = (ref,p.GetNumber())
            assert pins.setdefault(pin,name) == name, pin
            assert manifest[ref]["pins"][pin[1]] == name, pin
assert len(pins) == 411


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
    for box, allowed in [((8.58,6.39,14,7.5),{vin}), ((9.74,17.38,11.6,7.62),{vin,"V5"})]:
        if planes.recthit(planes.mmxy(t.GetStart()),planes.mmxy(t.GetEnd()),box,0):
            assert t.GetLayer()==k.F_Cu and t.IsLocked() and not isinstance(t,k.PCB_VIA)
            assert t.GetNetname() in allowed and k.ToMM(t.GetLength()) < 4
check("U3","B_MISO_CPU","B_MOSI","B_SCK","A_MOSI","",start=7)
check("U3","CS1_N","CS3_N",start=24)
# 1U-N16R16VA changes the IO voltage of GPIO47 and GPIO48 to 1.8 V.
module = "ESP32-S3-WROOM-1U-N16R8"
assert parts["U3"].GetValue() == parts["U3"].GetField("MPN").GetText() == module
assert manifest["U3"]["mpn"] == module
check("U3","A_SCK","A_MISO","TWAI_TX","TWAI_RX","IRQ3_N",start=31)
check("R23","B_MISO_CPU","B_MISO")
check("R24","SD_CLK_SRC","SD_CLK")
assert parts["R23"].GetValue()=="220" and parts["R24"].GetValue()=="33"
check("U3",g,v,"EN","VBUS_MON")
check("U3",g,g,start=40)
check("R7","USB_VBUS","VBUS_MON")
check("R8","VBUS_MON",g)
assert (parts["R7"].GetValue(), parts["R8"].GetValue()) == ("100k", "130k")
# Powered, nominal 3.3 V, no GPIO pulls or leakage. Sweep both 1% tolerances.
for upper in (99,101):
    for lower in (128.7,131.3):
        ratio = lower/(upper+lower)
        assert 4.75*ratio >= .75*3.3 and 5.5*ratio <= 3.3
check("R17","LIN_RX",v)
check("R18","LIN_EN",v)
assert all(parts[f"R{i}"].GetValue()=="5.1k" for i in (5,6,17,18))
check("U1",vin,g,"V5")
check("U2",vin,g,v)
check("U3","USB_DM","USB_DP",start=13)
check("U3","SD_D0","SD_CMD","SD_CLK_SRC","TX_EN1","TX_EN2","TX_EN3",start=17)
check("U3","TX_EN_LIN","LIN_TX",start=38)
check("U3","LIN_RX",start=6)
check("J7","SD_D2","SD_D3","SD_CMD",v,"SD_CLK",g,"SD_D0","SD_D1","SD_DETECT",g)
check("J5","LIN",g)
check("U8","LIN_RX","LIN_EN","","LIN_TXD",g,"LIN",vin,"")
check("D8",g,"LIN")
check("D9",vin,"","LIN_D")
check("R406","LIN_D","LIN_BIAS")
check("JP4","LIN_BIAS","LIN")
for i in range(1,5):
    en = f"TX_EN{i}" if i < 4 else "TX_EN_LIN"
    src = {1:"TXCAN1", 2:"TWAI_TX", 3:"TXCAN3", 4:"LIN_TX"}[i]
    dst = f"TXD{i}" if i < 4 else "LIN_TXD"
    check(f"U{i+8}",en,src,g,dst,v)
    check(f"R{i}03",en,g)
    check(f"R{i}04",dst,v)
    check(f"R{i}05",src,v)
    assert all(parts[f"R{i}0{j}"].GetValue()=="10k" for j in (3,4,5))
    if i == 4:
        break
    u=f"U{i+4}"
    lo,hi=f"CAN{i}_L",f"CAN{i}_H"
    check(f"J{i+1}",lo,hi,g)
    check(f"D{i+4}",lo,hi,g)
    check(f"JP{i}",lo,f"TERM{i}")
    check(f"R{i}06",f"TERM{i}",hi)
    assert parts[f"R{i}06"].GetValue() == "120R"
    if i==2:
        # One native Classical CAN channel. The /3 has VIO on pin 5.
        check("U6","TXD2",g,"V5","TWAI_RX",v,lo,hi,g)
        assert len(list(parts[u].Pads()))==8
        assert parts[u].GetField("MPN").GetText()=="TJA1051T/3/1J"
        assert parts[u].GetValue()=="TJA1051T/3"
        assert parts[u].GetFPID().GetLibItemName()=="SOIC-8_3.9x4.9mm_P1.27mm"
        check("C201",v,g)
        check("C203","V5",g)
        check("C204","V5",g)
        assert parts["C201"].GetValue()==parts["C203"].GetValue()=="100nF"
        assert not ({"Y2","C202","C205","C206","R201","R202"} & set(parts))
        assert not ({"CS2_N","IRQ2_N","OSC2_IN","OSC2_OUT","TXCAN2","RX2"} & set(pins.values()))
        continue
    bus={1:"A",3:"B"}[i]
    check(f"R{i}01",f"CS{i}_N",v)
    check(f"R{i}02",f"IRQ{i}_N",v)
    check(f"Y{i}",f"OSC{i}_IN",g,f"OSC{i}_OUT",g)
    check(u,f"RX{i}","",f"IRQ{i}_N",f"OSC{i}_OUT",f"OSC{i}_IN","",g,"","",g,f"RX{i}",
          "","V5",v,"",lo,hi,g,"",dst,"",bus+"_SCK",bus+"_MOSI",bus+"_MISO",
          f"CS{i}_N",v,"",src)
    assert len(list(parts[u].Pads()))==28 and manifest[u]["mpn"]=="MCP251863T-E/9PX"
    # Confirm a direct, top-side VSS return to each VDD bypass without a via.
    endpoints = set()
    for t in pcb.GetTracks():
        if t.GetNetname()=="GND" and t.GetLayer()==k.F_Cu and not isinstance(t,k.PCB_VIA):
            endpoints.add((tuple(t.GetStart()),tuple(t.GetEnd())))
    at = {tuple(parts[u].FindPadByNumber("7").GetPosition())}
    while True:
        reached = {p for a,b in endpoints if a in at or b in at for p in (a,b)}
        if reached <= at:break
        at |= reached
    assert tuple(parts[f"C{i}02"].FindPadByNumber("2").GetPosition()) in at
# Exact membership catches accidental bus sharing, driver bypasses and
# transceiver-only nets accidentally attached to the 5 V logic domain.
for net, expected in {
    "TWAI_TX":{"U3","R205","U10"}, "TXD2":{"U6","R204","U10"},
    "TWAI_RX":{"U6","U3"}, "TX_EN2":{"U3","U10","R203"},
    "A_SCK":{"U3","U5"}, "A_MOSI":{"U3","U5"}, "A_MISO":{"U3","U5"},
    "B_SCK":{"U3","U7"}, "B_MOSI":{"U3","U7"},
    "B_MISO":{"U7","R23"}, "B_MISO_CPU":{"R23","U3"},
    "CAN2_L":{"U6","D6","J3","JP2"}, "CAN2_H":{"U6","D6","J3","R206"}
}.items():
    assert {ref for (ref,pin),name in pins.items() if name==net} == expected, net
# Individual CAN and USB trace pairs remain on the top, including the shunt branches.
pairs = {f"CAN{i}_{p}" for i in (1,2,3) for p in "HL"}
pairs |= {"USB_DM","USB_DP","DM_PORT","DP_PORT","DM_ESD","DP_ESD"}
pairs |= {f"OSC{i}_{suffix}" for i in (1,3) for suffix in ("IN","OUT")}
seen = set()
for track in pcb.GetTracks():
    if track.GetNetname() in pairs:
        assert track.GetLayer()==k.F_Cu and not isinstance(track,k.PCB_VIA)
        seen.add(track.GetNetname())
    if not isinstance(track,k.PCB_VIA):
        assert track.GetLayer() in (k.F_Cu,k.B_Cu)
assert seen == pairs

# Header body extends 2.45 mm beyond each end pin.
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
    for plug, refs in (("1952283","J1"),("1952270","J2 J3 J4"),("1952267","J5")):
        writer.writerow([plug,"Phoenix Contact FMC","removable cable plug","harness",len(refs.split()),refs])
print("Verified 121 components, 411 pins, two independent SPI buses, native TWAI, four TX gates, bypass returns and CAN/USB layers.")
print("Header body gaps (mm)",clearances)
