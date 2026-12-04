# Quran_Data

The Quran data behind [readqurantoday.com](https://readqurantoday.com) and its apps, kept in one place: the mushaf's pages and fonts, translations, tafsir, word meanings and recitation timings.

Used by the website ([Quran-On-Web](https://github.com/ahmad-anbarje/Quran-On-Web)), [Quran_Android](https://github.com/ahmad-anbarje/Quran_Android) and Quran_iOS. Each keeps a copy; change the data here, never in an app.

## Setup

Clone it beside the apps:

```
Quran/  Quran_Android/  Quran_iOS/  Quran_Data/
```

## Use

```bash
python tools/sync.py all            # copy the data into every app
python tools/sync.py --check all    # find copies that drifted, and files with no source
node tools/check-updates.js         # see what the sources have new
```

After rebuilding the mushaf, also run `python tools/glyphs.py` and `python tools/check_v4.py`.

## Folders

```
data/            what the apps ship
sources/         what the builds read
tools/           fetch, build, check and copy
sources.json     each outside source and how to take its updates
origins.json     where each file comes from, what it is for, which apps use it
platforms.json   where each app keeps its copy
```

## Where the data comes from

Written by `python tools/origins.py`; do not edit by hand.

<!-- origins: tools/origins.py -->
| File | Used for | Comes from |
|---|---|---|
| `data/quran/text-uthmani.txt` | The Arabic text with full marks: text pages, sharing ayahs, AI answers | downloaded: Tanzil: Quran text |
| `data/quran/text-simple.txt` | The Arabic text without marks, for search | downloaded: Tanzil: Quran text |
| `data/quran/surahs.json` | The surah list: names, ayah counts and pages | `tools/build-surahs.js`, from Quran.com API, https://alquran.cloud, `data/mushaf/v4/app/layout.json` |
| `data/mushaf/v4/app/layout.json` | Which word sits on which line of each page, in the apps | `tools/build_v4.py`, from `sources/mushaf/quran-qcf4/`, `data/mushaf/v4/app/fonts/` |
| `data/mushaf/v4/app/fonts/` | The mushaf page fonts the apps draw with | downloaded: nuqayah/qpc-fonts: v4 fonts |
| `data/mushaf/v4/app/glyphs/` | Each glyph's width, which Android lays out lines by | `tools/build_v4.py`, from `data/mushaf/v4/app/fonts/` |
| `data/mushaf/v4/app/end-pages.json` | The pages after the last surah, in Android | `tools/build_end_pages.py`, from `sources/mushaf/end-pages.txt` |
| `data/mushaf/v4/web/layout.json` | Which word sits on which line of each page, on the website | `tools/build_v4_web.py`, from `data/mushaf/v4/app/layout.json` |
| `data/mushaf/v4/web/fonts/` | The mushaf fonts the website draws with, one per page | `tools/build_v4_web.py`, from `data/mushaf/v4/app/fonts/` |
| `data/mushaf/tajweed/app/layout.json` | The Tajweed mushaf's lines, in Android | `tools/build_tajweed.py`, from `data/mushaf/v4/app/layout.json`, `sources/mushaf/v2-layout.json` |
| `data/mushaf/tajweed/app/fonts/` | The Tajweed colour fonts, one per page | downloaded: QUL: Tajweed fonts |
| `data/mushaf/tajweed/app/glyphs/` | Each Tajweed glyph's width, for Android | `tools/build_tajweed.py`, from `data/mushaf/tajweed/app/fonts/` |
| `data/mushaf/tajweed/web/` | The Tajweed mushaf on the website: lines, fonts, medallions, rules | `tools/build_tajweed_web.py`, from `data/mushaf/tajweed/app/` |
| `data/mushaf/surah-names/app/fonts/` | Surah names in the mushaf's hand, in the apps | downloaded: Quran.com: surah-name font (Yusuf's name widened by hand to fit) |
| `data/mushaf/surah-names/app/glyphs/` | Each surah name glyph's width, for Android | `tools/glyphs.py --write surah-names`, from `data/mushaf/surah-names/app/fonts/` |
| `data/mushaf/surah-names/web/` | Surah names in the mushaf's hand, on the website | `tools/build_surah_names_web.py`, from `data/mushaf/surah-names/app/fonts/` |
| `data/translations/index.json` | The list of translations to choose from | `tools/fetch_quranenc.py`, from QuranEnc: translations, Tanzil: translations, fawazahmed0/quran-api: Saheeh International |
| `data/translations/sahih/` | Saheeh International, an English translation | downloaded: fawazahmed0/quran-api: Saheeh International |
| `data/translations/tanzil-*/` | Translations in languages QuranEnc does not have | downloaded: Tanzil: translations |
| `data/translations/<id>/` | The translations shown under each ayah | downloaded: QuranEnc: translations |
| `data/tafsir/muyassar/` | Tafsir al-Muyassar, shown with each ayah | downloaded: fawazahmed0/quran-api: Tafsir al-Muyassar |
| `data/words/meaning/en/` | Each word's English meaning, on the website | downloaded: npm: English word meanings |
| `data/words/meaning/<lang>/` | Each word's meaning in other languages | downloaded: Quran.com API |
| `data/words/pronunciation/latin/` | How each word sounds, in Latin letters, on the website | downloaded: Quran.com API |
| `data/words/lists/meaning-en.txt` | Each word's English meaning, in Android | `tools/build_word_lists.py`, from `data/words/meaning/en/` |
| `data/words/lists/pronunciation-latin.txt` | How each word sounds, in Latin letters, in Android | `tools/build_word_lists.py`, from `data/words/pronunciation/latin/` |
| `data/words/lists/pronunciation-hindi.txt` | How each word sounds, in Hindi letters, in Android | `tools/build_hindi_pronunciation.py`, from `data/quran/text-uthmani.txt` |
| `data/recitation/recitations.json` | The reciters to choose from | by hand: The reciters on our audio server |
| `data/recitation/timing/` | When each ayah and word is recited, to follow the recitation | downloaded: Quran.com and QUL: recitation timings |
| `sources/mushaf/quran-qcf4/` | Input for building the v4 layout | downloaded: npm: v4 layout (quran-qcf4) |
| `sources/mushaf/qul-v4-layout/` | Reference the v4 layout is checked against | downloaded: QUL: v4 layout |
| `sources/mushaf/v2-layout.json` | Input for the Tajweed layout, whose fonts number glyphs by its codes | downloaded: Quran.com API |
| `sources/mushaf/end-pages.txt` | Input for building the end pages | by hand: Typed from the mushaf's last pages |
<!-- /origins -->
