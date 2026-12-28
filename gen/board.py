"""Place Rev I and lock CAN, clock, storage, power and USB traces before routing remaining signals."""
import os
import uuid
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as k
from design import ROOT, PARTS, NAME, BOARD_W as W, BOARD_H as H
import planes, logo, usb_f, sd_f
from design import CAN_X, CAN_Y, FD_XY, PWR_X, LIN_X, USB_X

MM=k.FromMM
P=lambda x,y:k.VECTOR2I(MM(x),MM(y))
def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "bus-logger/"+key))

B=k.BOARD()
B.SetCopperLayerCount(4)
B.GetTitleBlock().SetTitle("Two CAN FD + Classical CAN + LIN  /  bidirectional logger")
B.GetTitleBlock().SetRevision("I")
FPDIR=Path(os.environ['KICAD10_FOOTPRINT_DIR'])
project=ROOT/(NAME+".kicad_pro")
keep=project.read_text()
netlist=ROOT/".build/netlist.xml"
lookup={}
if netlist.exists():
    for node in ET.parse(netlist).getroot().findall("nets/net"):
        for pin in node.findall("node"):
            lookup[(pin.attrib["ref"],pin.attrib["pin"])]=node.attrib["name"]
nets={v for part in PARTS for v in part["pins"].values() if v} | set(lookup.values())
NETS={}
for n in sorted(nets):
    obj=k.NETINFO_ITEM(B,n)
    B.Add(obj)
    NETS[n]=obj
FPS={}
for part in PARTS:
    ref=part["ref"]
    lib,name=part["footprint"].split(":")
    fp=k.FootprintLoad(str((ROOT if lib=="LoggerEdge" else FPDIR)/(lib+".pretty")),name)
    if not fp: raise RuntimeError(part["footprint"])
    fp.SetReference(ref)
    fp.SetValue(part["value"])
    fp.SetFPID(k.LIB_ID(lib,name))
    fp.SetPosition(P(part["x"],part["y"]))
    fp.SetOrientationDegrees(part["rotation"])
    fp.SetPath(k.KIID_PATH("/"+uid("sheet")+"/"+uid("symbol/"+ref)))
    B.Add(fp)
    fp.SetField("MPN",part["mpn"])
    fp.GetField("MPN").SetVisible(False)
    fp.Reference().SetLayer(k.F_Fab)
    fp.Reference().SetTextSize(P(.8,.8))
    fp.Reference().SetTextThickness(MM(.12))
    fp.Value().SetVisible(False)
    fp.SetExcludedFromBOM(False)
    fp.SetDNP(part["dnp"])
    pads=set()
    for p in fp.Pads():
        num=p.GetNumber()
        if not num:continue
        pads.add(num)
        n=part["pins"][num]
        if lookup and n and lookup[(ref,num)]!=n:
            raise ValueError((ref,num,n,lookup[(ref,num)]))
        n=n or lookup.get((ref,num))
        if n:p.SetNet(NETS[n])
    if pads!=set(part["pins"]):raise ValueError((ref,pads,part["pins"]))
    FPS[ref]=fp

def line(x1,y1,x2,y2,layer=k.Edge_Cuts,width=.05):
    l=k.PCB_SHAPE()
    l.SetShape(k.SHAPE_T_SEGMENT)
    l.SetStart(P(x1,y1))
    l.SetEnd(P(x2,y2))
    l.SetLayer(layer)
    l.SetWidth(MM(width))
    B.Add(l)

outline=[(2,0),(W-2,0),(W,2),(W,H-2),(W-2,H),(2,H),(0,H-2),(0,2)]
for a,b in zip(outline,outline[1:]+outline[:1]):line(*a,*b)
for i,(x,y) in enumerate([(4,4),(W-4,4),(W-4,H-4),(4,H-4)],1):
    f=k.FootprintLoad(str(FPDIR/'MountingHole.pretty'),'MountingHole_3.2mm_M3')
    f.SetReference(f'H{i}')
    f.SetValue('M3')
    f.SetPosition(P(x,y))
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    f.SetBoardOnly(True)
    f.SetExcludedFromBOM(True)
    f.SetExcludedFromPosFiles(True)
    B.Add(f)

def text(label,x,y,size=1,back=False):
    t=k.PCB_TEXT(B)
    t.SetText(label)
    t.SetPosition(P(x,y))
    t.SetLayer(k.B_SilkS if back else k.F_SilkS)
    t.SetMirrored(back)
    t.SetTextSize(P(size,size))
    t.SetTextThickness(MM(max(.13,size*.16)))
    B.Add(t)

logo.place(B,70.9,35.8)
text('PWR',17,5.1,.85)
text('TX LOCK',29.5,26.5,.80)
for i,s in enumerate(("G","IN","5V","3V3")): text(s,11+3.7*i,26.6,.8)
text("2x FD   CAN   LIN     I",23,3,1.25,True)
text("ONLY J1 RETURNS POWER",32,12,1,True)
text("NC = LEAVE EMPTY",32,15,1,True)
text("REV I",21.5,66,.95)
text("EXTERNAL TERMINATION ONLY",48.5,19.0,.9,True)
text("BIAS",85.75,70,.8)
for x,label,pins in [(PWR_X,"12V",["+", "NC", "NC", "-"]),
                     *((cx+1,("CAN 2" if i==2 else f"FD {i}"),["L","H","NC"]) for i,cx in enumerate(CAN_X,1)),
                     (LIN_X,"LIN",["LIN","NC"])]:
    text(label,x+2.1 if len(pins)==3 else x+1.9 if len(pins)==2 else x,67.4 if len(pins)!=2 else 66.9,.86)
    text("2 CLASSIC" if label=="CAN 2" else label,x,77,1.15,True)
    for idx,name in enumerate(pins):
        px=x+3.5*(idx-(len(pins)-1)/2)
        text(name,px,69.73,.8)
        text(name,px,70,.95,True)
for layer,net in [(k.In1_Cu,'GND'),(k.In2_Cu,'V3V3')]:
    z=k.ZONE(B)
    z.SetLayer(layer)
    z.SetNet(NETS[net])
    z.SetZoneName(net+' inner plane')
    z.SetLocalClearance(MM(.25))
    z.SetThermalReliefGap(MM(.25))
    z.SetThermalReliefSpokeWidth(MM(.35))
    z.SetPadConnection(k.ZONE_CONNECTION_FULL)
    poly=z.Outline()
    poly.NewOutline()
    for x,y in usb_f.plane_outline(W,H,1):poly.Append(MM(x),MM(y))
    B.Add(z)

def track(net,a,b,width=.25,layer=k.F_Cu,locked=False):
    if a==b:return
    obj=k.PCB_TRACK(B)
    obj.SetStart(a)
    obj.SetEnd(b)
    obj.SetWidth(MM(width))
    obj.SetLayer(layer)
    obj.SetNet(NETS[net])
    obj.SetLocked(locked)
    B.Add(obj)

def pad(ref,num):
    return next(p for p in FPS[ref].Pads() if p.GetNumber()==str(num))

def join(r1,n1,r2,n2,points=(),width=.20):
    a,b=pad(r1,n1),pad(r2,n2)
    assert a.GetNetname()==b.GetNetname(), (r1,n1,r2,n2)
    pts=[a.GetPosition()]+[P(*pt) for pt in points]+[b.GetPosition()]
    for p,q in zip(pts,pts[1:]):track(a.GetNetname(),p,q,width,locked=True)

def escape(ref,number,x,y):
    src=pad(ref,number)
    net=src.GetNetname()
    via=k.PCB_VIA(B)
    via.SetPosition(P(x,y))
    via.SetWidth(MM(.5 if ref=="U4" else .6))
    via.SetDrill(MM(.2 if ref=="U4" else .3))
    via.SetViaType(k.VIATYPE_THROUGH)
    via.SetLayerPair(k.F_Cu,k.B_Cu)
    via.SetNet(NETS[net])
    via.SetLocked(True)
    B.Add(via)
    track(net,src.GetPosition(),via.GetPosition(),.20,locked=True)



escape("U3",35,58.06,36.65)
for i,x in enumerate(CAN_X,1):
    y=CAN_Y
    u,d,j=f"U{i+4}",f"D{i+4}",f"J{i+1}"
    def path(*ps):
        return [(x+dx,y+dy) for dx,dy in ps]
    for n,sig in ((1,-1),(2,1)):
        join(d,n,j,n,path((-.75+sig*.95,10.8),(-.75+sig*1.75,11.6)),.30)
    # Unbranched CANL and CANH via the protection array.
    join(u,6,d,1,path((-1.385,2.185),(-2.4,3.2),(-2.4,6.4),(-1.7,7.1)),.30)
    join(u,7,d,2,path((-.115,3.1),(.2,3.415)),.30)
    join(u,3,f"C{i}03",1,width=.4)
    join(u,2,f"C{i}03",2,width=.4)
    join(u,5,f"C{i}01",1,width=.35)
    if i==2:
        continue
    # CMOS oscillator below the controller, all on the top layer with no vias.
    cx,cy=FD_XY[i]
    m=f"U{i+8}"
    def local(*ps):
        return [(cx+dx,cy+dy) for dx,dy in ps]
    join(f"Y{i}",3,f"R{i}05",1,width=.22)
    join(m,6,f"R{i}05",2,local((2.54,3.75),(3.815,5.025)),.22)
    join(f"C{i}05",1,f"Y{i}",4,width=.35)
    join(m,14,f"C{i}02",1,width=.35)
escape("U8",5,79.245,61.475)
escape("U8",5,80.095,62.95)
join("U8",7,"C10",1,width=.35)
# Keep only radial pad exits under the two switchers. The raw, protected
# and logic supply runs each leave the modules outboard of the pin row.
def locked(net, points, w):
    for a,b in zip(points,points[1:]):
        track(net,P(*a),P(*b),w,locked=True)

join('J1',1,'F1',1,width=1.0)
join('F1',2,'D2',1,[(10.85,61.65),(17,56.88)],1.0)
join('D2',1,'C12',1,[(17.4,55.5)],.8)
locked("VBAT_FUSED",[(19,55.5),(19.4,55.9),(20.725,55.9)],.40)
locked('VBAT_FUSED',[(17,55.5),(19,55.5)],.8)
join('U13',1,'U13',2,width=.4)
join('U13',15,'U13',16,width=.4)
join('U13',16,'D1',1,width=.65)
join('U13',16,'C14',1,[(19.1,50.1),(18.85,50.35)],.4)
join('C14',1,'D10',1,[(16,50.7),(14.4,49.1)],.8)
locked("VEH_OUT",[(6.6,49.15),(6.6,51.8),(11.7,51.8),(14.4,49.1)],.8)
locked("VIN_PROTECTED",[(4.12,16.15),(8.3,16.15)],1)
locked("VIN_PROTECTED",[(5,26.475),(7,26.475),(8.3,25.175),(8.3,16.15),(8.3,11.475),(5,11.475)],.9)
locked("VIN_PROTECTED",[(8.3,25.175),(8.3,43.45),(6.6,45.15)],1)
join('R29',2,'R30',1,width=.35)
for y in (23,10):
    locked("VIN_PROTECTED",[(8.3,y+1.475),(9.775,y),(13,y)],.85)
join('U1',3,'C2',1,[(21,23.0),(22.075,21.925)],.55)
locked("V5",[(21,23),(21.6,23.6),(21.6,25.9),(19.3,28.2),(18.4,28.2)],.55)
# Two direct, short returns to the isolated control reference pad.
for pin in (6,8):
    pt=pad("U13",pin).GetPosition()
    track("EF_RTN",pt,k.VECTOR2I(pt.x,MM(54.15)),.30,locked=True)
# Locked supply bypasses, short RC nodes on each side of the watchdog.
join("R31",2,"R32",1)
join("U16",5,"R32",1)
join("U16",6,"C23",1,width=.30)
join("U20",6,"C29",1,width=.30)
join("U21",3,"C31",1,width=.30)
join("U17",14,"C24",1,width=.30)
join("U18",16,"C25",1,width=.30)
join("U19",5,"C27",1,[(43.625,35.9)],.25)
join("U18",15,"C26",1,width=.22)
join("U18",14,"C26",2,width=.22)
join("U18",6,"C28",2,width=.22)
join("U18",7,"C28",1,width=.22)
usb_f.lock(globals())
sd_f.lock(globals())

planes.connect(B,FPS,NETS,track,skip={("U18","14"),("U18","6"),("U19","5"),("C5","1"),("U3","41"),("U3","2")})
B.BuildConnectivity()
k.ZONE_FILLER(B).Fill(B.Zones())
k.SaveBoard(str(ROOT/(NAME+".kicad_pcb")),B)
project.write_text(keep)
