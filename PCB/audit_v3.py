# -*- coding: utf-8 -*-
"""v3 审计: 焊盘几何重叠、越界、位号、网络、官方 pin 映射一致性。"""
import re,os,json,math
from collections import defaultdict
PCB=r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31\PCB_S3XY\S3XY_P4_CAN_v3.kicad_pcb"
s=open(PCB,encoding='utf-8').read()
X0,Y0,X1,Y1=100.0,100.0,128.5,140.0
PASS=[];FAIL=[];WARN=[]
def chk(name,ok,msg="",level="FAIL"):
    (PASS if ok else (FAIL if level=="FAIL" else WARN)).append((name,msg))

# ---- 解析 footprint (块) ----
pads=[]
for m in re.finditer(r'\(footprint\s',s):
    st=m.start();d=0;i=st
    while i<len(s):
        if s[i]=='(':d+=1
        elif s[i]==')':
            d-=1
            if d==0:i+=1;break
        i+=1
    body=s[st:i]
    fm=re.search(r'\(at ([-\d.]+) ([-\d.]+)',body[:300])
    if not fm: continue
    fx,fy=map(float,fm.groups())
    refm=re.search(r'\(property "Reference" "([^"]+)"',body)
    ref=refm.group(1) if refm else "?"
    for pm in re.finditer(r'\(pad "([^"]*)" (smd|thru_hole|np_thru_hole) (\w+) \(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\) \(size ([-\d.]+) ([-\d.]+)\)',body):
        num,ptype,shape=pm.group(1),pm.group(2),pm.group(3)
        px,py=fx+float(pm.group(4)),fy+float(pm.group(5))
        rot=float(pm.group(6) or 0); w,h=float(pm.group(7)),float(pm.group(8))
        # 旋转 90 度时 w/h 互换
        if abs(rot)%180==90: w,h=h,w
        nm=re.search(r'\(net (\d+) "([^"]*)"',body[pm.end():pm.end()+120])
        net=nm.group(2) if nm else ""
        pads.append(dict(ref=ref,num=num,x=px,y=py,w=w,h=h,net=net,type=ptype))

chk("pads parsed",len(pads)>=250,f"{len(pads)} pads")
chk("pad count >= v2",len(pads)>188,f"{len(pads)} vs 188")

# ---- 越界 ----
oob=[p for p in pads if not (X0<=p['x']<=X1 and Y0<=p['y']<=Y1)]
chk("pads inside board",not oob,f"{len(oob)} outside")

# ---- 焊盘重叠 (轴对齐 bbox, 只查异网络; 同网络重叠可接受) ----
def overlap(a,b):
    dx=min(a['x']+a['w']/2,b['x']+b['w']/2)-max(a['x']-a['w']/2,b['x']-b['w']/2)
    dy=min(a['y']+a['h']/2,b['y']+b['h']/2)-max(a['y']-a['h']/2,b['y']-b['h']/2)
    return dx,dy
shorts=[]
for i in range(len(pads)):
    for j in range(i+1,len(pads)):
        a,b=pads[i],pads[j]
        if not a['net'] or not b['net']: continue
        if a['net']==b['net']: continue
        dx,dy=overlap(a,b)
        if dx>0.01 and dy>0.01:
            shorts.append((a['ref'],a['num'],a['net'],b['ref'],b['num'],b['net'],round(dx,3),round(dy,3)))
chk("no cross-net pad overlap",not shorts,f"{len(shorts)} pairs")
for sh in shorts[:15]: print("  SHORT",sh)

# ---- 半孔 (castellated): 8 个孔心必须落在板边 y=Y1, 且与安装孔不重叠 ----
j1=[p for p in pads if p['ref']=='J1']
chk("J1 has 8 castellated pads",len(j1)==8,f"{len(j1)} pads")
on_edge=[p for p in j1 if abs(p['y']-Y1)<0.01]
chk("8 castellated centers on board edge",len(on_edge)==8,
    f"{len(on_edge)}/8 at y={Y1} (was 134.4 = not half-hole)")
mh=[p for p in pads if p['ref'].startswith('MH')]
hh_mh_bad=[]
for h in j1:
    for m in mh:
        dx=abs(h['x']-m['x']); dy=abs(h['y']-m['y'])
        need=(h['w']+m['w'])/2
        if math.hypot(dx,dy)<need: hh_mh_bad.append((h['num'],m['ref'],round(math.hypot(dx,dy),2),round(need,2)))
chk("castellated vs mounting hole clearance",not hh_mh_bad,f"{len(hh_mh_bad)} too close")
for b in hh_mh_bad[:8]: print("  HH-MH",b)
# 半孔之间不重叠
hh_bad=[]
for i in range(len(j1)):
    for j in range(i+1,len(j1)):
        if abs(j1[i]['x']-j1[j]['x'])<(j1[i]['w']+j1[j]['w'])/2: hh_bad.append((j1[i]['num'],j1[j]['num']))
chk("castellated mutual clearance",not hh_bad,f"{len(hh_bad)}")

# ---- U1 pin 数 ----
u1=[p for p in pads if p['ref']=='U1']
chk("U1 pins >=113",len(u1)>=113,f"{len(u1)} pads")
chk("U1 has pad105 array",any(p['num'].startswith('105') for p in u1),"")

# ---- 官方关键网络存在 ----
nets=set(p['net'] for p in pads if p['net'])
for n in ["CAN1_TX","CAN2_TX","CAN3_TX","XTAL_P","XTAL_N","CHIP_PU",
          "FLASH_CK","FLASH_CS","EN_DCDC","FB_DCDC","VDD_HP"]:
    chk("net "+n,n in nets,"")

# ---- 位号唯一 ----
refs=re.findall(r'\(property "Reference" "([^"]+)"',s)
chk("unique refs",len(refs)==len(set(refs)),f"{len(refs)} refs, {len(set(refs))} unique")
chk("40 footprints",s.count('(footprint ')==40,f"{s.count('(footprint ')}")

print("\n=== AUDIT v3: %d PASS / %d FAIL / %d WARN ==="%(len(PASS),len(FAIL),len(WARN)))
for n,m in FAIL: print("  FAIL",n,m)
for n,m in WARN[:10]: print("  WARN",n,m)
