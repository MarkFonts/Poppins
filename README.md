# Poppins

During the 1920s, Central European type foundries joined the modernist movements in art and design. Modernism was truly international in scope; only three years after the founding of the German Bauhaus school, several of its painting instructors were already exhibiting their work in Calcutta.

Geometric sans-serif typefaces have been a popular design element ever since these actors took to the world’s stage. Poppins is one of the newest comers to this long tradition. An open-source family supporting both Devanagari and Latin, this typeface is an internationalist take on the geometric sans genre. Many of the Latin glyphs — the ampersand, for instance — are far more constructed and rationalist than in previously released geometric typefaces. Poppins’s Devanagari design is particularly new. It is likely the first-ever large Devanagari family in this style that has been brought to market.

The Poppins family includes 9 upright weights, from Thin through Black with 9 complementary italics for each. Each font includes 1014 glyphs, including all of the unique conjunct forms necessary for typesetting Indian languages like Hindi, Marathi, Nepali, etc. Just like the Latin glyphs, the Devanagari forms in Poppins are based on pure geometry (particularly circles). Poppins’s letters are practically monolinear, although optical corrections have been applied to stroke joints where necessary, to maintain an even color in text. The Devanagari base character height and the Latin ascender height are equal; Latin capital letters are shorter than the Devanagari characters, and the Latin x-height is set rather high.

Poppins was designed and produced in-house at Indian Type Foundry (ITF) between 2013 and 2016 by Jonny Pinhorn, Ninad Kale, Shiva Nallaperumal, Michelle Parmar, Rahul Gajjar, & Liang Hai.

## Sources

`sources/Poppins.glyphs` and `sources/Poppins-Italic.glyphs` are the sources: Glyphs 3 files with three masters each (Thin, Medium, Black) on a Weight axis, and the nine named weights from Thin (100) to Black (900). Each holds everything the fonts need: Latin, Devanagari, the glyph order and production names, and the OpenType features.

They were made from the 2020 hindkit build inputs by `toolchain/make_glyphs_project.py` (one-time; its docstring lists what it merged). The old sources stay in `masters/` and `resources/`, and the old build script in `build-GoogleFonts.py`. The Devanagari Medium masters, which only existed as UFOs made by hand for the 2020 build, came from `masters/masters-in-ufo.zip` on the upstream `develop` branch.

`features/GoogleFonts/GSUB.fea` is the hand-written feature code. What hindkit generated at build time was read back out of the Google Fonts 4.004 TTFs by `toolchain/extract_mI_matches.py`: three glyph classes (`features/classes.fea`), and the mI variant matching and the mark positions that go with it, for each of the 18 styles (`features/mI/`). The matching depends on the glyph widths, so it changes with weight: the variable fonts carry all nine per style as feature variations, each over the weights nearest its static.

## Building

Requires Python 3.10 or newer.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./build.sh
```

`build.sh` compiles `fonts/variable/Poppins[wght].ttf` and `Poppins-Italic[wght].ttf` with [fontc](https://github.com/googlefonts/fontc).

### Against Google Fonts 4.004

`toolchain/compare_to_gf.py` sets the variable fonts to each named weight and compares them with the 18 static fonts Google Fonts serves (4.004). Over the 19,417-string Devanagari and Latin corpus from the Hind port:

- Every style shapes to the same glyphs. The glyph set, cmap, and advance widths match (a few widths differ by 1 unit at the in-between weights).
- At the masters (Thin, Medium, Black, and their italics), every position matches too.
- At the in-between weights, some marks are 1 unit off, where anchors interpolate. Nothing is off by more.

The marks over a matched mI (`dvReph.amI`, `dvAnusvara.amI`, `dvReph_Anusvara.amI`) follow the matching: hindkit placed them per style, so the variable fonts carry those per style too (`features/mI/*-marks.fea`), swapped in by the same feature variations.

`ampersand.ss03` in Thin has node 7 moved by one unit: as drawn, fontc and fontmake both lose one of the two line segments of its spike in Thin only, and the glyph doesn't interpolate.

## Italic: the Berthold rules

The italic was ITF's 10° skew of the roman. Its 181 drawn Latin glyphs are now corrected by `toolchain/berthold_italic.py`, from rules measured on Berthold's Avant Garde BQ (1992) obliques, the reference for this design:

- Straight parts (stems, spurs, diagonals) take the plain 10° shear.
- Round parts take a smaller shear (42% of the angle), a rigid turn forward (29%), and 3.5% more height, so they lean less than the stems and keep an even stroke.
- Where a bowl meets a stem at a corner, the turned bowl's curve continues past the stem and is cut where it meets the sheared stem line, so the join slides along the stem, or along the seam where an overlapping arch sits inside its stem (n, m, h). It never runs on along an exposed cut, a stroke's visible end such as a paren's tip. A smooth join (the g's tail out of its stem) eases from the stem's move instead.
- Level bars and cuts follow their round and are re-levelled; other cuts take the shear only.
- Which parts are round and which straight comes from wordmarktools' `wmparts` parts reader, read once on the Medium master and applied to every master, with its serif reader off (Poppins has no serifs).

Only path points move: every anchor, component, and advance width is as it was, and the node structure is unchanged, so the masters still interpolate. 67 of these glyphs had been corrected by hand in ITF's italic (o, O, s, S, r, the figures 0 1 2 7, and others), some with their own widths; the rules replace their drawing but keep those widths. The Devanagari is still ITF's skew. Against Google Fonts 4.004 the italic still shapes to the same glyphs with the same widths in all nine styles.
