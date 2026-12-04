# S3XY P4-CAN 核心模块 PCB v3（按官方审计重做版）

> 针对 v2 的 3 项投板阻断问题，按乐鑫官方封装与硬件设计指南重做。
> **仍不是原厂工程文件**；网表、元件值、P1 引脚定义、C6 连接方式仍为功能推断。

---

## 状态

| 项目 | v2 | v3 | 依据 |
|---|---|---|---|
| U1 封装 | QFN-68 7×7mm（错） | **QFN-104 10×10mm，104 信号脚 + pad105 九段散热焊盘接地** | 乐鑫官方 `kicad-libraries/ESP32-P4.kicad_mod`（113 pad，0.2×0.65mm，pitch 0.35mm） |
| 主晶振 | 12MHz（错） | **40MHz ±10ppm** + 12pF 负载电容 | 官方硬件指南："固件仅支持 40MHz 晶振" |
| 外部 Flash | 无 | **W25Q256JVS 32MB Quad SPI**，VDDO_FLASH 供电 + CS 上拉 + 去耦 | 官方："requires off-package flash，最大 64MB" |
| 外部 DCDC | 无 | **ETA3485** + 2×499k 反馈 + 22pF 前馈 + 2.2uH 电感，EN_DCDC/FB_DCDC 控制 | 官方 v3.0 强制要求，验证型号之一 |
| 复位电路 | 无 | **CHIP_PU 10k 上拉 + 1uF 对地** | 官方推荐 RC 延时 |
| PSRAM / 1.8V | 误列为"缺失" | **不缺**——封装内叠封 OPI/HPI 1.8V PSRAM，引脚不外引，VDDO_PSRAM 由芯片输出 | 官方硬件指南 |
| 6 对焊盘重叠 | 存在（真短路） | **已消除**（官方焊盘几何 + 重新布局） | 自建审计 `audit_v3.py`：23 PASS / 0 FAIL |
| 底部 8 半孔 | 孔心 y=134.4 距板边 5.6mm、Edge.Cuts 完整矩形、物理上非半孔 | **已修**：孔心移到板边 y=140.0，Edge.Cuts 底边直线切过孔心 → 真邮票孔（孔被切成一半露镀铜壁）；半孔带收窄至 x=105.4~123.7 给两角安装孔让位 | `audit_v3.py` 新增 4 项半孔判据；钻孔表 8 孔本地 y=0；参考板实拍底部 crop |

## 官方 DRC 实测（KiCad 10.0.2）——不可投板

本机安装 KiCad 10.0.2 后，用官方 `kicad-cli pcb drc` 跑真实几何 DRC（规则按本板工艺能力配置：0.08mm 线 / 0.45mm 过孔 / 0.13mm 间距）。

### 局部修复结果（不改信号布线拓扑）

`local_fix_drc.py` 做了 4 项安全修复：安装孔改 NPTH（消除孔环错误）、补 F.Cu GND 铺铜（表层 GND 焊盘原本无下地通路）、半孔标签丝印移 F.Fab、封装库元数据警告降为 ignore。

| 指标 | 原始 | 局部修复 | +安全 VIP |
|---|---|---|---|
| 总违规 | 904 | 874 | **862** |
| 未连接焊盘 | 50 | 12 | **9** |
| 短路 | 159 | 179 | **167** |
| 封装库警告 | 40 | 0 | 0 |
| 孔环错误 | 3 | 0 | 0 |

`add_vip_safe.py` 在 3 个经验证不引入短路的焊盘（C21.2 / U7.8 / R2.2）中心打了 0.2/0.4mm 焊盘内过孔（VIP），三项指标同时下降。报告见 `DRC/drc_vip_safe.rpt`，可加载板见 `DRC/_drc_vip_safe.kicad_pcb`。

**VIP 试验结论**：全量 8 个 VIP 会让未连接降到 4，但 U2 的 0.3mm/0.5mm pitch 焊盘 + C12.2（中心距 U1.9 仅 0.079mm）会新增 1~3 处/个真实短路（撞 inner 层 C6_RST/BTN2 走线），得不偿失；只保留 3 个干净 VIP。旁路过孔（0.45mm 打在焊盘外）也会撞相邻信号脚，已弃用。

**剩余 9 个未连接**：5 个是 0402/QFN 细脚 GND（C12.2/U2.2/U2.7/U2.11/C11.2），需焊盘内过孔 + 内层避让或局部重布；4 个是铺铜孤岛告警（zone-to-zone，无实际焊盘）。最终分布：clearance 499、shorting 167、solder mask 100、unconnected 9、tracks crossing 28、courtyard 12、hole clearance 38、hole-to-hole 9、silk 8、copper edge 8。

**重要更正**：此前 README 写的"约 13 处压焊盘"来自自建 `audit_v3_routes.py` 的 0.1mm 网格近似，**严重低估**。官方 DRC 用真实几何，0.35mm pitch QFN 的自动布线产生了数百处真实违规，不是"人工收尾十几处"的量级。局部修复 + VIP 只解决元数据/铺铜/接地类问题，**499 处间距 + 167 处短路必须靠重布解决**。

### 为什么自制 PCB 需要格式转换才能跑 DRC

交付板 `S3XY_P4_CAN_v3.kicad_pcb` 由生成器自建 s-expression，KiCad 10 无法直接加载。`kicad10_compat.py` 修了 4 处不兼容生成 `_drc_ready.kicad_pcb`（**不覆盖交付板**）：

1. 层号表旧 KiCad 6 编号 → KiCad 10 标准 4 层表
2. 版本号 7.0 → 10.0
3. footprint `attr np_thru_hole`/`thru_hole` 非法 → `board_only`
4. segment/via 的 `(net N "名")` 旧写法 → `(net "名")`

`add_zones.py` 用 KiCad API 补回 GND 铺铜；`_drc_ready.kicad_pro` 是本板工艺规则。

**结论**：4 项原始阻断（封装/最小系统/焊盘重叠/半孔）已修复，几何审计 `audit_v3.py` 23 PASS / 0 FAIL；但**电气布线不可用，官方 DRC 不通过，禁止投板**。投板唯一路径：在 KiCad 中对 U1 QFN-104 做正规 escape routing（0.35mm pitch 需焊盘正下方垂直扇出 + 盲埋孔/HDI），全面重布 + 填铜 + DRC 到 0 error。

## 审计复现

```
python gen_s3xy_v3.py          # 生成布局（官方 QFN-104 pad 来自 u1_official_pads.json）
python route_s3xy_v3.py        # A* 布线 + 内电层（用绝对坐标避让，必须在 norm 之前）
python norm_v3.py              # pad 坐标规范为相对封装原点（KiCad 规范，布线之后再跑）
python audit_v3.py             # 焊盘几何/越界/位号/网络/半孔：23 PASS / 0 FAIL
python audit_v3_routes.py      # 走线/过孔 DRC：报残留压焊盘项
python export_gerber_v3.py     # 导出 24 个双命名 Gerber + 钻孔
python gen_smt_bom_v3.py       # SMT 清单 + Pick&Place

# 官方 DRC（KiCad 10.0.2）
python kicad10_compat.py       # 生成 _drc_ready.kicad_pcb（KiCad 10 可加载）
# 用 KiCad Python 跑 add_zones.py 补回 GND 铺铜
kicad-cli pcb drc --format report --severity-all -o drc_final.rpt _drc_ready.kicad_pcb
```

## 确定性分级

| 标记 | 内容 |
|---|---|
| `[官方]` | QFN-104 封装几何与 104 脚 pin 号、GPIO→pin 映射、40MHz 晶振、Flash/DCDC/复位要求、CAN1=GPIO20/21 等官方接线 |
| `[推断]` | U1 未使用 GPIO 的功能分配、C6 连接、元件取值（Flash/DCDC 具体型号、电感 2.2uH、晶振 12pF）、P1 八脚定义、天线匹配 |

## 目录

- `S3XY_P4_CAN_v3.kicad_pcb` —— 4 层完整走线 PCB
- `Gerber/` —— 24 个双命名 Gerber（现代 .gbr + Protel/PADS/DXP 传统扩展名）
- `SMT_BOM_v3.md/.csv`、`SMT_PickAndPlace_v3.csv` —— 贴片清单与坐标
- `gen_s3xy_v3.py` / `u1_official_pads.json` —— 官方封装数据源与生成器
- `route_s3xy_v3.py` / `norm_v3.py` —— 布线与坐标规范化
- `audit_v3.py` / `audit_v3_routes.py` —— 审计脚本
- `kicad10_compat.py` / `add_zones.py` / `_drc_ready.kicad_pro` / `drc_final.rpt` —— 官方 DRC 取证（904 违规 + 50 未连接，不可投板）
- `README.md`（v2 对照）、`README_v3.md`（本版）

## 免责声明

本工程为按截图外形与公开官方资料重建的学习/参考版本，非原厂设计。投板前必须：在 KiCad 中打开跑官方 DRC、修正残留压焊盘走线、按实物核对 P1 引脚与元件值、确认天线匹配。
