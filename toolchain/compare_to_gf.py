#! /usr/bin/env python3
"""Compare the fontc variable fonts with Google Fonts' static Poppins 4.004, at each named instance.

usage: .venv/bin/python toolchain/compare_to_gf.py GF_TTF_DIR Poppins[wght].ttf Poppins-Italic[wght].ttf

For each of the 18 styles: the glyph set and cmap, advance widths, outline areas (more than 1% apart), and HarfBuzz
shaping of a Devanagari and Latin corpus (the one Hind's port used), with the variable font set to the style's weight.
"""
import sys, os, collections
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.areaPen import AreaPen
import pathops
from fontTools.varLib.instancer import instantiateVariableFont

STYLES = ["Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"]
WEIGHTS = dict(zip(STYLES, range(100, 1000, 100)))

CONS = [chr(c) for c in range(0x0915, 0x093A)] + ["क़", "ख़", "ग़", "ज़", "ड़", "ढ़", "फ़", "य़"]
CONS += ["क़", "ड़"]
MATRAS = [chr(c) for c in range(0x093E, 0x094D)] + ["ॢ", "ॣ"]
MARKS = ["ँ", "ं", "ः"]
V = "्"
RA = "र"
ZWJ, ZWNJ = "‍", "‌"

def corpus():
    words = []
    for c in CONS:
        words.append(c)
        for m in MATRAS:
            words.append(c + m)
            for k in MARKS:
                words.append(c + m + k)
        words.append(c + V)
        words.append(c + V + ZWJ)
        words.append(c + V + ZWNJ)
        words.append(RA + V + c)
        words.append(RA + V + c + "ि")
        words.append(RA + V + c + "िं")
        words.append(RA + V + c + "ी")
        words.append(RA + V + c + "ीं")
        words.append(c + V + RA)
        words.append(c + V + RA + "ि")
        for d in CONS:
            words.append(c + V + d)
            words.append(c + V + d + "ि")
            words.append(c + V + d + "ु")
            words.append(c + V + RA + V + d)
        for d in CONS[:12]:
            for e in CONS[:12]:
                words.append(c + V + d + V + e + "ि")
    for v in range(0x0904, 0x0915):
        words.append(chr(v))
        for k in MARKS:
            words.append(chr(v) + k)
    words += [chr(c) for c in range(0x0964, 0x0980)]
    words += ["The quick brown fox jumps over the lazy dog 0123456789 fi fl ffi ffl",
              "सभी मनुष्यों को गौरव और अधिकारों के मामले में जन्मजात स्वतन्त्रता और समानता प्राप्त है।"]
    words += ["".join(chr(c) for c in range(0x20, 0x7F)), "".join(chr(c) for c in range(0xA0, 0x180))]
    return words

def shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {})
    return [(font.glyph_to_string(i.codepoint), (p.x_advance, p.x_offset, p.y_offset))
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

def gf_name(style, italic):
    if italic:
        return "Poppins-Italic.ttf" if style == "Regular" else "Poppins-{}Italic.ttf".format(style)
    return "Poppins-{}.ttf".format(style)

def area(glyphset, name):
    """Area of the filled outline, overlaps merged: the variable font keeps overlaps, 4.004 had them removed."""
    path = pathops.Path()
    glyphset[name].draw(path.getPen(glyphSet=glyphset))
    path.simplify(fix_winding=True)
    pen = AreaPen()
    path.draw(pen)
    return abs(pen.value)

def main(gf_dir, roman_vf, italic_vf):
    words = corpus()
    print("corpus: {} strings".format(len(words)))
    for italic, vf_path in ((False, roman_vf), (True, italic_vf)):
        for style in STYLES:
            w = WEIGHTS[style]
            label = style + (" Italic" if italic else "")
            old_p = os.path.join(gf_dir, gf_name(style, italic))
            old = hb.Font(hb.Face(hb.Blob.from_file_path(old_p)))
            new = hb.Font(hb.Face(hb.Blob.from_file_path(vf_path)))
            new.set_variations({"wght": w})
            seq = pos = 0
            examples = []
            for text in words:
                a, b = shape(old, text), shape(new, text)
                if [n for n, _ in a] != [n for n, _ in b]:
                    seq += 1
                    if len(examples) < 3:
                        examples.append((text, [n for n, _ in a], [n for n, _ in b]))
                elif a != b:
                    pos += 1
                    if len(examples) < 3:
                        examples.append((text, a, b))
            old_t = TTFont(old_p)
            new_t = instantiateVariableFont(TTFont(vf_path), {"wght": w})
            og, ng = old_t.getGlyphSet(), new_t.getGlyphSet()
            names = sorted(set(old_t.getGlyphOrder()) & set(new_t.getGlyphOrder()))
            widths = [n for n in names if old_t["hmtx"][n][0] != new_t["hmtx"][n][0]]
            areas = [n for n in names if abs(area(og, n) - area(ng, n)) > 0.01 * max(area(og, n), 1)]
            cmap = old_t.getBestCmap() == new_t.getBestCmap()
            print("{:18s} shaping: {} glyph-sequence, {} position diffs | widths {} | areas>1% {} | cmap {} | only GF {} | only new {}".format(
                label, seq, pos, len(widths), len(areas), "same" if cmap else "DIFFERENT",
                len(set(old_t.getGlyphOrder()) - set(names)), len(set(new_t.getGlyphOrder()) - set(names))))
            for text, a, b in examples:
                print("    ", repr(text)[:60], "\n       GF ", str(a)[:150], "\n       new", str(b)[:150])
            if widths[:5]: print("     widths e.g.", [(n, old_t["hmtx"][n][0], new_t["hmtx"][n][0]) for n in widths[:5]])
            if areas[:5]: print("     areas e.g.", areas[:8])

main(*sys.argv[1:])
