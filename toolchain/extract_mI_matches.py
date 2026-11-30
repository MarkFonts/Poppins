#! /usr/bin/env python3
"""Read the mI variant matching that hindkit generated for each style out of the shipped Google Fonts 4.004 TTFs,
and write it back as feature code, one file per style.

usage: python toolchain/extract_mI_matches.py GF_TTF_DIR OUT_DIR

hindkit wrote `lookup mI_variant_matches { sub dvmI' <base sequence> by dvmI.aNN; ... }` inside pres. It is compiled
as chaining-context subtables (format 3), one per rule, in rule order; this undoes that. The matching depends on the
glyph widths of each style, so it differs between weights.
"""
import os, sys
from fontTools.ttLib import TTFont

STYLES = ["Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"]

def file_name(style, italic):
    if italic:
        return "Poppins-Italic.ttf" if style == "Regular" else "Poppins-{}Italic.ttf".format(style)
    return "Poppins-{}.ttf".format(style)

def glyph_set(glyphs):
    return glyphs[0] if len(glyphs) == 1 else "[{}]".format(" ".join(glyphs))

def mI_rules(path):
    font = TTFont(path)
    lookups = font["GSUB"].table.LookupList.Lookup
    def single(index):
        mapping = {}
        for st in lookups[index].SubTable:
            mapping.update(getattr(st, "ExtSubTable", st).mapping)
        return mapping
    rules = []
    for lookup in lookups:
        for st in lookup.SubTable:
            st = getattr(st, "ExtSubTable", st)
            if type(st).__name__ != "ChainContextSubst" or st.Format != 3:
                continue
            inputs = st.InputCoverage[0].glyphs
            if len(st.InputCoverage) != 1 or not all(g.startswith("dvmI") for g in inputs) or st.BacktrackCoverage:
                continue
            records = st.SubstLookupRecord
            assert len(records) == 1 and records[0].SequenceIndex == 0
            mapping = single(records[0].LookupListIndex)
            targets = sorted({mapping[g] for g in inputs})
            assert len(targets) == 1, (inputs, targets)
            context = " ".join(glyph_set(c.glyphs) for c in st.LookAheadCoverage)
            rules.append("sub {}' {} by {};".format(glyph_set(inputs), context, targets[0]))
    return rules

def generated_classes(path):
    """@mI_VARIANTS, @BASES_ALIVE and @BASES_FOR_LONG_mII, which GSUB.fea uses as backtrack context."""
    classes = {}
    for lookup in TTFont(path)["GSUB"].table.LookupList.Lookup:
        for st in lookup.SubTable:
            st = getattr(st, "ExtSubTable", st)
            if type(st).__name__ != "ChainContextSubst" or st.Format != 3:
                continue
            inputs, backtrack = st.InputCoverage[0].glyphs, [c.glyphs for c in st.BacktrackCoverage]
            if "dvReph" in inputs and len(backtrack) == 2:
                classes["BASES_ALIVE"], classes["mI_VARIANTS"] = backtrack
            if "dvmII" in inputs and len(backtrack) == 1:
                classes["BASES_FOR_LONG_mII"] = backtrack[0]
    return classes


def mI_mark_positions(path):
    """hindkit's position_marks_for_mI_variants: one mark-to-base lookup that puts dvAnusvara.amI, dvReph.amI and
    dvReph_Anusvara.amI over the hook of the mI variant matched to each base."""
    gpos = TTFont(path)["GPOS"].table
    for lookup in gpos.LookupList.Lookup:
        for st in lookup.SubTable:
            st = getattr(st, "ExtSubTable", st)
            if type(st).__name__ == "MarkBasePos" and all(m.endswith(".amI") for m in st.MarkCoverage.glyphs):
                marks = [(m, r.MarkAnchor.XCoordinate, r.MarkAnchor.YCoordinate)
                         for m, r in zip(st.MarkCoverage.glyphs, st.MarkArray.MarkRecord)]
                bases = [(b, r.BaseAnchor[0].XCoordinate, r.BaseAnchor[0].YCoordinate)
                         for b, r in zip(st.BaseCoverage.glyphs, st.BaseArray.BaseRecord)]
                return marks, bases
    raise ValueError("no mI mark positioning in " + path)


def main(gf_dir, out_dir):
    classes = generated_classes(os.path.join(gf_dir, file_name("Regular", False)))
    assert all(generated_classes(os.path.join(gf_dir, file_name(s, i))) == classes for s in STYLES for i in (False, True))
    with open(os.path.join(os.path.dirname(out_dir.rstrip("/")), "classes.fea"), "w") as f:
        f.write("# Classes hindkit generated for GSUB.fea, as in Poppins 4.004 (the same in every style).\n")
        for name in ("mI_VARIANTS", "BASES_ALIVE", "BASES_FOR_LONG_mII"):
            f.write("@{} = [{}];\n".format(name, " ".join(classes[name])))
    os.makedirs(out_dir, exist_ok=True)
    for italic in (False, True):
        for style in STYLES:
            rules = mI_rules(os.path.join(gf_dir, file_name(style, italic)))
            name = (style + "Italic") if italic and style != "Regular" else ("Italic" if italic else style)
            with open(os.path.join(out_dir, name + ".fea"), "w") as f:
                f.write("# mI variant matching of Poppins {} 4.004, as hindkit generated it.\n".format(name))
                f.writelines("sub" + r[3:] + "\n" for r in rules)
            marks, bases = mI_mark_positions(os.path.join(gf_dir, file_name(style, italic)))
            with open(os.path.join(out_dir, name + "-marks.fea"), "w") as f:
                f.write("# Mark positions over the matched mI variant in Poppins {} 4.004, as hindkit generated them.\n".format(name))
                f.writelines("markClass {} <anchor {} {}> @mI_MARKS_{};\n".format(m, x, y, name) for m, x, y in marks)
                f.writelines("pos base {} <anchor {} {}> mark @mI_MARKS_{};\n".format(b, x, y, name) for b, x, y in bases)
            print(name, len(rules), "rules,", len(bases), "bases")

main(*sys.argv[1:])
