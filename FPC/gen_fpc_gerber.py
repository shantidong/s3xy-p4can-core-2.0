# -*- coding: utf-8 -*-
"""
FPC (同形态静态模块) Gerber 生成器
- 复用 4 层铜 / 钻孔 / 板框（布线拓扑完全不动）
- 新增 Coverlay 开窗（替代绿油 Mask）：QFN-104 0.35mm pitch 焊盘间隙 0.15mm，
  Coverlay 无法保留 0.15mm 桥，故四边细脚各开一条整排窗口
- 新增背面局部 FR4 补强（Stiffener）：U1 / U2 / 晶振区；天线投影区禁补强
输出目录: ../Gerber_S3XY_P4_FPC
"""
import re, os, shutil, json

ROOT = r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31"
SRC_G = os.path.join(ROOT, "Gerber_S3XY_P4_V3")
OUT = os.path.join(ROOT, "Gerber_S3XY_P4_FPC")
PCB = os.path.join(ROOT, "PCB_S3XY", "S3XY_P4_CAN_v3.kicad_pcb")
PREFIX = "S3XY_P4_FPC"
os.makedirs(OUT, exist_ok=True)

# ---------- 坐标变换（与导出脚本一致）----------
X0, Y0, X1, Y1 = 100.0, 100.0, 128.5, 140.0
def cv(x, y): return (int(round((x - X0) * 1e6)), int(round((Y1 - y) * 1e6)))

class G:
    def __init__(self, name, func):
        self.path = os.path.join(OUT, "%s-%s.gbr" % (PREFIX, name))
        self.func = func
        self.ap = {}
        self.ops = []
    def aperture(self, shape, w, h=None):
        key = (shape, round(w, 4), round(h, 4) if h else None)
        if key not in self.ap:
            num = 10 + len(self.ap)
            if shape == 'C': d = '%%ADD%dC,%.4f*%%' % (num, w)
            elif shape == 'R': d = '%%ADD%dR,%.4fX%.4f*%%' % (num, w, h)
            else: d = '%%ADD%dO,%.4fX%.4f*%%' % (num, w, h)
            self.ap[key] = (num, d)
        return self.ap[key][0]
    def flash(self, x, y, shape, w, h=None): self.ops.append((self.aperture(shape, w, h), 'F', cv(x, y)))
    def rect(self, x1_, y1_, x2_, y2_):
        # 覆盖膜开窗/补强用矩形（以中心+尺寸 flash）
        cx, cy = (x1_ + x2_) / 2.0, (y1_ + y2_) / 2.0
        self.flash(cx, cy, 'R', x2_ - x1_, y2_ - y1_)
    def write(self):
        L = ['%TF.GenerationSoftware,WorkBuddy,FPCExport,1.0*%',
             '%TF.FileFunction,' + self.func + '*%',
             '%TF.SameCoordinates,Original*%',
             '%FSLAX46Y46*%', '%MOMM*%', '%LPD*%']
        for num, d in sorted(self.ap.values()): L.append(d)
        for op in self.ops:
            L.append('D%d*' % op[0])
            x, y = op[2]
            L.append('X%dY%dD03*' % (x, y))
        L.append('M02*')
        open(self.path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
        return self.path

# ---------- 1) 复制铜层 / 钻孔 / 板框（拓扑不动）----------
copy_map = {
    "S3XY_P4-F_Cu.gbr": PREFIX + "-F_Cu.gbr",
    "S3XY_P4-In1_Cu.gbr": PREFIX + "-In1_Cu.gbr",
    "S3XY_P4-In2_Cu.gbr": PREFIX + "-In2_Cu.gbr",
    "S3XY_P4-B_Cu.gbr": PREFIX + "-B_Cu.gbr",
    "S3XY_P4-Edge_Cuts.gbr": PREFIX + "-Edge_Cuts.gbr",
    "S3XY_P4-F_Paste.gbr": PREFIX + "-F_Paste.gbr",
    "S3XY_P4-B_Paste.gbr": PREFIX + "-B_Paste.gbr",
    "S3XY_P4-Drill.drl": PREFIX + "-Drill.drl",
}
for a, b in copy_map.items():
    p = os.path.join(SRC_G, a)
    if os.path.exists(p): shutil.copy(p, os.path.join(OUT, b))

# ---------- 2) Coverlay 开窗 ----------
# 从 PCB 提取所有 pad，按层分组（F.Cu / B.Cu）
s = open(PCB, encoding='utf-8').read()
pads = []
# 解析 footprint 块，得到 ref 原点与 pad 相对坐标
i = 0
while True:
    i = s.find('(footprint ', i)
    if i < 0: break
    d = 0; j = i; instr = False; esc = False
    while j < len(s):
        c = s[j]
        if esc: esc = False
        elif c == '\\' and instr: esc = True
        elif c == '"': instr = not instr
        elif not instr:
            if c == '(': d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
        j += 1
    body = s[i:j+1]; i = j + 1
    rm = re.search(r'\(property "Reference" "([^"]+)"', body)
    if not rm: continue
    ref = rm.group(1)
    om = re.search(r'\(at ([-\d.]+) ([-\d.]+)', body[:400])
    if not om: continue
    ox, oy = float(om.group(1)), float(om.group(2))
    for pm in re.finditer(
        r'\(pad "([^"]*)" (smd|thru_hole|np_thru_hole) (\w+) \(at ([-\d.]+) ([-\d.]+)(?: [-\d.]+)?\) '
        r'\(size ([-\d.]+) ([-\d.]+)\)(?: \(drill ([-\d.]+)\))? \(layers ([^)]*)\)', body):
        num, typ, shape, rx, ry, w, h, drill, layers = pm.groups()
        pads.append(dict(ref=ref, num=num, typ=typ, shape=shape,
                         x=ox + float(rx), y=oy + float(ry),
                         w=float(w), h=float(h), drill=float(drill) if drill else 0,
                         layers=layers))
print('total pads parsed:', len(pads))

# 覆盖膜开窗规则：
# - 常规 SMD / 通孔焊盘：开窗 = 焊盘外扩 0.075mm（FPC 常规单边余量 0.05~0.1mm）
# - QFN-104 U1 细脚（0.2x0.65）：0.15mm 间隙无法保留 Coverlay 桥 → 四边各一条整排窗
# - 半孔/安装孔：开窗到焊盘外扩 0.1mm
EXP = 0.075
cv_top = G("Coverlay_Top", "Soldermask,Top")   # Coverlay 用 Mask 语义：D03=开窗
cv_bot = G("Coverlay_Bot", "Soldermask,Bot")

u1_fine = [p for p in pads if p['ref'] == 'U1' and abs(p['w'] - 0.2) < 0.01 and abs(p['h'] - 0.65) < 0.01]
u1_other = [p for p in pads if p['ref'] == 'U1' and p not in u1_fine]
# 四边整排开窗：按焊盘中心坐标聚类
left = [p for p in u1_fine if p['x'] < 109.0]
right = [p for p in u1_fine if p['x'] > 118.0]
top = [p for p in u1_fine if p['y'] < 104.0 and p not in left and p not in right]
bot = [p for p in u1_fine if p['y'] > 112.0 and p not in left and p not in right]
print('U1 fine sides L/R/T/B:', len(left), len(right), len(top), len(bot))

for grp, orient in [(left, 'V'), (right, 'V'), (top, 'H'), (bot, 'H')]:
    if not grp: continue
    if orient == 'V':
        x = sum(p['x'] for p in grp) / len(grp)
        y0 = min(p['y'] for p in grp) - 0.45
        y1 = max(p['y'] for p in grp) + 0.45
        cv_top.rect(x - 0.20, y0, x + 0.20, y1)   # 0.4mm 宽整排窗
    else:
        y = sum(p['y'] for p in grp) / len(grp)
        x0 = min(p['x'] for p in grp) - 0.45
        x1 = max(p['x'] for p in grp) + 0.45
        cv_top.rect(x0, y - 0.20, x1, y + 0.20)

for p in u1_other:
    cv_top.rect(p['x'] - p['w']/2 - EXP, p['y'] - p['h']/2 - EXP,
                p['x'] + p['w']/2 + EXP, p['y'] + p['h']/2 + EXP)

for p in pads:
    if p['ref'] == 'U1': continue
    is_top = '"F.Cu"' in p['layers'] or '"*.Cu"' in p['layers']
    is_bot = '"B.Cu"' in p['layers'] or '"*.Cu"' in p['layers']
    e = 0.10 if p['typ'] != 'smd' else EXP
    box = (p['x'] - p['w']/2 - e, p['y'] - p['h']/2 - e,
           p['x'] + p['w']/2 + e, p['y'] + p['h']/2 + e)
    if is_top: cv_top.rect(*box)
    if is_bot: cv_bot.rect(*box)

cv_top.write(); cv_bot.write()
print('Coverlay written')

# ---------- 3) 背面局部补强（Stiffener）----------
# 补强区：U1 (10x10 QFN) / U2 C6 (QFN) / 晶振 Y1；天线投影区（右上 x>121,y<108）禁补强
st = G("Stiffener_Bot", "User,Stiffener")
# U1 QFN-104 本体 108.5~118.5 / 103~113，外扩 0.5mm
# U2 pad 范围 120.75~124.25 / 101.5~106.5，外扩 0.4mm
# 晶振区需在实物上核对；此处仅按丝印预留，不强制
stiff = [
    ("U1", 108.0, 102.5, 119.0, 113.5),
    ("U2", 120.3, 101.1, 124.6, 106.9),
]
for name, x1_, y1_, x2_, y2_ in stiff:
    st.rect(x1_, y1_, x2_, y2_)
st.write()
print('Stiffener written')

# ---------- 4) 天线区标注（Dwgs.User 语义）----------
# 重要：原 V3 并无真实 PCB 天线铜箔，仅有 ANT 网络标号 + "ANT KEEPOUT" 丝印。
# FPC 化后天线必须按 PI 基材（εr≈3.4）重新设计与调谐，本层只标出预留区，
# 不代表天线已完成。此区双面禁铜/禁补强/禁元件。
ant = G("FPC_Antenna_Keepout", "User,AntennaKeepout")
ant.rect(124.7, 100.4, 128.3, 106.0)
ant.write()
print('Antenna keepout written (reserved only, no antenna geometry in source)')

print('OUT:', OUT)
print('files:', len(os.listdir(OUT)))
