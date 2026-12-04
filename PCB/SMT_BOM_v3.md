# S3XY P4-CAN 28.5×40mm 四层板 — SMT 贴片清单 / BOM

> 本清单由最终 PCB 文件自动提取。元件取值与网络均为**功能推断**，非原厂 BOM；
> 投板前必须按真板核对（详见 README_对比与说明.txt）。

贴片位号合计：**35**；结构/非贴片件：**5**；总封装：**40**。

| 项 | 位号 | 值 | 封装 | 数量 | 工艺 | 备注 |
|---|---|---|---|---|---|---|
| 1 | MH1, MH2, MH3 | MH | MountingHole:MountingHole_3.2mm_M3 | 3 | NPTH 机械孔 | 结构件 |
| 2 | J1 | S3XY-8P | Connector:8xCastellated | 1 | 手工焊 半孔 | 结构件 |
| 3 | BT1 | BAT | Battery:Contacts | 1 | 手工焊 触点 | 结构件 |
| 4 | U1 | ESP32-P4 | Espressif:ESP32-P4 | 1 | SMT | ESP32-P4 裸芯片 QFN-104 10x10mm（官方封装，乐鑫 KiCad 库） |
| 5 | X1 | 40MHz | Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm | 1 | SMT | 40 MHz ±10ppm 主晶振（官方要求） |
| 6 | C20, C21 | 12pF | Capacitor_SMD:C_0402_1005Metric | 2 | SMT | 晶振负载电容（需按实测调） |
| 7 | U3 | W25Q256JVS | Package_SO:SOIC-8_3.9x4.9mm_P1.27mm | 1 | SMT | 32MB Quad SPI Flash（官方要求外挂，推断型号） |
| 8 | C1, C10, C11, C12, C2, C3, C30, C4, C5, C6, C7, C8, C9 | 100n | Capacitor_SMD:C_0402_1005Metric | 13 | SMT | 100 nF 0402 去耦（推断） |
| 9 | R1, R2, R3, R30, R40 | 10k | Resistor_SMD:R_0402_1005Metric | 5 | SMT | 10 kΩ 0402（推断） |
| 10 | U8 | ETA3485 | Package_SO:SOIC-8_3.9x4.9mm_P1.27mm | 1 | SMT | 外部 DCDC（官方验证型号，驱动 VDD_HP） |
| 11 | R31, R32 | 499k | Resistor_SMD:R_0402_1005Metric | 2 | SMT | DCDC 反馈电阻（官方 v3.0 要求 499k） |
| 12 | C31 | 22pF | Capacitor_SMD:C_0402_1005Metric | 1 | SMT | 按功能推断，投板前核对 |
| 13 | L1 | 2.2uH | Inductor_SMD:L_0805_2012Metric | 1 | SMT | DCDC 功率电感（推断值） |
| 14 | U2 | ESP32-C6 | QFN:QFN-16_4x4mm_P0.5mm | 1 | SMT | ESP32-C6 协处理器 QFN-16（按固件仓库推断） |
| 15 | U10, U11, U9 | SN65HVD230 | Package_SO:SOIC-8_3.9x4.9mm_P1.27mm | 3 | SMT | 按功能推断，投板前核对 |
| 16 | U7 | Buck5V | Package_SO:SOIC-8_3.9x4.9mm_P1.27mm | 1 | SMT | 按功能推断，投板前核对 |
| 17 | U6 | AMS1117-3.3 | Package_TO_SOT_SMD:SOT-223-3_TabPin2 | 1 | SMT | 按功能推断，投板前核对 |
| 18 | C40 | 1uF | Capacitor_SMD:C_0402_1005Metric | 1 | SMT | CHIP_PU 复位电容（官方推荐 1uF） |

## Pick & Place 坐标说明

- 文件：`SMT_PickAndPlace_v3.csv`（CSV，UTF-8 BOM，Excel 可直接打开）
- 原点：板框**左下角**；X 向右为正，Y 向上为正；单位 mm。
- KiCad 原始坐标：板框左上角 (100,100)，Y 向下；转换式 `X = x - 100`，`Y = 140 - y`。
- Rotation 为 KiCad 封装角度（逆时针），贴片机如采用顺时针请取负角。
- 层：全部为 F.Cu 顶层贴片；无 B.Cu 贴片件。
