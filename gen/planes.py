"""Collision-screened short escapes from SMT supply pads to inner planes.
Every candidate is still checked by KiCad's native DRC after zone refill.
"""
import math
import pcbnew as k
from design import BOARD_W,BOARD_H
MM=k.FromMM

def mmxy(v):return k.ToMM(v.x),k.ToMM(v.y)
def dseg(p,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];n=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/n)) if n else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def sd(a,b,c,d):
    if cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0:return 0
    return min(dseg(a,c,d),dseg(b,c,d),dseg(c,a,b),dseg(d,a,b))
def recthit(a,b,box,margin):
    x,y,w,h=box;x-=margin;y-=margin;w+=2*margin;h+=2*margin
    if x<=a[0]<=x+w and y<=a[1]<=y+h:return True
    if x<=b[0]<=x+w and y<=b[1]<=y+h:return True
    corners=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
    return any(sd(a,b,c,d)<1e-7 for c,d in zip(corners,corners[1:]+corners[:1]))

def connect(B,FPS,NETS,track,skip=()):
    pads=[]
    for f in FPS.values():
        for p in f.Pads():
            bb=p.GetBoundingBox();pads.append((p,tuple(k.ToMM(x) for x in (bb.GetX(),bb.GetY(),bb.GetWidth(),bb.GetHeight()))))
    # Include mechanical holes; these are not electrical plane connections.
    for f in B.GetFootprints():
        if f.GetReference() in FPS:continue
        for p in f.Pads():
            bb=p.GetBoundingBox();pads.append((p,tuple(k.ToMM(x) for x in (bb.GetX(),bb.GetY(),bb.GetWidth(),bb.GetHeight()))))
    obstacles=[(t.GetNetname(),mmxy(t.GetStart()),mmxy(t.GetEnd()),t.GetLayer()) for t in B.GetTracks() if not isinstance(t,k.PCB_VIA)];seen=set();missing=[]
    vias={(mmxy(t.GetPosition()),t.GetNetname()) for t in B.GetTracks() if isinstance(t,k.PCB_VIA)}
    for ref,f in FPS.items():
        # A reference reserves all plane pads, a (reference, number) only one.
        if ref in skip:continue
        plated={p.GetNumber() for p in f.Pads() if p.GetAttribute()==k.PAD_ATTRIB_PTH}
        for p in f.Pads():
            net=p.GetNetname()
            if (ref,p.GetNumber()) in skip:continue
            if net not in ['GND','V3V3'] or not p.GetNumber() or p.GetNumber() in plated:continue
            pos=mmxy(p.GetPosition());key=(*pos,net)
            if key in seen:continue
            # Already escaped by hand in board.py: a same-net track from this pad
            # straight to a via. A pad whose locked track goes elsewhere (the LDO
            # output) still needs its own escape.
            if any(onet==net and pos in (oa,ob) and ((ob if oa==pos else oa),net) in vias for onet,oa,ob,_ in obstacles):continue
            seen.add(key);origin=mmxy(f.GetPosition());ang=math.atan2(pos[1]-origin[1],pos[0]-origin[0]);best=None
            layer=k.B_Cu if p.IsOnLayer(k.B_Cu) else k.F_Cu
            for dist in [.85,1.0,1.2,1.5,1.8,2.2,2.8,3.5,4.5]:
                for a in [0,math.pi,math.pi/2,-math.pi/2]+[ang+math.radians(da) for da in [0,45,-45,90,-90,135,-135,180]]:
                    a=a;v=(round(pos[0]+dist*math.cos(a),3),round(pos[1]+dist*math.sin(a),3))
                    if not (.65<=v[0]<=BOARD_W-1.4 and .65<=v[1]<=BOARD_H-1.4):continue
                    if 27.65<v[0]<42.92 and 0<v[1]<16.6:continue
                    blocked=False
                    for q,box in pads:
                        if (min(pos[0],v[0])>box[0]+box[2]+1 or max(pos[0],v[0])<box[0]-1 or
                            min(pos[1],v[1])>box[1]+box[3]+1 or max(pos[1],v[1])<box[1]-1):continue
                        # A via cannot sit in any exposed component land, even
                        # on its own net. Thermal vias belong to the library.
                        margin=.72 if q.GetNetname() in ['VIN_PROTECTED','VBAT_IN','VBAT_FUSED'] else .52
                        if recthit(v,v,box,margin):blocked=True;break
                        if q.GetNetname()!=net and q.IsOnLayer(layer) and recthit(pos,v,box,margin-(.215 if ref in ('U5','U6','U7','J6') else .19)):blocked=True;break
                    if blocked:continue
                    for onet,oa,ob,olayer in obstacles:
                        # 0.6 mm vias: 0.62 apart on one net; another net also needs the 0.2 mm clearance.
                        if math.dist(v,ob)<(.62 if onet==net else .86):blocked=True;break
                        if onet==net:continue
                        # a locked 1 mm 12 V run needs 0.5 + 0.3 + 0.4 mm from a via's centre.
                        if dseg(v,oa,ob)<(1.25 if onet in ('VIN_PROTECTED','VBAT_IN','VBAT_FUSED') else .7) or (olayer==layer and sd(pos,v,oa,ob)<.46):blocked=True;break
                    if blocked:continue
                    best=v;break
                if best:break
            if best is None:missing.append(ref+'.'+p.GetNumber());continue
            xy=k.VECTOR2I(MM(best[0]),MM(best[1]));v=k.PCB_VIA(B);v.SetPosition(xy);v.SetWidth(MM(.6));v.SetDrill(MM(.3));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetNet(NETS[net]);v.SetLocked(True);B.Add(v)
            track(net,p.GetPosition(),xy,.2 if ref in ('U5','U6','U7','J6') else .25,layer,True);obstacles.append((net,pos,best,layer))
    print('Plane escapes:',len(obstacles),'unescaped:',','.join(missing))
