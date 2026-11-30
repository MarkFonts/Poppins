#!/bin/sh
# Builds the two variable fonts from the Glyphs sources with fontc.
set -e
cd "$(dirname "$0")"
mkdir -p fonts/variable
.venv/bin/fontc -o "fonts/variable/Poppins[wght].ttf" --build-dir build/roman sources/Poppins.glyphs
.venv/bin/fontc -o "fonts/variable/Poppins-Italic[wght].ttf" --build-dir build/italic sources/Poppins-Italic.glyphs
