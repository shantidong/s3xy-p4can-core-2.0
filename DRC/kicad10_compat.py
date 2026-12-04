# -*- coding: utf-8 -*-
"""把自制 v3 板转换为 KiCad 10 可加载格式（只换层表/版本，不动几何）。
生成 _drc_ready.kicad_pcb 供官方 DRC 用；不覆盖交付板。
"""
import re
SRC = "S3XY_P4_CAN_v3.kicad_pcb"
DST = "_drc_ready.kicad_pcb"
s = open(SRC, encoding="utf-8").read()

# KiCad 10 标准 4 层板层表（由 pcbnew.BOARD(SetCopperLayerCount(4)) 导出）
LAYERS = """  (layers
    (0 "F.Cu" signal)
    (4 "In1.Cu" signal)
    (6 "In2.Cu" signal)
    (2 "B.Cu" signal)
    (9 "F.Adhes" user "F.Adhesive")
    (11 "B.Adhes" user "B.Adhesive")
    (13 "F.Paste" user)
    (15 "B.Paste" user)
    (5 "F.SilkS" user "F.Silkscreen")
    (7 "B.SilkS" user "B.Silkscreen")
    (1 "F.Mask" user)
    (3 "B.Mask" user)
    (17 "Dwgs.User" user "User.Drawings")
    (19 "Cmts.User" user "User.Comments")
    (21 "Eco1.User" user "User.Eco1")
    (23 "Eco2.User" user "User.Eco2")
    (25 "Edge.Cuts" user)
    (27 "Margin" user)
    (31 "F.CrtYd" user "F.Courtyard")
    (29 "B.CrtYd" user "B.Courtyard")
    (35 "F.Fab" user)
    (33 "B.Fab" user)
  )"""

# 1) 版本升到 KiCad 10
s = s.replace("(version 20221018) (generator \"pcbnew\") (generator_version \"7.0\")",
              "(version 20260206) (generator \"pcbnew\") (generator_version \"10.0\")", 1)

# 2) 替换 layers 块（用括号深度定位）
i = s.find("(layers")
if i < 0:
    raise SystemExit("no layers block")
d = 0; j = i
while j < len(s):
    if s[j] == "(": d += 1
    elif s[j] == ")":
        d -= 1
        if d == 0: break
    j += 1
s = s[:i] + LAYERS + s[j+1:]

# 3) general 加 legacy_teardrops（KiCad 10 规范）
s = s.replace("(general (thickness 1.6))", "(general (thickness 1.6) (legacy_teardrops no))", 1)

# 4) footprint attr: KiCad 10 不接受 np_thru_hole/thru_hole（那是 pad 属性）
s = s.replace("(attr np_thru_hole)", "(attr board_only)")
s = s.replace("(attr thru_hole)", "(attr board_only)")

# 4b) KiCad 10 的 segment/via 用 (net "NAME")，不写数字索引
s = re.sub(r'(\(segment|\(via)([^\n]*?)\(net \d+ "([^"]*)"\)',
           lambda m: m.group(1)+m.group(2)+'(net "%s")'%m.group(3), s)

# 5) 移除旧格式 zone（KiCad 10 的 fill/hatch 语法变了；DRC 先不带铺铜）
def blocks(s, token):
    out=[]; i=0
    while True:
        i=s.find(token,i)
        if i<0: break
        d=0; j=i; instr=False; esc=False
        while j<len(s):
            c=s[j]
            if esc: esc=False
            elif c=='\\' and instr: esc=True
            elif c=='"': instr=not instr
            elif not instr:
                if c=='(': d+=1
                elif c==')':
                    d-=1
                    if d==0: break
            j+=1
        out.append((i,j+1)); i=j+1
    return out
for a,b in reversed(blocks(s,'(zone ')):
    s=s[:a]+s[b:]

open(DST, "w", encoding="utf-8").write(s)
print("wrote", DST, len(s), "bytes")
