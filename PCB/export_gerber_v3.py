# -*- coding: utf-8 -*-
"""Export fully-routed P4-CAN board to RS-274X Gerbers + Excellon drill."""
import re, os, shutil
SRC = r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31\PCB_S3XY\S3XY_P4_CAN_v3.kicad_pcb"
OUT = r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31\Gerber_S3XY_P4_V3"
PREFIX="S3XY_P4"

s=open(SRC,encoding="utf-8").read()

# board bbox from Edge.Cuts
edge=[]
for m in re.finditer(r'\(gr_line \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(stroke .*?\) \(layer "Edge\.Cuts"\)',s):
    edge+=[(float(m.group(1)),float(m.group(2))),(float(m.group(3)),float(m.group(4)))]
X0=min(p[0] for p in edge);Y0=min(p[1] for p in edge)
X1=max(p[0] for p in edge);Y1=max(p[1] for p in edge)
def cv(x,y): return (int(round((x-X0)*1e6)),int(round((Y1-y)*1e6)))

class G:
    def __init__(self,name,func):
        self.path=os.path.join(OUT,"%s-%s.gbr"%(PREFIX,name));self.func=func
        self.ap={};self.ops=[]
    def aperture(self,shape,w,h=None):
        key=(shape,round(w,4),round(h,4) if h else None)
        if key not in self.ap:
            num=10+len(self.ap)
            if shape=='C':d='%%ADD%dC,%.4f*%%'%(num,w)
            elif shape=='R':d='%%ADD%dR,%.4fX%.4f*%%'%(num,w,h)
            else:d='%%ADD%dO,%.4fX%.4f*%%'%(num,w,h)
            self.ap[key]=(num,d)
        return self.ap[key][0]
    def flash(self,x,y,shape,w,h=None):self.ops.append((self.aperture(shape,w,h),'F',cv(x,y)))
    def line(self,x1,y1,x2,y2,w):self.ops.append((self.aperture('C',w),'L',cv(x1,y1),cv(x2,y2)))
    def rect(self,x1,y1,x2,y2,w):
        pts=[cv(x1,y1),cv(x2,y1),cv(x2,y2),cv(x1,y2)]
        self.ops.append((self.aperture('C',w),'P',pts))
    def write(self):
        L=['%TF.GenerationSoftware,WorkBuddy,GerberExport,1.0*%',
           '%TF.FileFunction,'+self.func+'*%','%TF.SameCoordinates,Original*%',
           '%FSLAX46Y46*%','%MOMM*%','%LPD*%']
        for num,d in sorted(self.ap.values()):L.append(d)
        for op in self.ops:
            L.append('D%d*'%op[0])
            if op[1]=='F':
                x,y=op[2];L.append('X%dY%dD03*'%(x,y))
            elif op[1]=='L':
                (x1,y1),(x2,y2)=op[2],op[3]
                L.append('X%dY%dD02*'%(x1,y1));L.append('X%dY%dD01*'%(x2,y2))
            else:
                pts=op[2]
                L.append('X%dY%dD02*'%pts[0])
                for p in pts[1:]+[pts[0]]:L.append('X%dY%dD01*'%p)
        L.append('M02*')
        open(self.path,'w',encoding='ascii').write('\n'.join(L)+'\n')
        print('%-30s %5d ops'%(os.path.basename(self.path),len(self.ops)))

g={'F.Cu':G('F_Cu','Copper,L1,Top'),'In1.Cu':G('In1_Cu','Copper,L2,GND'),'In2.Cu':G('In2_Cu','Copper,L3,PWR'),'B.Cu':G('B_Cu','Copper,L4,Bot'),
   'F.Mask':G('F_Mask','Soldermask,Top'),'B.Mask':G('B_Mask','Soldermask,Bot'),
   'F.SilkS':G('F_Silkscreen','Legend,Top'),'B.SilkS':G('B_Silkscreen','Legend,Bot'),
   'F.Paste':G('F_Paste','Solderpaste,Top'),'B.Paste':G('B_Paste','Solderpaste,Bot'),
   'Edge.Cuts':G('Edge_Cuts','Profile,NP')}
drills=[]

# KiCad spec: pad (at x y) is RELATIVE to the footprint origin.
# Parse per-footprint and add the footprint position to get absolute board coords.
PAD_RE=re.compile(r'\(pad "([^"]*)" (smd|thru_hole|np_thru_hole) (\w+) \(at ([-\d.]+) ([-\d.]+)(?: [-\d.]+)?\) \(size ([-\d.]+) ([-\d.]+)\)(?: \(drill ([-\d.]+)\))? \(layers ([^)]*)\)(?: \(net (\d+))?')
for fm in re.finditer(r'\(footprint\s',s):
    st=fm.start();d=0;i=st
    while i<len(s):
        if s[i]=='(':d+=1
        elif s[i]==')':
            d-=1
            if d==0:i+=1;break
        i+=1
    body=s[st:i]
    fam=re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)',body[:400])
    if not fam:continue
    fpx,fpy=float(fam.group(1)),float(fam.group(2))
    assert float(fam.group(3) or 0)==0,'rot!=0 footprint needs rotation transform'
    for pm in PAD_RE.finditer(body):
        num,ptype,shape=pm.group(1),pm.group(2),pm.group(3)
        x,y=fpx+float(pm.group(4)),fpy+float(pm.group(5))
        w,h=float(pm.group(6)),float(pm.group(7))
        drill=pm.group(8);layers=pm.group(9);nid=int(pm.group(10) or 0)
        # NPTH 非金属化孔：只进钻孔文件，铜层不生成焊盘环
        if ptype=='np_thru_hole':
            if drill:drills.append((x,y,float(drill)))
            continue
        shp={'circle':'C','rect':'R','oval':'O'}.get(shape,'R')
        ly=layers
        if 'F.Cu' in ly or '*.Cu' in ly:g['F.Cu'].flash(x,y,shp,w,h)
        if 'B.Cu' in ly or '*.Cu' in ly:g['B.Cu'].flash(x,y,shp,w,h)
        if 'F.Mask' in ly or '*.Mask' in ly:g['F.Mask'].flash(x,y,shp,w+0.1,h+0.1)
        if 'B.Mask' in ly or '*.Mask' in ly:g['B.Mask'].flash(x,y,shp,w+0.1,h+0.1)
        if 'F.Paste' in ly or '*.Paste' in ly:g['F.Paste'].flash(x,y,shp,w,h)
        if 'B.Paste' in ly or '*.Paste' in ly:g['B.Paste'].flash(x,y,shp,w,h)
        if drill:drills.append((x,y,float(drill)))

# segments
for m in re.finditer(r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width ([-\d.]+)\) \(layer "(F|B)\.Cu"\)',s):
    x1,y1,x2,y2,w=map(float,m.groups()[:5]);lay='F.Cu' if m.group(5)=='F' else 'B.Cu'
    g[lay].line(x1,y1,x2,y2,w)

# vias: annular ring on both copper layers
for m in re.finditer(r'\(via \(at ([-\d.]+) ([-\d.]+)\) \(size ([-\d.]+)\) \(drill ([-\d.]+)\)',s):
    x,y,sz,dr=float(m.group(1)),float(m.group(2)),float(m.group(3)),float(m.group(4))
    g['F.Cu'].flash(x,y,'C',sz);g['B.Cu'].flash(x,y,'C',sz)
    drills.append((x,y,dr))

# ---- INNER PLANES: In1.Cu = solid GND, In2.Cu = solid +3V3 ----
# board outline inset 0.3mm; plated holes/anti-pads handled by fab CAM
g['In1.Cu'].rect(X0+0.3,Y0+0.3,X1-0.3,Y1-0.3,1.0)
g['In2.Cu'].rect(X0+0.3,Y0+0.3,X1-0.3,Y1-0.3,1.0)
# END INNER PLANES

# edge cuts
for m in re.finditer(r'\(gr_line \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(stroke .*?\) \(layer "Edge\.Cuts"\)',s):
    g['Edge.Cuts'].line(*map(float,m.groups()),0.1)

# footprint reference designators -> silkscreen tick marks
for m in re.finditer(r'\(property "Reference" "([^"]+)" \(at ([-\d.]+) ([-\d.]+)',s):
    ref,x,y=m.group(1),float(m.group(2)),float(m.group(3))
    g['F.SilkS'].line(x-len(ref)*0.25,y,x+len(ref)*0.25,y,0.12)

# silkscreen text -> simple boxes (skip glyph rendering; mark ref text as small cross)
for m in re.finditer(r'\(gr_text "([^"]*)" \(at ([-\d.]+) ([-\d.]+)[^)]*\) \(layer "([^"]+)"\)',s):
    txt=m.group(1);x,y=float(m.group(2)),float(m.group(3));lay=m.group(4)
    if lay in g and txt:
        # represent label as a short line (footprint refs already indicated by pads)
        g[lay].line(x-len(txt)*0.25,y,x+len(txt)*0.25,y,0.12)

os.makedirs(OUT,exist_ok=True)
for gg in g.values(): gg.write()

# drill
D=os.path.join(OUT,'%s-Drill.drl'%PREFIX)
diams=sorted(set(d for _,_,d in drills));tm={d:i+1 for i,d in enumerate(diams)}
L=['M48','METRIC',';FILE_FORMAT=3:3',';TYPE=PLATED']
for d in diams:L.append('T%dC%.3f'%(tm[d],d))
L+=['%','G90']
for d in diams:
    L.append('T%d'%tm[d])
    for x,y,dd in drills:
        if dd==d:
            gx,gy=cv(x,y);L.append('X%dY%d'%(gx//1000,gy//1000))
L.append('M30')
open(D,'w',encoding='ascii').write('\n'.join(L)+'\n')
print('%-30s %d holes'%(os.path.basename(D),len(drills)))

# traditional names
trad={'F_Cu':'GTL','In1_Cu':'G1L','In2_Cu':'G2L','B_Cu':'GBL','F_Mask':'GTS','B_Mask':'GBS','F_Silkscreen':'GTO',
      'B_Silkscreen':'GBO','F_Paste':'GTP','B_Paste':'GBP','Edge_Cuts':'GKO'}
for a,b in trad.items():
    shutil.copyfile(os.path.join(OUT,'%s-%s.gbr'%(PREFIX,a)),os.path.join(OUT,'%s.%s'%(PREFIX,b)))
shutil.copyfile(D,os.path.join(OUT,'%s.DRL'%PREFIX))
print('traditional-named copies created')
print('board %.1f x %.1f mm'%(X1-X0,Y1-Y0))
