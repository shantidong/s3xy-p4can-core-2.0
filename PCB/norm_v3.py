# -*- coding: utf-8 -*-
"""把 v3 PCB footprint 内 pad 的 (at x y) 从绝对板坐标转为相对封装原点。
按括号深度正确切分 footprint 块, 避免正则 DOTALL 误匹配。
"""
import re
PCB=r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31\PCB_S3XY\S3XY_P4_CAN_v3.kicad_pcb"
s=open(PCB,encoding='utf-8').read()
changed=[0]

def find_blocks(s,token):
    """返回所有以 token 开头的括号块 (start,end)。"""
    res=[]
    for m in re.finditer(re.escape(token),s):
        st=m.start(); d=0; i=st; instr=False; esc=False
        while i<len(s):
            c=s[i]
            if esc: esc=False
            elif c=='\\' and instr: esc=True
            elif c=='"': instr=not instr
            elif not instr:
                if c=='(': d+=1
                elif c==')':
                    d-=1
                    if d==0:
                        res.append((st,i+1)); i+=1; break
            i+=1
    return res

blocks=find_blocks(s,'(footprint ')
out=[]; last=0; total=0
for st,en in blocks:
    blk=s[st:en]
    fm=re.search(r'\(at ([-\d.]+) ([-\d.]+)\)',blk[:250])
    if not fm:
        out.append(s[last:en]); last=en; continue
    fx,fy=float(fm.group(1)),float(fm.group(2))
    # 在 blk 内找每个 pad 的 (at ...)
    pblk=blk
    new=[]; plast=0
    for pm in re.finditer(r'(\(pad "[^"]*" (?:smd|thru_hole|np_thru_hole) \w+\s*)\(at ([^)]+)\)',pblk):
        at_full=pm.group(0)
        at_vals=pm.group(2).split()
        x,y=float(at_vals[0]),float(at_vals[1])
        rx,ry=round(x-fx,6),round(y-fy,6)
        rest=(" "+" ".join(at_vals[2:])) if len(at_vals)>2 else ""
        repl=pm.group(1)+'(at %g %g%s)'%(rx,ry,rest)
        new.append(pblk[plast:pm.start()]); new.append(repl); plast=pm.end()
        changed[0]+=1
    new.append(pblk[plast:])
    out.append(s[last:st]); out.append("".join(new)); last=en
out.append(s[last:])
open(PCB,'w',encoding='utf-8').write("".join(out))
print("normalized",changed[0],"pad coordinates in",len(blocks),"footprints")
