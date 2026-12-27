"""Place Rev E and lock the CAN and USB traces before routing remaining signals."""
import os
import uuid
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as k
from design import ROOT, PARTS, NAME, BOARD_W as W, BOARD_H as H
import planes, logo
from design import CAN_X, CAN_Y, FD_XY, PWR_X, LIN_X, USB_X

MM=k.FromMM
P=lambda x,y:k.VECTOR2I(MM(x),MM(y))
def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "bus-logger/"+key))

B=k.BOARD()
B.SetCopperLayerCount(4)
B.GetTitleBlock().SetTitle("Two CAN FD + Classical CAN + LIN  /  bidirectional logger")
B.GetTitleBlock().SetRevision("E")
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

logo.place(B,72,23)
for label,x,y in [('BOOT',80,10.9),('RESET',71,10.9),('PWR',17,5.1),('LOG',73,16.5),
                   ('SD',33.6,23.3),('USB',57,2.2)]:
    text(label,x,y,.85)
for i,s in enumerate(("G","IN","5V","3V3")): text(s,28+3.7*i,24.75,.8)
text("2x FD   +   CAN",80,13.4,1.05)
text("LIN   /   REV E",84,17,1)
text("2x FD   CAN   LIN     E",23,3,1.25,True)
text("OPEN JP1-4 FOR MONITORING",32,12,1,True)
text("JP1-3   120R      JP4   BIAS",32,15,1,True)
for cx in CAN_X:
    text("120R",cx-5.95,54.1,.8)
text("BIAS",85.75,54,.8)
for x,label,pins in [(PWR_X,"12V",["+", "NC", "NC", "-"]),
                     *((cx+1,("CAN 2" if i==2 else f"FD {i}"),"LHG") for i,cx in enumerate(CAN_X,1)),
                     (LIN_X,"LIN",["LIN","G"])]:
    text(label,x+2.1 if len(pins)==3 else x+1.9 if len(pins)==2 else x,51.4 if len(pins)!=2 else 50.9,.86)
    text("2 CLASSIC" if label=="CAN 2" else label,x,61,1.15,True)
    for idx,name in enumerate(pins):
        px=x+3.5*(idx-(len(pins)-1)/2)
        text(name,px,53.73,.8)
        text(name,px,54,.95,True)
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
    for x,y in [(1,1),(W-1,1),(W-1,H-1),(1,H-1)]:poly.Append(MM(x),MM(y))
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


escape("U4",2,USB_X,10.9)
escape("U3",35,58.06,36.65)
for i,x in enumerate(CAN_X,1):
    y=CAN_Y
    u,d,j=f"U{i+4}",f"D{i+4}",f"J{i+1}"
    def path(*ps):
        return [(x+dx,y+dy) for dx,dy in ps]
    # Common termination and transient protection at the three connectors.
    join(f"JP{i}",2,f"R{i}06",1,path((-4.86,5.4475)),.3)
    for n,sig in ((1,-1),(2,1)):
        join(d,n,j,n,path((-.75+sig*.95,10.8),(-.75+sig*1.75,11.6)),.30)
    # SOIC pin 6 is CANL, 7 is CANH. Branch toward the jumper before the pair
    # enters the TVS. All three ports share this copper.
    join(u,6,d,1,path((-1.385,2.185),(-2.4,3.2),(-2.4,6.4),(-1.7,7.1)),.30)
    join(u,7,d,2,path((-.115,3.1),(.2,3.415)),.30)
    track(f"CAN{i}_L",P(x-2.4,y+3.2),P(x-5.5,y+3.2),.30,locked=True)
    track(f"CAN{i}_L",P(x-5.5,y+3.2),pad(f"JP{i}",1).GetPosition(),.30,locked=True)
    track(f"CAN{i}_H",P(x+.2,y+3.415),pad(f"R{i}06",2).GetPosition(),.30,locked=True)
    join(u,3,f"C{i}03",1,width=.4)
    join(u,2,f"C{i}03",2,width=.4)
    join(u,5,f"C{i}01",1,width=.35)
    if i==2:
        continue
    # Crystal below the controller, all on the top layer with no vias.
    cx,cy=FD_XY[i]
    m=f"U{i+8}"
    def local(*ps):
        return [(cx+dx,cy+dy) for dx,dy in ps]
    join(m,5,f"Y{i}",3,local((1.27,4.92)),.2)
    join(m,6,f"Y{i}",1,local((2.54,3.55),(2.92,3.93),(3.75,3.93),(4.1,4.28),(4.1,6.825),(3.625,7.3)),.2)
    join(f"Y{i}",2,f"Y{i}",4,width=.2)
    join(f"C{i}05",1,f"Y{i}",1,local((4.1,6.825),(3.625,7.3)),.2)
    join(f"C{i}06",1,f"Y{i}",3,local((.325,5.1)),.2)
    join(m,14,f"C{i}02",1,width=.35)
# The 5 V feed to C103 walls U5 pin 4 off from its controller on the top layer,
# so the CAN 1 receive line passes under it on the back.
escape("U9",2,34.06,36.0)
escape("U5",4,31.345,41.4)
for a,b in [((34.06,36.0),(34.13,36.6)),((34.13,36.6),(34.13,38.615)),((34.13,38.615),(31.345,41.4))]:
    track("RXCAN1",P(*a),P(*b),.20,k.B_Cu,locked=True)
x=USB_X
join("J6","A7","J6","B7",[(x-.25,6.15),(x+.75,6.15)])
join("J6","A6","J6","B6",[(x+.25,8.54),(x-.75,8.54)])
join("J6","B7","U4",1,[(x+.75,8.54),(x+.95,8.74)])
join("J6","B6","U4",3,[(x-.75,8.54),(x-.95,8.74)])
# Join the paired channels of the array straight across its body.
join("U4",1,"U4",6,width=.25)
join("U4",3,"U4",4,width=.25)
for n,rr,side,mp in [(4,"R9",-1,14),(6,"R10",1,13)]:
    join("U4",n,rr,1)
    join(rr,2,"U3",mp,[(x+side*.95,15.32),(x+side*.635,15.635)])

# Keep only radial pad exits under the two switchers. The raw, protected
# and logic supply runs each leave the modules outboard of the pin row.
def locked(net, points, w):
    for a,b in zip(points,points[1:]):
        track(net,P(*a),P(*b),w,locked=True)

join('J1',1,'F1',1,width=1.0)
join('F1',2,'D2',1,[(10.85,45.65),(17,40.88)],1.0)
join('D2',1,'C12',1,[(17.4,39.5)],.8)
locked("VBAT_FUSED",[(19,39.5),(19.275,39.775),(20.725,39.775)],.40)
locked('VBAT_FUSED',[(17,39.5),(19,39.5)],.8)
join('U13',1,'U13',2,width=.4)
join('U13',15,'U13',16,width=.4)
join('U13',16,'C14',1,[(19.1,34.225),(18.85,34.475)],.4)
join('C14',1,'D10',1,[(16,34.7),(14.4,33.1)],.8)
locked("VIN_PROTECTED",[(4,38.4),(4,37.0),(5.2,35.8),(11.7,35.8),(14.4,33.1)],.8)
locked("VIN_PROTECTED",[(4.12,14.45),(8.3,14.45)],1)
locked("VIN_PROTECTED",[(5,26.475),(7,26.475),(8.3,25.175),(8.3,14.45),(8.3,11.475),(5,11.475)],.9)

locked("VIN_PROTECTED",[(8.3,25.175),(8.3,25.7),(14.4,31.8)],1)
for y in (23,10):
    locked("VIN_PROTECTED",[(8.3,y+1.475),(9.775,y),(13,y)],.85)
join('U1',3,'C2',1,[(21,23.0),(22.075,21.925)],.55)
# Two direct, short returns to the isolated control reference pad.
for pin in (6,8):
    pt=pad("U13",pin).GetPosition()
    track("EF_RTN",pt,k.VECTOR2I(pt.x,MM(38.15)),.30,locked=True)
join("R24",1,"U3",19,width=.22)
join("R23",1,"U3",7,width=.22)
join("U3",2,"C5",1,[(63.14,14.5)],.60)
for x in (62.6,63.68):
    escape("U3",2,x,14.5)
    # These vias are tapped from the central feed, not thin diagonal stubs.
    obj=next(t for t in B.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetEnd()==P(x,14.5))
    obj.SetStart(P(63.14,14.5))
    obj.SetWidth(MM(.50))

planes.connect(B,FPS,NETS,track,skip={("U3","41"),("U3","2"),("Y1","2"),("Y3","2")})
B.BuildConnectivity()
k.ZONE_FILLER(B).Fill(B.Zones())
k.SaveBoard(str(ROOT/(NAME+".kicad_pcb")),B)
project.write_text(keep)
