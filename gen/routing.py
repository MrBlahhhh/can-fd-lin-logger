#!/usr/bin/env python3
"""Export/import routing through Freerouting.
Inner planes stay planes; signal routing stays on F/B. Import restores the
session's via drills explicitly (the KiCad 10 import regression).
"""
import os, random, re, sys
import pcbnew as k
from design import ROOT,NAME,BOARD_W,BOARD_H
import usb_f
import wx
wx.DisableAsserts()

def outer_copper(board):
    # Add these after DSN routing: the router must not treat copper floods as obstacles.
    nets = board.GetNetsByName()
    for layer, net, bounds, gap in [
        (k.B_Cu,"EF_RTN",(17.5,30,29,45.0),.35),
        (k.F_Cu,"GND",(1,1,BOARD_W-1,BOARD_H-1),.45),
        (k.B_Cu,"GND",(1,1,BOARD_W-1,BOARD_H-1),.45)]:
        z = k.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(nets[net])
        z.SetZoneName(net+" heat spreader")
        z.SetAssignedPriority(2 if net=="EF_RTN" else 1)
        z.SetLocalClearance(k.FromMM(gap))
        z.SetMinThickness(k.FromMM(.32))
        z.SetPadConnection(k.ZONE_CONNECTION_FULL)
        x,y,r,b = bounds
        poly=z.Outline()
        poly.NewOutline()
        for u,v in (usb_f.plane_outline(BOARD_W,BOARD_H,1) if net=="GND" else ((x,y),(r,y),(r,b),(x,b))):
            poly.Append(k.FromMM(u),k.FromMM(v))
        board.Add(z)

def shuffle_nets(dsn,seed):
    """Reorder the (net ...) entries of the DSN network section; nothing else changes."""
    start=dsn.index('(network')
    blocks=[];i=dsn.index('(net ',start)
    while True:
        depth=0;j=i
        while True:
            if dsn[j]=='(':depth+=1
            elif dsn[j]==')':
                depth-=1
                if depth==0:break
            j+=1
        blocks.append((i,j+1))
        nxt=dsn.find('(',j+1)
        if nxt<0 or not dsn.startswith('(net ',nxt):break
        i=nxt
    texts=[dsn[a:b] for a,b in blocks]
    random.Random(seed).shuffle(texts)
    head,tail=dsn[:blocks[0][0]],dsn[blocks[-1][1]:]
    gaps=[dsn[blocks[n][1]:blocks[n+1][0]] for n in range(len(blocks)-1)]
    return head+''.join(t+g for t,g in zip(texts,gaps+['']))+tail

path=ROOT/(NAME+'.kicad_pcb');B=k.LoadBoard(str(path));pro=ROOT/(NAME+'.kicad_pro');keep=pro.read_text()
HAND_ROUTED={"USB_DP","USB_DM","DM_PORT","DP_PORT","UD_P","UD_M","DD_P","DD_M","SD_CLK_SRC","SD_CLK","SD_CMD","SD_D0",
             "USB_SW","USB_GATE","VUSB_ISO"}
def drop(uuids):
    """Delete the board file's segments, arcs and vias with these uuids, by text."""
    uuids=set(uuids)
    if not uuids:return 0
    text=path.read_text();out=[];i=0;n=0
    for m in re.finditer(r'\n\t\((segment|arc|via)\b',text):
        if m.start()<i:continue
        depth=0;j=m.start()+1
        while True:
            ch=text[j]
            if ch=='(':depth+=1
            elif ch==')':
                depth-=1
                if depth==0:break
            j+=1
        block=text[m.start():j+1];u=re.search(r'\(uuid "([^"]+)"\)',block)
        if u and u.group(1) in uuids:out.append(text[i:m.start()]);i=j+1;n+=1
    out.append(text[i:]);path.write_text(''.join(out));return n

if sys.argv[1]=='export':
    out=ROOT/'.build/board.dsn';out.parent.mkdir(exist_ok=True)
    assert k.ExportSpecctraDSN(B,str(out))
    s=out.read_text()
    for layer in ("In1.Cu","In2.Cu"):
        s, count=re.subn(r"(\(layer\s+" + re.escape(layer) + r"\s+\(type\s+)signal(\s*\))",r"\1power\2",s)
        if count!=1: raise ValueError("missing inner layer")
    s=s.replace("(clearance 200)", "(clearance 210)").replace("(clearance 50 (type smd_smd))", "(clearance 150 (type smd_smd))")
    # Reserve switcher bodies on both signal layers. Locked straight
    # pin escapes stay in the source PCB; no pass-throughs or vias.
    exclusions = ""
    for layer in ("F.Cu","B.Cu"):
        for x,y,r,b in ((9.79,7.85,21.29,16.85),(9.74,18.05,21.34,25.6),(55,0,78,13),(70,13,80.2,20.9),(78,0,86,8.7)):
            exclusions+=f'    (keepout "" (rect {layer} {x*1000:.0f} {-b*1000:.0f} {r*1000:.0f} {-y*1000:.0f}))\n'
    s = s.replace("    (boundary",exclusions+"    (boundary",1)
    # Freerouting 1.9 is deterministic, and at this density the order it
    # routes nets in decides which one or two it can't finish. DSN_SEED shuffles
    # the net order so rebuild.sh can try several orders and keep a clean one.
    seed=os.environ.get('DSN_SEED')
    if seed and seed!='0':s=shuffle_nets(s,int(seed))
    out.write_text(s)
    print(out)
elif sys.argv[1]=='import':
    ses=ROOT/'.build/board.ses';s=ses.read_text();assert k.ImportSpecctraSES(B,str(ses))
    resolution=int(re.search(r'\(resolution um (\d+)\)',s).group(1));sizes={}
    for m in re.finditer(r'\(via "Via\[0-3\]_(\d+):(\d+)_um"\s+(-?[\d.]+)\s+(-?[\d.]+)',s):
        dia,drill,x,y=map(float,m.groups());sizes[(round(x/(1000*resolution),4),round(-y/(1000*resolution),4))]=(dia/1000,drill/1000)
    for t in B.GetTracks():
        if isinstance(t,k.PCB_VIA) and not t.IsLocked():
            xy=t.GetPosition();key=(round(k.ToMM(xy.x),4),round(k.ToMM(xy.y),4))
            if key not in sizes:raise ValueError(('Unknown router via',key))
            dia,drill=sizes[key];t.SetWidth(k.FromMM(dia));t.SetDrill(k.FromMM(drill))
    # Freerouting can leave a dangling stub of a few hundredths of a mm
    # where its route meets a locked track. Only unlocked, dangling, short ones go.
    B.BuildConnectivity();conn=B.GetConnectivity()
    stubs=[t.m_Uuid.AsString() for t in B.GetTracks() if not isinstance(t,k.PCB_VIA) and not t.IsLocked()
           and t.GetLength()<=k.FromMM(.2) and conn.TestTrackEndpointDangling(t,False)]
    k.SaveBoard(str(path),B);pro.write_text(keep);drop(stubs)
    print('Imported session, preserved project rules, restored via drills, removed',len(stubs),'dangling stubs')
elif sys.argv[1]=='tidy':
    # Run as its own step after import. Freerouting sometimes ends a track
    # on the middle of another of its net (often a locked one); KiCad only joins
    # tracks end to end, so such a T reads as a dangling end: the run is cut at
    # every T on it. Then locked exits the router reached their pad around (a stub
    # with one free end) go, and hand escapes left touching only their own stub
    # (board.py's escape(): a locked via on a signal net with one locked stub)
    # go with that stub. Items are dropped from the saved file, never with
    # B.Remove(), which corrupts kicad-python 10.0.8's SWIG state or segfaults.
    split=spare=0
    for _ in range(6):
        B=k.LoadBoard(str(path))
        tracks=[t for t in B.GetTracks() if not isinstance(t,k.PCB_VIA)]
        ends={}
        for t in tracks:
            for p in (t.GetStart(),t.GetEnd()):ends.setdefault((t.GetNetCode(),t.GetLayer()),set()).add((int(p.x),int(p.y)))
        plans=[]
        for t in tracks:
            # Never replace a locked curve with segments along its chord.
            if isinstance(t,k.PCB_ARC):continue
            a=(int(t.GetStart().x),int(t.GetStart().y));b=(int(t.GetEnd().x),int(t.GetEnd().y))
            dx,dy=b[0]-a[0],b[1]-a[1];n=dx*dx+dy*dy
            if not n:continue
            cuts=[]
            for (x,y) in ends.get((t.GetNetCode(),t.GetLayer()),()):
                if (x,y) in (a,b):continue
                tt=((x-a[0])*dx+(y-a[1])*dy)/n
                if not 0<tt<1:continue
                if (a[0]+tt*dx-x)**2+(a[1]+tt*dy-y)**2>k.FromMM(.002)**2:continue
                cuts.append((tt,(x,y)))
            if cuts:plans.append((t,[q for _,q in sorted(cuts)],b))
        keep_alive=[]
        for t,cuts,b in plans:
            t.SetEnd(k.VECTOR2I(*cuts[0]))
            for p,q in zip(cuts,cuts[1:]+[b]):
                c=k.PCB_TRACK(B);c.SetStart(k.VECTOR2I(*p));c.SetEnd(k.VECTOR2I(*q));c.SetWidth(t.GetWidth())
                c.SetLayer(t.GetLayer());c.SetNet(t.GetNet());c.SetLocked(t.IsLocked());B.Add(c);keep_alive.append(c);split+=1
        B.BuildConnectivity();conn=B.GetConnectivity()
        gone=[t.m_Uuid.AsString() for t in B.GetTracks() if not isinstance(t,k.PCB_VIA) and t.IsLocked()
              and t.GetNetname() not in ('GND','V3V3','USB_GND','USB_VBUS') and conn.TestTrackEndpointDangling(t,False)]
        alltracks=list(B.GetTracks())
        # On the locked USB connections anything the router
        # added there only duplicates the locked copper, which the audit forbids.
        gone+=[t.m_Uuid.AsString() for t in alltracks if not t.IsLocked() and t.GetNetname() in HAND_ROUTED]
        for v in [t for t in alltracks if isinstance(t,k.PCB_VIA) and t.IsLocked() and t.GetNetname() not in ('GND','V3V3','USB_GND','USB_VBUS')]:
            at=v.GetPosition()
            touching=[t for t in alltracks if not isinstance(t,k.PCB_VIA) and t.GetNetCode()==v.GetNetCode() and at in (t.GetStart(),t.GetEnd())]
            if len(touching)==1 and touching[0].IsLocked() and touching[0].GetLayer()==k.F_Cu:
                gone+=[touching[0].m_Uuid.AsString(),v.m_Uuid.AsString()]
            elif len(touching)>1 and all(t.GetLayer()==k.F_Cu for t in touching):
                # Some escapes are used as a top-side junction only.
                gone.append(v.m_Uuid.AsString())
        k.SaveBoard(str(path),B);pro.write_text(keep)
        if not plans and not gone:break
        spare+=drop(gone)
    # Splitting a common trunk at a branch can leave two copies of the
    # same segment. Keep the wider one to preserve all plotted copper.
    B=k.LoadBoard(str(path))
    unique={}
    copies=[]
    for t in B.GetTracks():
        if isinstance(t,(k.PCB_VIA,k.PCB_ARC)): continue
        key=(t.GetNetname(),t.GetLayer(),*sorted([tuple(t.GetStart()),tuple(t.GetEnd())]))
        if key in unique:
            t,discard=sorted((unique[key],t),key=lambda tr:(tr.GetWidth(),tr.IsLocked()),reverse=True)
            copies.append(discard.m_Uuid.AsString())
        unique[key]=t
    if copies:
        assert drop(copies)==len(copies)
        B=k.LoadBoard(str(path))
    outer_copper(B);B.BuildConnectivity();k.ZONE_FILLER(B).Fill(B.Zones());k.SaveBoard(str(path),B);pro.write_text(keep)
    print('Tidied the routing: split',split,'runs at T-junctions, removed',spare,'unused exit pieces')
else:raise SystemExit('export, import or tidy')
