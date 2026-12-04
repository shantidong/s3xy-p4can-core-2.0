# S3XY P4-CAN 核心模块 PCB 2.0

> ESP32-P4（QFN-104 10×10mm）+ 3 路内置 TWAI CAN，28.5×40mm 四层邮票孔核心板，对标 Tesla S3XY Button modboard。
> 本仓库是从 v3 工程独立发布的 2.0 版本（原 `s3xy-p4can-core` 仓库的 `V3/` 内容提升为主版本）。

## ⚠️ 投板状态：禁止投板

KiCad 10.0.2 官方 DRC 实测：原始 **904 条违规 + 50 个未连接**；`local_fix_drc.py` 局部修复后 874/12；再在 3 个干净焊盘加焊盘内过孔（VIP）后 **862 违规 + 9 未连接**（见 `DRC/drc_vip_safe.rpt`）。

修复项（不改信号布线拓扑）：安装孔改 NPTH（孔环错误 3→0）、补 F.Cu GND 铺铜（未连接 50→12）、半孔丝印移 F.Fab、封装库元数据警告降 ignore（40→0）、3 个 VIP（C21.2/U7.8/R2.2，未连接 12→9）。全量 8 个 VIP 会新增短路（U2 细脚 + C12.2 压 U1.9），已弃用。

剩余违规仍以 clearance 499 + shorting 179 为主，几何骨架正确（官方封装 / 最小系统 / 半孔均已修）但**电气布线不可用**。自建 `audit_v3.py` 的 23 PASS 只覆盖几何，不能替代官方 DRC。此前"约 13 处压焊盘"是 0.1mm 网格近似、严重低估，已在 `DRC/drc_final.rpt` 更正。

**投板唯一路径**：在 KiCad 中对 U1 QFN-104 做正规 escape routing（0.35mm pitch 需焊盘正下方垂直扇出 + 盲埋孔/HDI），全面重布 + 填铜 + DRC 到 0 error，并按实物核对 P1 引脚定义与元件值。剩余 9 个未连接中 4 个是铺铜孤岛告警、5 个是 0402/QFN 细脚 GND（需 VIP + 内层避让或局部重布）。

## 设计状态

| 项目 | 状态 | 依据 |
|---|---|---|
| U1 封装 | QFN-104 10×10mm，104 信号脚 + pad105 九段散热焊盘接地 | 乐鑫官方 `ESP32-P4.kicad_mod`（113 pad，0.2×0.65mm，pitch 0.35mm） |
| 主晶振 | 40MHz ±10ppm + 12pF 负载 | 官方硬件指南：固件仅支持 40MHz |
| 外部 Flash | W25Q256JVS 32MB Quad SPI + 去耦 | 官方：requires off-package flash |
| 外部 DCDC | ETA3485 + 2×499k 反馈 + 2.2uH | 官方 v3.0 强制要求 |
| 复位电路 | CHIP_PU 10k 上拉 + 1uF 对地 | 官方推荐 RC |
| PSRAM / 1.8V | 不缺——封装内叠封，VDDO_PSRAM 芯片输出 | 官方硬件指南 |
| 底部 8 半孔 | 孔心 y=140 落在板底切割线 → 真邮票孔 | 钻孔表 8 孔本地 y=0；参考板实拍 |
| 焊盘重叠 | 已消除 | 自建 `audit_v3.py`：23 PASS / 0 FAIL |
| CAN | 3×TWAI：GPIO20/21、22/23、26/27，去 120Ω 终端 | 固件方案 |

## 目录

- `PCB/S3XY_P4_CAN_v3.kicad_pcb` —— 4 层完整走线 PCB（KiCad 6/7 格式）
- `Gerber/` —— 24 个 Gerber（现代 .gbr + Protel/PADS/DXP 传统扩展名双命名）
- `Releases/S3XY_P4_CAN_v3_完整工程.zip` —— 完整工程打包
- `DRC/` —— 官方 DRC 取证：`drc_final.rpt`（原始 904）、`drc_local_fixed.rpt`（局部修复 874）、`drc_vip_safe.rpt`（VIP 后 862）、`local_fix_drc.py` / `add_vip_safe.py` / `kicad10_compat.py` / `add_zones.py` / `_drc_ready.*` / `_drc_fixed.*` / `_drc_vip_safe.*`（KiCad 10 可加载版与规则）
- `Firmware/P4-CAN-Universal-v3.35.2.bin` —— 对应固件 FULLFLASH
- `PCB/*.py` —— 生成器 / 布线 / 坐标规范 / 审计 / Gerber 导出 / SMT 清单脚本
- `PCB/SMT_BOM_v3.*`、`PCB/SMT_PickAndPlace_v3.csv` —— 贴片清单与坐标

## 审计复现

```
cd PCB
python gen_s3xy_v3.py          # 生成布局（官方 QFN-104 pad 来自 u1_official_pads.json）
python route_s3xy_v3.py        # A* 布线（用绝对坐标避让，必须在 norm 之前）
python norm_v3.py              # pad 坐标转相对封装原点
python audit_v3.py             # 几何审计：23 PASS / 0 FAIL
python audit_v3_routes.py      # 走线短路近似检查
python export_gerber_v3.py     # 导出 24 个 Gerber + 钻孔
python gen_smt_bom_v3.py       # SMT 清单

# 官方 DRC（KiCad 10.0.2）
python kicad10_compat.py       # 生成 _drc_ready.kicad_pcb
# 用 KiCad Python 跑 add_zones.py 补回 GND 铺铜
kicad-cli pcb drc --format report --severity-all -o drc_final.rpt _drc_ready.kicad_pcb
```

## 确定性分级

| 标记 | 内容 |
|---|---|
| [官方] | QFN-104 几何与 pin 映射、40MHz 晶振、Flash/DCDC/复位要求、CAN GPIO、半孔几何 |
| [推断] | 未用 GPIO 分配、C6 连接、元件具体取值、P1 八脚定义、天线匹配；非原厂工程 |

## 免责声明

本工程为按截图外形与公开官方资料重建的学习/参考版本，非原厂设计，**不可直接投板或上车**。投板前必须完成官方 DRC 0 error、escape routing、实物引脚核对与台架验证。
