"""Makes the website's surah-name font from the apps', so both draw every name alike.

  data/mushaf/surah-names/app/fonts/sura-names.ttf  ->  data/mushaf/surah-names/web/fonts/sura-names.woff2

Usage: python tools/build_surah_names_web.py
"""
import os
from fontTools.ttLib import TTFont

NAMES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'mushaf', 'surah-names')
OUT = os.path.join(NAMES, 'web', 'fonts', 'sura-names.woff2')

# The source's own date, not the build's, so the same font always builds to the same bytes
font = TTFont(os.path.join(NAMES, 'app', 'fonts', 'sura-names.ttf'), recalcTimestamp=False)
font.flavor = 'woff2'
font.save(OUT)
print(f'sura-names.woff2: {os.path.getsize(OUT) / 1e3:.0f} KB')
