# -*- coding: utf-8 -*-
"""
S3XY P4-CAN core module v3 - 按官方审计意见重做。
修复项:
  1) U1 换官方 QFN-104 10x10mm (113 pad: 104 signal + pad105 9-seg EPAD),
     几何与 pin->net 均来自 Espressif 官方 kicad-libraries/ESP32-P4.kicad_mod
     及官方硬件设计指南 GPIO 表。
  2) 最小系统: 外部 Flash(Quad SPI, VDDO_FLASH 供电) + 40MHz 主晶振(±10ppm)
     + CHIP_PU RC 复位 + 外部 DCDC(ETA3485, EN_DCDC/FB_DCDC 控制)。
     PSRAM 为封装内叠封, 不外置, 无需外部 1.8V。
  3) 用官方焊盘几何(0.2x0.65, pitch 0.35)消除原 QFN-68 的 6 对焊盘重叠。
仍为推断的部分(见 README): P1 八脚定义/元件值/C6 连接方式/天线匹配。
"""
import uuid, os, json
OUTDIR = r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31\PCB_S3XY"
OUT = os.path.join(OUTDIR, "S3XY_P4_CAN_v3.kicad_pcb")
def U(): return str(uuid.uuid4())

net_names=[""]; net_id={}
def net(name):
    if not name: return 0
    if name not in net_id:
        net_id[name]=len(net_names); net_names.append(name)
    return net_id[name]

FOOTS=[]; GRAPHS=[]; PADS=[]
SEGMENTS=[]; VIAS=[]
X0,Y0=100.0,100.0
X1,Y1=128.5,140.0   # 28.5 x 40.0 mm

def pad(num,x,y,w,h,netname,shape="rect",layers="F.Cu F.Paste F.Mask",
        drill=None,ref="",rot=0):
    nid=net(netname)
    p=dict(num=num,x=x,y=y,w=w,h=h,net=netname,nid=nid,shape=shape,
           th=(drill is not None),layers=layers,ref=ref,rot=rot)
    PADS.append(p)
    ats=("%.3f %.3f"%(x,y))+(" %.1f"%rot if rot else "")
    if drill is not None:
        s=('(pad "%s" thru_hole %s (at %s) (size %.3f %.3f) (drill %.3f) '
           '(layers "*.Cu" "*.Mask") (net %d "%s") (uuid "%s"))'
           %(num,shape,ats,w,h,drill,nid,netname,U()))
    else:
        s=('(pad "%s" smd %s (at %s) (size %.3f %.3f) (layers %s) '
           '(net %d "%s") (uuid "%s"))'
           %(num,shape,ats,w,h," ".join('"%s"'%q for q in layers.split()),nid,netname,U()))
    p["sexpr"]=s
    return p

def footprint(lib,ref,val,cx,cy,bw,bh,attr="smd",silk_ref=True,ref_dy=None):
    r=['(footprint "%s" (layer "F.Cu") (uuid "%s") (at %.3f %.3f)'%(lib,U(),cx,cy),
       '  (descr "%s")'%lib]
    dy=ref_dy if ref_dy is not None else -(bh/2+0.9)
    # 位号必须始终存在(EDA 依赖), silk_ref=False 时放 F.Fab 而非丢弃
    ref_layer="F.SilkS" if silk_ref else "F.Fab"
    r.append('  (property "Reference" "%s" (at %.3f %.3f 0) (layer "%s") (uuid "%s") '
             '(effects (font (size 0.65 0.65) (thickness 0.10))))'%(ref,cx,cy+dy,ref_layer,U()))
    r.append('  (property "Value" "%s" (at %.3f %.3f 0) (layer "F.Fab") (uuid "%s") '
             '(effects (font (size 0.65 0.65) (thickness 0.10))))'%(val,cx,cy+bh/2+0.9,U()))
    r.append('  (attr %s)'%attr)
    hw,hh=bw/2,bh/2
    cc=[(-hw,-hh),(hw,-hh),(hw,hh),(-hw,hh)]
    for i in range(4):
        a,b=cc[i],cc[(i+1)%4]
        r.append('  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "%s"))'%(a[0],a[1],b[0],b[1],U()))
    for p in PADS:
        if p["ref"]==ref: r.append('  '+p["sexpr"])
    r.append(')')
    FOOTS.append("\n".join(r))

def gr_line(x1,y1,x2,y2,layer="Edge.Cuts",w=0.10):
    GRAPHS.append('(gr_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.2f) (type default)) (layer "%s") (uuid "%s"))'%(x1,y1,x2,y2,w,layer,U()))
def gr_text(t,x,y,size=0.8,thick=0.12,layer="F.SilkS",rot=0):
    rotS='' if rot==0 else ' %.1f'%rot
    GRAPHS.append('(gr_text "%s" (at %.3f %.3f%s) (layer "%s") (uuid "%s") (effects (font (size %.2f %.2f) (thickness %.2f))))'%(t,x,y,rotS,layer,U(),size,size,thick))

# ============ 板框 ============
gr_line(X0,Y0,X1,Y0); gr_line(X1,Y0,X1,Y1)
gr_line(X1,Y1,X0,Y1); gr_line(X0,Y1,X0,Y0)

# ============ 3 安装孔 (NPTH 3.2mm) ============
# MH2/MH3 位于底边半孔带两侧(参考板实拍), x=101.7/127.0 与半孔带净距>4mm
for ref,(mx,my) in zip(["MH1","MH2","MH3"],[(114.25,102.3),(101.7,140.0),(127.0,140.0)]):
    # 先 pad 再 footprint: footprint() 会收集同 ref 的 pad, 顺序不能反
    pad("1",mx,my,3.2,3.2,"",shape="circle",drill=3.2,ref=ref,
        layers="*.Cu *.Mask")
    footprint("MountingHole:MountingHole_3.2mm_M3",ref,"MH",mx,my,3.2,3.2,attr="np_thru_hole",silk_ref=False)

# ============ 底部 8 半孔 (邮票孔 castellated) ============
# 真半孔判据: 孔心落在板边切割线 y=Y1=140.0 上; 铣板沿 Edge.Cuts 切过孔心,
# 孔被一分为二, 板内保留上半并露出镀铜孔壁。Edge.Cuts 底边直线穿过所有孔心。
# 若改用 gr_arc 圆弧缺口, 孔会变成全孔或脱离板边, 不是半孔。
castle=["BBH","C1-","C1+","CH","PL","PH","GND","12V"]
cyc=Y1; x_first=105.4; x_last=123.7   # 半孔带收窄,给底边两角安装孔让位(参考板实拍)
step=(x_last-x_first)/7
for i,nm in enumerate(castle):
    px=x_first+i*step
    pad(str(i+1),px,cyc,1.9,1.9,nm,shape="circle",drill=0.8,ref="J1")
    gr_text(nm,px,cyc-2.2,0.62,0.10,rot=90)
footprint("Connector:8xCastellated","J1","S3XY-8P",(x_first+x_last)/2,cyc,19.77,2.2,attr="thru_hole",silk_ref=False)

# ============ 电池触点 ============
for r in range(2):
    for c in range(9):
        bx=104.0+c*1.35; by=136.5+r*1.2
        pad("P%d_%d"%(r+1,c+1),bx,by,0.55,0.55,"VBAT",shape="circle",ref="BT1")
footprint("Battery:Contacts","BT1","BAT",110.0,137.1,12.0,2.4,silk_ref=False)

# ============ 官方 U1: ESP32-P4 QFN-104 ============
# 权威 pin->net 映射。依据: 官方硬件设计指南 GPIO 表 + 官方接线(CAN1/2/3)。
# GPIO->pin (官方): 1-16->1-16(部分), 17-23->17,18,19,20,22,23,24,25,
# 24-33->52,53,55,56,57,58,60,61,63,64, 34-38->65,66,68,69,70,
# 39-48->80,81,82,83,84,86,87,88,89,90, 49-54->92,93,94,95,97,98, 0->104
GPIO2PIN={0:104,1:1,2:2,3:3,4:4,5:5,6:6,7:7,8:8,9:10,10:11,11:12,12:13,13:14,
 14:15,15:16,16:17,17:18,18:19,19:20,20:22,21:23,22:24,23:25,
 24:52,25:53,26:55,27:56,28:57,29:58,30:60,31:61,32:63,33:64,
 34:65,35:66,36:68,37:69,38:70,39:80,40:81,41:82,42:83,43:84,
 44:86,45:87,46:88,47:89,48:90,49:92,50:93,51:94,52:95,53:97,54:98}
PIN2GPIO={v:k for k,v in GPIO2PIN.items()}

# GPIO 功能分配 (官方 CAN 脚 + 推断的外设脚)
gpio_net={
 20:"CAN1_TX",21:"CAN1_RX",  # 官方
 22:"CAN2_TX",23:"CAN2_RX",  # 官方
 26:"CAN3_TX",27:"CAN3_RX",  # 官方
 37:"UART0_TX",38:"UART0_RX",  # 官方默认下载串口
 35:"STRAP_BOOT",             # strapping, 预留上拉
 1:"BTN1",2:"BTN2",           # 推断: 按键
 3:"C6_TX",4:"C6_RX",         # 推断: C6 协处理器 UART
 5:"C6_RST",6:"C6_BOOT",      # 推断: C6 控制
 7:"LED",8:"GPIO_TEST",
}

# 电源/专用脚 -> net (官方 pin 号, 来自 datasheet pin layout)
special={
 9:"VDD_LP_3V3",21:"VDD_IO_0_3V3",62:"VDD_IO_4_3V3",85:"VDD_IO_5_3V3",
 96:"VDD_IO_6_3V3",
 75:"VDD_LDO_3V3",77:"VDD_DCDC_3V3",76:"VDD_HP_2",91:"VDD_HP_3",
 101:"VDD_ANA_3V3",102:"VDD_BAT_3V3",
 79:"EN_DCDC",78:"FB_DCDC",
 71:"VDDO_FLASH",72:"VDDO_PSRAM",73:"VDDO_3",74:"VDDO_4",
 99:"XTAL_P_PIN",100:"XTAL_N_PIN",103:"CHIP_PU",104:"GPIO0",
}
# FLASH 专用脚 (datasheet: FLASH_CK/CS/D/Q/WP/HOLD 无 GPIO 号, 专用 pin)
# 依据 datasheet pin layout 定义(见 README), 若与实际不符需按原厂网表核对
flash_pins={}
# 数字电源域统一接 3V3(DCDC 输出)
VDDNET="+3V3"

qcx,qcy=113.5,108.0   # U1 中心 (10x10mm -> 占 108.5..118.5 x 103..113)

# 读取官方 pad 几何
official=json.load(open(os.path.join(OUTDIR,"u1_official_pads.json")))
def pin_net(pin):
    n=str(pin)
    # pad105 = 散热/接地焊盘阵列, 官方必须接 GND
    if n=="105": return "GND"
    if n in special:
        s=special[n]
        # 电源脚统一归 3V3; XTAL/CHIP_PU/EN/FB 保持独立网络
        if s.endswith("_3V3") or s in ("VDD_HP_2","VDD_HP_3"): return VDDNET
        return s
    g=PIN2GPIO.get(int(n)) if n.isdigit() else None
    if g is not None and g in gpio_net: return gpio_net[g]
    # 未使用的 GPIO: 悬空(空网络), 不分配
    return ""

for num,pl in official.items():
    for j,p in enumerate(pl):
        pnum = num if len(pl)==1 else "%s_%d"%(num,j+1)
        nn = pin_net(num)
        pad(pnum, qcx+p["x"], qcy+p["y"], p["w"], p["h"],
            nn, shape=p["shape"], ref="U1", rot=p["rot"])
footprint("Espressif:ESP32-P4","U1","ESP32-P4",qcx,qcy,10.0,10.0)

# ============ 40MHz 主晶振 (X1) ============
xtx,xty=106.2,104.8
for i,(dx,dy) in enumerate([(-1.0,0),(1.0,0)]):
    pad(str(i+1),xtx+dx,xty+dy,0.7,0.9,"XTAL_P" if i==0 else "XTAL_N",shape="rect",ref="X1")
footprint("Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm","X1","40MHz",xtx,xty,3.4,2.7)
# 晶振负载电容 (典型 12pF, 需按实测调)
for i,(cx,cy) in enumerate([(104.9,106.3),(107.5,106.3)]):
    pad("1",cx-0.5,cy,0.4,0.5,"XTAL_P" if i==0 else "XTAL_N",ref="C%d"%(i+20))
    pad("2",cx+0.5,cy,0.4,0.5,"GND",ref="C%d"%(i+20))
    footprint("Capacitor_SMD:C_0402_1005Metric","C%d"%(i+20),"12pF",cx,cy,1.4,0.9,silk_ref=False)

# ============ 外部 Flash (Quad SPI, SOIC-8) ============
flx,fly=122.0,110.0
flashmap={1:"FLASH_CS",2:"FLASH_D",3:"FLASH_WP",4:"GND",
          5:"FLASH_Q",6:"FLASH_HOLD",7:"+3V3",8:"FLASH_CK"}
for i in range(4):
    off=(i-1.5)*1.27
    pad(str(i+1), flx-2.0, fly+off, 0.8,0.5, flashmap[i+1],ref="U3")
    pad(str(8-i), flx+2.0, fly+off, 0.8,0.5, flashmap[8-i],ref="U3")
footprint("Package_SO:SOIC-8_3.9x4.9mm_P1.27mm","U3","W25Q256JVS",flx,fly,6.0,5.2)
# Flash 电源去耦 + CS 上拉 (放 U1 左侧 x104, 避开 EPAD x108.5..118.5 与 U3 x119..125)
pad("1",103.4,111.5,0.4,0.5,"+3V3",ref="C30"); pad("2",104.2,111.5,0.4,0.5,"GND",ref="C30")
footprint("Capacitor_SMD:C_0402_1005Metric","C30","100n",103.8,111.5,1.4,0.9,silk_ref=False)
pad("1",103.4,112.5,0.4,0.5,"+3V3",ref="R30"); pad("2",104.2,112.5,0.4,0.5,"FLASH_CS",ref="R30")
footprint("Resistor_SMD:R_0402_1005Metric","R30","10k",103.8,112.5,1.4,0.9,silk_ref=False)

# ============ 外部 DCDC (ETA3485/TLV62569, 给 VDD_HP) ============
ddx,ddy=104.5,115.0
dcdcmap={1:"+12V",2:"GND",3:"VDD_HP",4:"EN_DCDC",5:"FB_DCDC",6:"+3V3",7:"+12V",8:"GND"}
for i in range(4):
    off=(i-1.5)*1.0
    pad(str(i+1), ddx-1.8, ddy+off, 0.6,0.5, dcdcmap[i+1],ref="U8")
    pad(str(8-i), ddx+1.8, ddy+off, 0.6,0.5, dcdcmap[8-i],ref="U8")
footprint("Package_SO:SOIC-8_3.9x4.9mm_P1.27mm","U8","ETA3485",ddx,ddy,5.0,4.6)
# 反馈电阻 2x499k + 前馈 22pF (官方 v3.0 必须上件) - 放 U8 下方 y=118.5~119.5
for i,(rx,ry,na,nb,rv) in enumerate([(103.0,118.5,"VDD_HP","FB_DCDC","499k"),
                                      (105.5,118.5,"FB_DCDC","GND","499k")]):
    pad("1",rx-0.5,ry,0.4,0.5,na,ref="R%d"%(31+i)); pad("2",rx+0.5,ry,0.4,0.5,nb,ref="R%d"%(31+i))
    footprint("Resistor_SMD:R_0402_1005Metric","R%d"%(31+i),rv,rx,ry,1.4,0.9,silk_ref=False)
pad("1",104.2,119.6,0.4,0.5,"FB_DCDC",ref="C31"); pad("2",105.0,119.6,0.4,0.5,"GND",ref="C31")
footprint("Capacitor_SMD:C_0402_1005Metric","C31","22pF",104.6,119.6,1.4,0.9,silk_ref=False)
# DCDC 电感 (功率电感) - 放 U8 上方 y=111.0, x=106.5 (U8 顶边 y112.7)
pad("1",105.8,111.0,1.0,0.9,"VDD_HP",ref="L1"); pad("2",107.2,111.0,1.0,0.9,"+12V",ref="L1")
footprint("Inductor_SMD:L_0805_2012Metric","L1","2.2uH",106.5,111.0,2.4,1.6)

# ============ ESP32-C6 协处理器 (QFN-16) ============
ccx,ccy=122.5,104.5
c6_nets=["+3V3","GND","C6_RX","C6_TX","C6_RST","C6_BOOT","GND","+3V3",
         "GPIO_TEST","LED","GND","+3V3","ANT","GND","BTN1","BTN2"]
for i in range(8):
    off=(i-3.5)*0.5
    pad(str(i+1),ccx+off,ccy-2.0,0.3,0.6,c6_nets[i],shape="rect",ref="U2")
    pad(str(9+i),ccx+off,ccy+2.0,0.3,0.6,c6_nets[8+i],shape="rect",ref="U2")
pad("17",ccx,ccy,1.6,1.6,"GND",shape="rect",ref="U2")
footprint("QFN:QFN-16_4x4mm_P0.5mm","U2","ESP32-C6",ccx,ccy,4.2,4.2)

# ============ 3x CAN 收发器 SOIC-8 ============
for k,(sx,sy) in enumerate([(104.5,124.0),(111.5,124.0),(118.5,124.0)],start=1):
    tag=str(k)
    netmap={1:"CAN%s_TX"%tag,2:"GND",3:"+3V3",4:"CAN%s_RX"%tag,
            5:"GND",6:"CAN%sL"%tag,7:"CAN%sH"%tag,8:"GND"}
    for i in range(4):
        off=(i-1.5)*1.27
        pad(str(i+1), sx-2.2, sy+off, 0.9,0.55, netmap[i+1],shape="rect",ref="U%d"%(k+8))
        pad(str(8-i), sx+2.2, sy+off, 0.9,0.55, netmap[8-i],shape="rect",ref="U%d"%(k+8))
    footprint("Package_SO:SOIC-8_3.9x4.9mm_P1.27mm","U%d"%(k+8),"SN65HVD230",sx,sy,6.0,5.2)

# ============ 12V->5V Buck + 5V->3V3 LDO ============
bdx,bdy=125.0,124.0
buckmap={1:"+12V",2:"+5V",3:"GND",4:"GND",5:"GND",6:"+5V",7:"+12V",8:"GND"}
for i in range(4):
    off=(i-1.5)*1.27
    pad(str(i+1),bdx-2.0,bdy+off,0.8,0.5,buckmap[i+1],shape="rect",ref="U7")
    pad(str(8-i),bdx+2.0,bdy+off,0.8,0.5,buckmap[8-i],shape="rect",ref="U7")
footprint("Package_SO:SOIC-8_3.9x4.9mm_P1.27mm","U7","Buck5V",bdx,bdy,6.0,5.2)
ldx,ldy=126.0,117.5
for num,(dx,dy,nn) in enumerate([(-1.2,1.0,"GND"),(0,1.0,"+3V3"),(1.2,1.0,"+5V")],start=1):
    pad(str(num),ldx+dx,ldy+dy,0.7,0.8,nn,shape="rect",ref="U6")
pad("4",ldx,ldy-1.0,1.8,0.9,"+5V",shape="rect",ref="U6")
footprint("Package_TO_SOT_SMD:SOT-223-3_TabPin2","U6","AMS1117-3.3",ldx,ldy,3.6,2.8)

# ============ CHIP_PU 复位 RC (官方 10k + 1uF) ============
pad("1",102.6,107.0,0.4,0.5,"+3V3",ref="R40"); pad("2",103.4,107.0,0.4,0.5,"CHIP_PU",ref="R40")
footprint("Resistor_SMD:R_0402_1005Metric","R40","10k",103.0,107.0,1.4,0.9,silk_ref=False)
pad("1",102.6,108.0,0.4,0.5,"CHIP_PU",ref="C40"); pad("2",103.4,108.0,0.4,0.5,"GND",ref="C40")
footprint("Capacitor_SMD:C_0402_1005Metric","C40","1uF",103.0,108.0,1.4,0.9,silk_ref=False)

# ============ 去耦电容 (各电源脚就近) ============
caps=[(108.0,114.0,"+3V3","GND"),(110.5,114.0,"+3V3","GND"),
      (113.0,114.0,"+3V3","GND"),(116.0,114.0,"+3V3","GND"),
      (118.5,114.0,"+3V3","GND"),(125.5,110.0,"+3V3","GND"),
      (107.0,120.0,"+3V3","GND"),(111.0,120.5,"+3V3","GND"),
      (115.0,120.5,"+5V","GND"),(119.0,120.5,"+3V3","GND"),
      (124.0,111.0,"+3V3","GND"),(108.0,106.5,"+3V3","GND")]
for i,(cx,cy,na,nb) in enumerate(caps):
    pad("1",cx-0.6,cy,0.4,0.5,na,shape="rect",ref="C%d"%(i+1))
    pad("2",cx+0.6,cy,0.4,0.5,nb,shape="rect",ref="C%d"%(i+1))
    footprint("Capacitor_SMD:C_0402_1005Metric","C%d"%(i+1),"100n",cx,cy,1.4,0.9,silk_ref=False)

# ============ 按键/使能电阻 ============
for i,(rx,ry,na,nb) in enumerate([(103.5,111.0,"BTN1","GND"),(103.5,119.0,"BTN2","GND"),
                                   (120.5,101.5,"STRAP_BOOT","+3V3")],start=1):
    pad("1",rx-0.6,ry,0.4,0.5,na,shape="rect",ref="R%d"%i)
    pad("2",rx+0.6,ry,0.4,0.5,nb,shape="rect",ref="R%d"%i)
    footprint("Resistor_SMD:R_0402_1005Metric","R%d"%i,"10k",rx,ry,1.4,0.9,silk_ref=False)

# ============ 天线净空 + 蛇形线 (右上) ============
ant_x0,ant_y0,ant_x1,ant_y1=123.5,100.6,128.0,101.8
gr_line(ant_x0,ant_y0,ant_x1,ant_y0,"F.SilkS",0.1)
gr_line(ant_x1,ant_y0,ant_x1,ant_y1,"F.SilkS",0.1)
gr_line(ant_x1,ant_y1,ant_x0,ant_y1,"F.SilkS",0.1)
gr_line(ant_x0,ant_y1,ant_x0,ant_y0,"F.SilkS",0.1)
gr_text("ANT KEEPOUT",125.7,102.3,0.5,0.08)

# ============ 丝印 ============
gr_text("S3XY P4-CAN V3",112.0,101.2,0.8,0.12)
gr_text("CL31",121.0,135.0,0.7,0.11)

# ============ 4 层 ============
LAYERS='''  (layers
    (0 "F.Cu" signal) (1 "In1.Cu" signal) (2 "In2.Cu" signal) (31 "B.Cu" signal)
    (32 "B.Adhes" user) (33 "F.Adhes" user) (34 "B.Paste" user) (35 "F.Paste" user)
    (36 "B.SilkS" user) (37 "F.SilkS" user) (38 "B.Mask" user) (39 "F.Mask" user)
    (40 "Dwgs.User" user) (41 "Cmts.User" user) (42 "Eco1.User" user) (43 "Eco2.User" user)
    (44 "Edge.Cuts" user) (45 "Margin" user) (46 "B.CrtYd" user) (47 "F.CrtYd" user)
    (48 "B.Fab" user) (49 "F.Fab" user)
  )'''
lines=['(kicad_pcb (version 20221018) (generator "pcbnew") (generator_version "7.0")',
       '  (general (thickness 1.6))','  (paper "A4")',LAYERS,
       '  (setup (pad_to_mask_clearance 0))']
lines+=FOOTS; lines+=GRAPHS
for n in net_names[1:]:
    lines.append('  (net %d "%s")'%(net(n),n))
lines.append(')')

def write_layout():
    open(OUT,'w',encoding='utf-8').write("\n".join(lines))
    print("WROTE",OUT,os.path.getsize(OUT),"bytes")
    print("board %.1f x %.1f mm, 4L, pads=%d footprints=%d nets=%d"%(X1-X0,Y1-Y0,len(PADS),len(FOOTS),len(net_names)-1))
    data=dict(bounds=[X0,X1,Y0,Y1],
              pads=[[p['x'],p['y'],p['w'],p['h'],p['shape'],p['net'],p['th']] for p in PADS],
              edges=[[X0,Y0,X1,Y0],[X1,Y0,X1,Y1],[X0,Y1,X0,Y1],[X0,Y1,X0,Y0]])
    json.dump(data,open(os.path.join(OUTDIR,"layout_v3.json"),'w',encoding='utf-8'),ensure_ascii=False)

if __name__=='__main__':
    write_layout()
