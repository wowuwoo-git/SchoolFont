from fontTools.ttLib import TTFont
f = TTFont('SPMJyutping_Solid_v3.001.ttf')
for i, c in enumerate(f['CPAL'].palettes[0]):
    print(i, c.red, c.green, c.blue)
