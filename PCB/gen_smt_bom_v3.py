# -*- coding: utf-8 -*-
"""从最终 KiCad PCB 自动提取 SMT 贴片清单（BOM + Pick&Place 坐标）。"""
import csv
import os
import re
from collections import OrderedDict

BASE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(BASE, "S3XY_P4_CAN_v3.kicad_pcb")
X0, Y0 = 100.0, 140.0  # 板框左上 (100,100)，KiCad Y 向下；PnP 原点取左下，Y 向上

# 非贴片件（安装孔/半孔连接器/电池触点/测试点）默认位号与工艺
NON_SMT = {
    "MountingHole:MountingHole_3.2mm_M3": ("MH", "NPTH 机械孔"),
    "Connector:8xCastellated":             ("P",  "手工焊 半孔"),
    "Battery:Contacts":                    ("BT", "手工焊 触点"),
    "TestPoint:Oval2":                     ("TP", "测试点"),
}

# 元件值推断说明（截图无法读出真实值，按功能给出待确认值）
VALUE_NOTE = {
    "ESP32-P4": "ESP32-P4 裸芯片 QFN-104 10x10mm（官方封装，乐鑫 KiCad 库）",
    "ESP32-C6": "ESP32-C6 协处理器 QFN-16（按固件仓库推断）",
    "100n":     "100 nF 0402 去耦（推断）",
    "40MHz": "40 MHz ±10ppm 主晶振（官方要求）",
    "W25Q256JVS": "32MB Quad SPI Flash（官方要求外挂，推断型号）",
    "ETA3485": "外部 DCDC（官方验证型号，驱动 VDD_HP）",
    "2.2uH": "DCDC 功率电感（推断值）",
    "12pF": "晶振负载电容（需按实测调）",
    "499k": "DCDC 反馈电阻（官方 v3.0 要求 499k）",
    "1uF": "CHIP_PU 复位电容（官方推荐 1uF）",
    "10k":      "10 kΩ 0402（推断）",
    "22p":      "22 pF 0402 晶振负载（推断）",
    "0.1uF":    "100 nF 0402（推断）",
}

with open(PCB, encoding="utf-8") as f:
    txt = f.read()

starts = [m.start() for m in re.finditer(r'\(footprint "', txt)]
parts = []
for i, s in enumerate(starts):
    e = starts[i + 1] if i + 1 < len(starts) else len(txt)
    b = txt[s:e]
    m = re.match(
        r'\(footprint "([^"]+)" \(layer "([^"]+)"\) \(uuid "[^"]+"\) '
        r'\(at (-?[\d.]+) (-?[\d.]+)(?: (-?[\d.]+))?\)', b)
    if not m:
        continue
    fp, layer, x, y, rot = m.group(1), m.group(2), float(m.group(3)), float(m.group(4)), float(m.group(5) or 0)
    ref_m = re.search(r'\(property "Reference" "([^"]+)"', b)
    val_m = re.search(r'\(property "Value" "([^"]+)"', b)
    ref = ref_m.group(1) if ref_m else ""
    val = val_m.group(1) if val_m else ""
    if not ref:
        prefix, _ = NON_SMT.get(fp, ("U", "SMT"))
        ref = prefix + str(sum(1 for p in parts if p["ref"].startswith(prefix)) + 1)
    parts.append(dict(ref=ref, val=val, fp=fp, layer=layer,
                      x=x, y=y, rot=rot,
                      xp=round(x - X0, 3), yp=round(Y0 - y, 3)))

# ---------- Pick & Place ----------
pnp = os.path.join(BASE, "SMT_PickAndPlace_v3.csv")
with open(pnp, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["Ref", "Value", "Footprint", "Layer", "X(mm)", "Y(mm)", "Rotation", "Process"])
    for p in sorted(parts, key=lambda q: (q["fp"], q["ref"])):
        proc = NON_SMT.get(p["fp"], ("", "SMT"))[1]
        w.writerow([p["ref"], p["val"], p["fp"], p["layer"],
                    f'{p["xp"]:.3f}', f'{p["yp"]:.3f}', f'{p["rot"]:.1f}', proc])

# ---------- BOM ----------
groups = OrderedDict()
for p in parts:
    key = (p["fp"], p["val"])
    groups.setdefault(key, []).append(p["ref"])

bom_csv = os.path.join(BASE, "SMT_BOM_v3.csv")
with open(bom_csv, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["Item", "Refs", "Value", "Footprint", "Qty", "Process", "Note"])
    for i, ((fp, val), refs) in enumerate(groups.items(), 1):
        proc = NON_SMT.get(fp, ("", "SMT"))[1]
        note = VALUE_NOTE.get(val, "按功能推断，投板前核对" if proc == "SMT" else "结构件")
        w.writerow([i, ",".join(sorted(refs)), val, fp, len(refs), proc, note])

lines = [
    "# S3XY P4-CAN 28.5×40mm 四层板 — SMT 贴片清单 / BOM",
    "",
    "> 本清单由最终 PCB 文件自动提取。元件取值与网络均为**功能推断**，非原厂 BOM；",
    "> 投板前必须按真板核对（详见 README_对比与说明.txt）。",
    "",
    f"贴片位号合计：**{sum(1 for p in parts if NON_SMT.get(p['fp'], ('','SMT'))[1] == 'SMT')}**；"
    f"结构/非贴片件：**{sum(1 for p in parts if NON_SMT.get(p['fp'], ('','SMT'))[1] != 'SMT')}**；"
    f"总封装：**{len(parts)}**。",
    "",
    "| 项 | 位号 | 值 | 封装 | 数量 | 工艺 | 备注 |",
    "|---|---|---|---|---|---|---|",
]
for i, ((fp, val), refs) in enumerate(groups.items(), 1):
    proc = NON_SMT.get(fp, ("", "SMT"))[1]
    note = VALUE_NOTE.get(val, "按功能推断，投板前核对" if proc == "SMT" else "结构件")
    lines.append(f"| {i} | {', '.join(sorted(refs))} | {val} | {fp} | {len(refs)} | {proc} | {note} |")
lines += [
    "",
    "## Pick & Place 坐标说明",
    "",
    "- 文件：`SMT_PickAndPlace_v3.csv`（CSV，UTF-8 BOM，Excel 可直接打开）",
    "- 原点：板框**左下角**；X 向右为正，Y 向上为正；单位 mm。",
    "- KiCad 原始坐标：板框左上角 (100,100)，Y 向下；转换式 `X = x - 100`，`Y = 140 - y`。",
    "- Rotation 为 KiCad 封装角度（逆时针），贴片机如采用顺时针请取负角。",
    "- 层：全部为 F.Cu 顶层贴片；无 B.Cu 贴片件。",
    "",
]
with open(os.path.join(BASE, "SMT_BOM_v3.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"封装 {len(parts)} 个，写入 {pnp} / {bom_csv} / SMT_BOM_v3.md")
for p in sorted(parts, key=lambda q: q["ref"]):
    print(f'  {p["ref"]:>5}  {p["val"]:<12} {p["fp"]:<48} ({p["xp"]:7.3f},{p["yp"]:7.3f}) rot={p["rot"]:.0f}')
