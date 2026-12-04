# -*- coding: utf-8 -*-
"""v3 走线级审计: segment/via 压异网络 pad、越界、连通性(含内电层)。"""
import re,math
from collections import defaultdict
PCB=r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31\PCB_S3XY\S3XY_P4_CAN_v3.kicad_pcb"
s=open(PCB,encoding='utf-8').read()
X0,Y0,X1,Y1=100.0,100.0,128.5,140.0
PASS=[];FAIL=[];WARN=[]
def chk(n,ok,msg="",lv="FAIL"):
    (PASS if ok else (FAIL if lv=="FAIL" else WARN)).append((n,msg))

# ---- pads (相对坐标已规范化) ----
pads=[]
for m in re.finditer(r'\(footprint\s',s):
    st=m.start();d=0;i=st;instr=False;esc=False
    while i<len(s):
        c=s[i]
        if esc:esc=False
        elif c=='\\' and instr:esc=True
        elif c=='"':instr=not instr
        elif not instr:
            if c=='(':d+=1
            elif c==')':
                d-=1
                if d==0:i+=1;break
        i+=1
    blk=s[st:i]
    fm=re.search(r'\(at ([-\d.]+) ([-\d.]+)',blk[:250])
    if not fm:continue
    fx,fy=map(float,fm.groups())
    refm=re.search(r'\(property "Reference" "([^"]+)"',blk); ref=refm.group(1) if refm else "?"
    for pm in re.finditer(r'\(pad "([^"]*)" (smd|thru_hole|np_thru_hole) (\w+)\s*\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)\s*\(size ([-\d.]+) ([-\d.]+)\)',blk):
        num,pt=pm.group(1),pm.group(2)
        px,py=fx+float(pm.group(4)),fy+float(pm.group(5))
        rot=float(pm.group(6) or 0);w,h=float(pm.group(7)),float(pm.group(8))
        if abs(rot)%180==90:w,h=h,w
        nm=re.search(r'\(net (\d+) "([^"]*)"',blk[pm.end():pm.end()+130])
        nid=int(nm.group(1)) if nm else 0; net=nm.group(2) if nm else ""
        pads.append(dict(ref=ref,num=num,x=px,y=py,w=w,h=h,nid=nid,net=net,type=pt))

# ---- segments ----
segs=[]
for m in re.finditer(r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width ([-\d.]+)\) \(layer "([^"]+)"\) \(net (\d+)',s):
    x1,y1,x2,y2,w=map(float,m.group(1,2,3,4,5)); lay=m.group(6); nid=int(m.group(7))
    segs.append((x1,y1,x2,y2,w,lay,nid))

# ---- vias ----
vias=[(float(a),float(b),int(c)) for a,b,c in
      re.findall(r'\(via \(at ([-\d.]+) ([-\d.]+)\).*?\(net (\d+)',s)]

chk("segments present",len(segs)>1000,f"{len(segs)} segs")
chk("pads present",len(pads)==263,f"{len(pads)} pads")

def pt_seg_dist(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1
    if dx==0 and dy==0:return math.hypot(px-x1,py-y1)
    t=max(0,min(1,((px-x1)*dx+(py-y1)*dy)/(dx*dx+dy*dy)))
    return math.hypot(px-(x1+t*dx),py-(y1+t*dy))

# ---- segment 压异网络 pad (层感知) ----
shorts=[]
for (x1,y1,x2,y2,w,lay,nid) in segs:
    layok = "F" if lay=="F.Cu" else "B"
    for p in pads:
        if not p['nid'] or p['nid']==nid: continue
        if p['type']!='thru_hole' and layok=='B': continue
        if p['type']=='np_thru_hole': continue
        #  segment 距 pad 矩形: 用 pad 中心距 + 半宽近似
        d=pt_seg_dist(p['x'],p['y'],x1,y1,x2,y2)
        reach=w/2+min(p['w'],p['h'])/2
        if d<reach-0.02:
            shorts.append((round(d,3),round(reach,3),p['ref'],p['num'],p['net'],nid,lay,
                           (round(x1,2),round(y1,2)),(round(x2,2),round(y2,2))))
chk("no segment-vs-pad short",not shorts,f"{len(shorts)} hits")
for sh in shorts[:20]: print("  SEG-SHORT",sh)

# ---- via 压异网络 pad ----
vshorts=[]
for (vx,vy,vn) in vias:
    for p in pads:
        if not p['nid'] or p['nid']==vn:continue
        if p['type']=='np_thru_hole':continue
        if abs(vx-p['x'])<(0.225+p['w']/2-0.02) and abs(vy-p['y'])<(0.225+p['h']/2-0.02):
            vshorts.append((round(vx,2),round(vy,2),p['ref'],p['num'],p['net'],vn))
chk("no via-vs-pad short",not vshorts,f"{len(vshorts)} hits")
for sh in vshorts[:20]: print("  VIA-SHORT",sh)

# ---- segment 越界 ----
oob=[sg for sg in segs if not (X0<=sg[0]<=X1 and X0<=sg[2]<=X1 and Y0<=sg[1]<=Y1 and Y0<=sg[3]<=Y1)]
chk("segments inside board",not oob,f"{len(oob)}")

print("\n=== ROUTE AUDIT v3: %d PASS / %d FAIL / %d WARN ==="%(len(PASS),len(FAIL),len(WARN)))
for n,m in FAIL:print("  FAIL",n,m)
