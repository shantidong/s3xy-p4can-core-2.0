# -*- coding: utf-8 -*-
"""FPC 版预览：俯视图 + FPC 特有层（Coverlay 开窗/背面补强/天线预留）。"""
import re, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31"
PCB = os.path.join(ROOT, "PCB_S3XY", "S3XY_P4_CAN_v3.kicad_pcb")
OUT = os.path.join(ROOT, "PCB_S3XY", "s3xy_p4can_fpc_preview.png")
X0, Y0, X1, Y1 = 100.0, 100.0, 128.5, 140.0

# 画布比例：3x 板宽 + 边距
S = 26
M = 70
W = int((X1 - X0) * S) + M * 2
H = int((Y1 - Y0) * S) + M * 2 + 70
img = Image.new("RGB", (W, H), (13, 30, 27))
d = ImageDraw.Draw(img)

def px(x, y): return (int(M + (x - X0) * S), int(M + (y - Y0) * S))

try:
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 18)
    font_s = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 13)
except Exception:
    font = font_s = Image_default = ImageFont.load_default()

# ---- 板框 ----
d.rectangle([px(X0, Y0), px(X1, Y1)], outline=(90, 200, 160), width=3)

s = open(PCB, encoding="utf-8").read()

# ---- 走线（F.Cu 亮青 / B.Cu 暗蓝）----
for m in re.finditer(
    r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width [-\d.]+\) \(layer "([FB])\.Cu"\)', s):
    x1, y1, x2, y2, ly = float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5)
    c = (86, 178, 220) if ly == 'F' else (46, 92, 150)
    d.line([px(x1, y1), px(x2, y2)], fill=c, width=1)

# ---- 过孔 ----
for m in re.finditer(r'\(via \(at ([-\d.]+) ([-\d.]+)\)\s*\(size [-\d.]+\)\s*\(drill [-\d.]+\)', s):
    x, y = float(m.group(1)), float(m.group(2))
    cx, cy = px(x, y)
    d.ellipse([cx-3, cy-3, cx+3, cy+3], outline=(160, 160, 170), width=1)

# ---- 焊盘（解析 footprint）----
i = 0
pads = []
while True:
    i = s.find('(footprint ', i)
    if i < 0: break
    dep = 0; j = i; instr = False; esc = False
    while j < len(s):
        c = s[j]
        if esc: esc = False
        elif c == '\\' and instr: esc = True
        elif c == '"': instr = not instr
        elif not instr:
            if c == '(': dep += 1
            elif c == ')':
                dep -= 1
                if dep == 0: break
        j += 1
    body = s[i:j+1]; i = j + 1
    om = re.search(r'\(at ([-\d.]+) ([-\d.]+)', body[:400])
    if not om: continue
    ox, oy = float(om.group(1)), float(om.group(2))
    for pm in re.finditer(
        r'\(pad "([^"]*)" (smd|thru_hole|np_thru_hole) (\w+) \(at ([-\d.]+) ([-\d.]+)(?: [-\d.]+)?\) '
        r'\(size ([-\d.]+) ([-\d.]+)\)', body):
        num, typ, shape, rx, ry, w, h = pm.groups()
        pads.append((ox + float(rx), oy + float(ry), float(w), float(h), shape, typ))

for x, y, w, h, shape, typ in pads:
    cx, cy = px(x, y)
    hw, hh = w * S / 2, h * S / 2
    col = (235, 179, 64) if typ == 'smd' else (245, 200, 100)
    if shape == 'circle':
        d.ellipse([cx-hw, cy-hh, cx+hw, cy+hh], fill=col)
    else:
        d.rectangle([cx-hw, cy-hh, cx+hw, cy+hh], fill=col)

# ---- FPC 特有层 1：背面补强（半透明框，画在底层先，这里用虚线框覆盖）----
stiff = [(108.0, 102.5, 119.0, 113.5), (120.3, 101.1, 124.6, 106.9)]
for x1, y1, x2, y2 in stiff:
    a, b = px(x1, y1), px(x2, y2)
    # 虚线矩形
    for k in range(a[0], b[0], 14):
        d.line([(k, a[1]), (min(k+8, b[0]), a[1])], fill=(220, 90, 120), width=2)
        d.line([(k, b[1]), (min(k+8, b[0]), b[1])], fill=(220, 90, 120), width=2)
    for k in range(a[1], b[1], 14):
        d.line([(a[0], k), (a[0], min(k+8, b[1]))], fill=(220, 90, 120), width=2)
        d.line([(b[0], k), (b[0], min(k+8, b[1]))], fill=(220, 90, 120), width=2)

# ---- FPC 特有层 2：U1 四边整排 Coverlay 窗（黄色粗框）----
u1_fine = [(x, y, w, h) for x, y, w, h, sh, tp in pads
           if 108.4 <= x <= 118.6 and 103 <= y <= 113 and abs(w-0.2) < 0.01 and abs(h-0.65) < 0.01]
def side_of(x, y):
    if x < 109: return 'L'
    if x > 118: return 'R'
    if y < 104: return 'T'
    if y > 112: return 'B'
    return None
for orient, sd in [('V', 'L'), ('V', 'R'), ('H', 'T'), ('H', 'B')]:
    grp = [(x, y) for x, y, w, h in u1_fine if side_of(x, y) == sd]
    if not grp: continue
    xs = [x for x, y in grp]; ys = [y for x, y in grp]
    if orient == 'V':
        cx = sum(xs)/len(xs); d.line([px(cx, min(ys)-0.45), px(cx, max(ys)+0.45)], fill=(255, 235, 90), width=7)
    else:
        cy = sum(ys)/len(ys); d.line([px(min(xs)-0.45, cy), px(max(xs)+0.45, cy)], fill=(255, 235, 90), width=7)

# ---- FPC 特有层 3：天线预留区（禁补强/禁铜）----
ax1, ay1 = px(124.7, 100.4); ax2, ay2 = px(128.3, 106.0)
for k in range(ax1, ax2, 12):
    d.line([(k, ay1), (min(k+6, ax2), ay1)], fill=(255, 120, 80), width=2)
    d.line([(k, ay2), (min(k+6, ax2), ay2)], fill=(255, 120, 80), width=2)
for k in range(ay1, ay2, 12):
    d.line([(ax1, k), (ax1, min(k+6, ay2))], fill=(255, 120, 80), width=2)
    d.line([(ax2, k), (ax2, min(k+6, ay2))], fill=(255, 120, 80), width=2)
d.text((ax1+4, ay1+4), "ANT reserve", fill=(255, 150, 110), font=font_s)

# ---- 丝印文字 ----
for m in re.finditer(r'\(gr_text "([^"]*)" \(at ([-\d.]+) ([-\d.]+)[^)]*\) \(layer "F\.SilkS"\)', s):
    txt, x, y = m.group(1), float(m.group(2)), float(m.group(3))
    d.text(px(x, y), txt, fill=(190, 210, 205), font=font_s)

# ---- 标题与图例 ----
d.text((M, H-58), "S3XY P4-CAN  FPC (static, non-bending)   28.5 x 40.0 mm  4-layer PI", fill=(230, 240, 235), font=font)
legend = [((235,179,64), "SMD/PTH pad"), ((86,178,220), "F.Cu"), ((46,92,150), "B.Cu"),
          ((255,235,90), "Coverlay slot (U1 fine-pitch)"), ((220,90,120), "Back stiffener (FR4)"),
          ((255,120,80), "Antenna reserve (no geometry)")]
for idx, (col, label) in enumerate(legend):
    row, coln = divmod(idx, 3)
    x = M + coln * 255
    y = H - 32 + row * 16
    d.rectangle([x, y, x+12, y+12], fill=col)
    d.text((x+16, y-2), label, fill=(200, 215, 210), font=font_s)

img.save(OUT)
print("saved", OUT, img.size)
