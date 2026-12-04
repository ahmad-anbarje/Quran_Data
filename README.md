# Quran_Data

The Quran data shared by the three apps: the website ([Quran-On-Web](https://github.com/ahmad-anbarje/Quran-On-Web)), [Quran_Android](https://github.com/ahmad-anbarje/Quran_Android) and Quran_iOS.

Clone it beside them (`Quran`, `Quran_Android`, `Quran_iOS`); `sync.py` copies into those folders.

Change data here, never in an app. Each app keeps a copy made by `sync.py`.

## Commands

```bash
python tools/sync.py all                  # copy into every app (or name some: android ios web)
python tools/sync.py --check all          # report drifted copies and files with no origin
python tools/origins.py                   # check every file's origin; rewrite the table below
python tools/glyphs.py                    # check the glyph tables against their fonts
python tools/check_v4.py                  # check the v4 layout against QUL's, line by line
node tools/check-updates.js               # ask every source what is new
node tools/check-updates.js --took <id>   # record a source's update as taken
```

Nothing updates by itself. The update check runs from the terminal, from the website's admin page (/admin/data/), and before every Android release and website push. A drifted copy or a file with no origin stops the release.

## Folders

```
data/
  quran/          surahs.json, text-simple.txt, text-uthmani.txt
  mushaf/
    v4/           app/ layout.json, end-pages.json, fonts/, glyphs/    web/ layout.json, fonts/
    tajweed/      app/ layout.json, fonts/, glyphs/                    web/ layout.json, fonts/, medallions/, rules/
    surah-names/  app/ fonts/, glyphs/                                 web/ fonts/
  translations/   index.json, <id>/<surah>.json
  tafsir/         muyassar/<surah>.json
  words/          meaning/<lang>/, pronunciation/latin/, lists/
  recitation/     recitations.json, timing/<surah>/
sources/          what the builds read but no app ships
  mushaf/         quran-qcf4/, qul-v4-layout/, v2-layout.json, end-pages.txt
tools/            fetch* bring data in, build* make data from data, the rest check and copy
sources.json      every outside source: its address, what we have, how to take an update
origins.json      every file in data/ and sources/: downloaded, made by a tool, or by hand
platforms.json    which app ships which data, and where
```

`app/` is the form Android and iOS use; `web/` is cut a page at a time for browsers.

## Who ships what

Written by `python tools/sync.py --table` from `platforms.json`; do not edit by hand.

<!-- table: tools/sync.py --table -->
| Data | web | android | ios |
|---|---|---|---|
| Surah list | ✓ | ✓ | ✓ |
| Quran text, simple | ✓ | ✓ | ✓ |
| Quran text, pointed | ✓ | ✓ | — |
| Mushaf v4: layout | ✓ | ✓ | ✓ |
| Mushaf v4: fonts | a font a page (woff2) | ✓ | ✓ |
| Mushaf v4: glyph tables | read from the fonts | ✓ | read from the fonts |
| Surah names: font | ✓ | ✓ | ✓ |
| Surah names: glyph table | read from the font | ✓ | read from the font |
| Mushaf Tajweed: layout | ✓ | ✓ | — |
| Mushaf Tajweed: fonts | a font a page (woff2) | ✓ | — |
| Mushaf Tajweed: glyph tables | read from the fonts | ✓ | — |
| Mushaf Tajweed: medallions | ✓ | drawn from the page fonts | — |
| Mushaf Tajweed: rules per word | ✓ | read from the page fonts | — |
| End pages | — | ✓ | — |
| Translations: texts | all 127 | 31 inside, the rest from the website | — |
| Translations: list | ✓ | ✓ | — |
| Tafsir al-Muyassar | ✓ | ✓ | — |
| Words: meanings | en bn fa hi id tr ur | bn fa hi id tr ur (English below) | — |
| Words: meanings, English list | — | ✓ | — |
| Words: pronunciation, Latin | ✓ | — | — |
| Words: pronunciation, Latin list | — | ✓ | — |
| Words: pronunciation, Hindi list | — | ✓ | — |
| Recitation: reciters | ✓ | ✓ | — |
| Recitation: timings | ✓ | ✓ | — |
| Update check: checker | ✓ | — | — |
| Update check: sources | ✓ | — | — |
| Update check: origins | ✓ | — | — |
<!-- /table -->

## Where the data comes from

Written by `python tools/origins.py` from `origins.json`; do not edit by hand.

<!-- origins: tools/origins.py -->
| File | Used for | Comes from | Used by |
|---|---|---|---|
| `data/quran/text-uthmani.txt` | The Arabic text with full marks: text pages, sharing ayahs, AI answers | downloaded: Tanzil: Quran text | Website, Android |
| `data/quran/text-simple.txt` | The Arabic text without marks, for search | downloaded: Tanzil: Quran text | Website, Android, iOS |
| `data/quran/surahs.json` | The surah list: names, ayah counts and pages | `tools/build-surahs.js`, from Quran.com API, https://alquran.cloud, `data/mushaf/v4/app/layout.json` | Website, Android, iOS |
| `data/mushaf/v4/app/layout.json` | Which word sits on which line of each page, in the apps | `tools/build_v4.py`, from `sources/mushaf/quran-qcf4/`, `data/mushaf/v4/app/fonts/` | Android, iOS |
| `data/mushaf/v4/app/fonts/` | The mushaf page fonts the apps draw with | downloaded: nuqayah/qpc-fonts: v4 fonts | Android, iOS |
| `data/mushaf/v4/app/glyphs/` | Each glyph's width, which Android lays out lines by | `tools/build_v4.py`, from `data/mushaf/v4/app/fonts/` | Android |
| `data/mushaf/v4/app/end-pages.json` | The pages after the last surah, in Android | `tools/build_end_pages.py`, from `sources/mushaf/end-pages.txt` | Android |
| `data/mushaf/v4/web/layout.json` | Which word sits on which line of each page, on the website | `tools/build_v4_web.py`, from `data/mushaf/v4/app/layout.json` | Website |
| `data/mushaf/v4/web/fonts/` | The mushaf fonts the website draws with, one per page | `tools/build_v4_web.py`, from `data/mushaf/v4/app/fonts/` | Website |
| `data/mushaf/tajweed/app/layout.json` | The Tajweed mushaf's lines, in Android | `tools/build_tajweed.py`, from `data/mushaf/v4/app/layout.json`, `sources/mushaf/v2-layout.json` | Android |
| `data/mushaf/tajweed/app/fonts/` | The Tajweed colour fonts, one per page | downloaded: QUL: Tajweed fonts | Android |
| `data/mushaf/tajweed/app/glyphs/` | Each Tajweed glyph's width, for Android | `tools/build_tajweed.py`, from `data/mushaf/tajweed/app/fonts/` | Android |
| `data/mushaf/tajweed/web/` | The Tajweed mushaf on the website: lines, fonts, medallions, rules | `tools/build_tajweed_web.py`, from `data/mushaf/tajweed/app/` | Website |
| `data/mushaf/surah-names/app/fonts/` | Surah names in the mushaf's hand, in the apps | downloaded: Quran.com: surah-name font (Yusuf's name widened by hand to fit) | Android, iOS |
| `data/mushaf/surah-names/app/glyphs/` | Each surah name glyph's width, for Android | `tools/glyphs.py --write surah-names`, from `data/mushaf/surah-names/app/fonts/` | Android |
| `data/mushaf/surah-names/web/` | Surah names in the mushaf's hand, on the website | `tools/build_surah_names_web.py`, from `data/mushaf/surah-names/app/fonts/` | Website |
| `data/translations/index.json` | The list of translations to choose from | `tools/fetch_quranenc.py`, from QuranEnc: translations, Tanzil: translations, fawazahmed0/quran-api: Saheeh International | Website, Android |
| `data/translations/sahih/` | Saheeh International, an English translation | downloaded: fawazahmed0/quran-api: Saheeh International | Website, Android |
| `data/translations/tanzil-*/` | Translations in languages QuranEnc does not have | downloaded: Tanzil: translations | Website |
| `data/translations/<id>/` | The translations shown under each ayah | downloaded: QuranEnc: translations | Website, Android (some) |
| `data/tafsir/muyassar/` | Tafsir al-Muyassar, shown with each ayah | downloaded: fawazahmed0/quran-api: Tafsir al-Muyassar | Website, Android |
| `data/words/meaning/en/` | Each word's English meaning, on the website | downloaded: npm: English word meanings | Website |
| `data/words/meaning/<lang>/` | Each word's meaning in other languages | downloaded: Quran.com API | Website, Android |
| `data/words/pronunciation/latin/` | How each word sounds, in Latin letters, on the website | downloaded: Quran.com API | Website |
| `data/words/lists/meaning-en.txt` | Each word's English meaning, in Android | `tools/build_word_lists.py`, from `data/words/meaning/en/` | Android |
| `data/words/lists/pronunciation-latin.txt` | How each word sounds, in Latin letters, in Android | `tools/build_word_lists.py`, from `data/words/pronunciation/latin/` | Android |
| `data/words/lists/pronunciation-hindi.txt` | How each word sounds, in Hindi letters, in Android | `tools/build_hindi_pronunciation.py`, from `data/quran/text-uthmani.txt` | Android |
| `data/recitation/recitations.json` | The reciters to choose from | by hand: The reciters on our audio server | Website, Android |
| `data/recitation/timing/` | When each ayah and word is recited, to follow the recitation | downloaded: Quran.com and QUL: recitation timings | Website, Android |
| `sources/mushaf/quran-qcf4/` | Input for building the v4 layout | downloaded: npm: v4 layout (quran-qcf4) | builds only |
| `sources/mushaf/qul-v4-layout/` | Reference the v4 layout is checked against | downloaded: QUL: v4 layout | builds only |
| `sources/mushaf/v2-layout.json` | Input for the Tajweed layout, whose fonts number glyphs by its codes | downloaded: Quran.com API | builds only |
| `sources/mushaf/end-pages.txt` | Input for building the end pages | by hand: Typed from the mushaf's last pages | builds only |
<!-- /origins -->
