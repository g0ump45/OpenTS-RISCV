from pathlib import Path
import unicodedata
root=Path(__file__).resolve().parents[1]
oem=[ord(bytes([i]).decode('cp437')) for i in range(128,256)]
aliases={}
for code in range(0xA0,0x250):
    decomposition=unicodedata.normalize('NFKD',chr(code))
    letters=[c for c in decomposition if ord(c)<128 and c.isalpha()]
    if len(letters)==1: aliases[code]=letters[0]
aliases.update({0x141:'L',0x142:'l',0x110:'D',0x111:'d',0x126:'H',0x127:'h',0x131:'i',0x166:'T',0x167:'t',0xA9:'c',0xAE:'r',0x2018:"'",0x2019:"'",0x201A:"'",0x201B:"'",0x201C:'"',0x201D:'"',0x201E:'"',0x2026:'.'})
for c in range(0x2010,0x2016): aliases[c]='-'
lines=['// Deterministic legacy-font mapping for the Linux port. CP437 values are the','// standard Unicode codec mapping; Latin fallbacks use Unicode '+unicodedata.unidata_version+' NFKD.','#pragma once','constexpr char32_t Portmaster_CP437_High[128] = {']
for i in range(0,128,8): lines.append('    '+', '.join(f'0x{x:04X}' for x in oem[i:i+8])+',')
lines+=['};','struct PortmasterGlyphFallback { char32_t code; unsigned char ascii; };','constexpr PortmasterGlyphFallback Portmaster_Glyph_Fallbacks[] = {']
lines += [f'    {{0x{c:04X}, 0x{ord(v):02X}}},' for c,v in sorted(aliases.items())]
lines+=['};','']
(root/'code/portmaster_glyphs.h').write_text('\n'.join(lines),newline='\n')
