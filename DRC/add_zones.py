# -*- coding: utf-8 -*-
"""在 _drc_ready 板上用 KiCad API 加 GND 内电层铺铜并填充，消除 GND 未连接假象。"""
import pcbnew
b = pcbnew.LoadBoard('_drc_ready.kicad_pcb')
assert b, "load failed"
gnd = b.FindNet('GND')
print('GND net code:', gnd.GetNetCode() if gnd else None)

for layer in (pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetLocalClearance(pcbnew.FromMM(0.25))
    z.SetThermalReliefGap(pcbnew.FromMM(0.5))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
    poly = z.Outline()
    poly.NewOutline()
    for x, y in [(100.6,100.6),(127.9,100.6),(127.9,139.4),(100.6,139.4)]:
        poly.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    b.Add(z)
    print('zone added on layer', layer)

filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
pcbnew.SaveBoard('_drc_ready.kicad_pcb', b)
print('saved with filled zones')
