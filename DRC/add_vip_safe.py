# -*- coding: utf-8 -*-
"""VIP 试验 B：只在经验证不引入短路的 3 个焊盘打 VIP（R2.2/C21.2/U7.8）。"""
import json, pcbnew
b = pcbnew.LoadBoard('_drc_fixed.kicad_pcb')
gnd = b.FindNet('GND')
targets = [('C21','2'),('U7','8'),('R2','2')]
def mm(v): return pcbnew.FromMM(v)
for ref, pn in targets:
    f = b.FindFootprintByReference(ref)
    pad = next((p for p in f.Pads() if p.GetNumber()==pn), None)
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pad.GetPosition())
    v.SetWidth(mm(0.4)); v.SetDrill(mm(0.2))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(gnd); b.Add(v)
    print('VIP', ref, pn)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard('_drc_vip_safe.kicad_pcb', b)
d = json.load(open('_drc_fixed.kicad_pro', encoding='utf-8'))
d['board']['design_settings']['rules']['min_via_diameter'] = 0.4
d['board']['design_settings']['rules']['min_via_annular_width'] = 0.1
json.dump(d, open('_drc_vip_safe.kicad_pro','w',encoding='utf-8'), indent=2, ensure_ascii=False)
print('saved')
