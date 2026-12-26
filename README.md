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

To hear and correct where each ayah starts in a recitation, run `python tools/timing_review/server.py` and open http://localhost:4880. `tools/fix_timing.py` is the check behind it.

When QUL corrects its timings: `node scripts/fetch-qul-timing.js` in the website fetches them into `.new/`, and http://localhost:4880/newer.html, from the same server, plays each ayah that differs with the present and the newer timing side by side. Approving a recitation there writes it into `data/`; then run `python tools/sync.py web android`.

After rebuilding the mushaf, also run `python tools/glyphs.py` and `python tools/check_v4.py`.

## Folders

```
data/            what the apps ship
sources/         what the builds read
tools/           fetch, build, check and copy
sources.json     each outside source and how to take its updates
origins.json     where each file comes from, what it is for, which apps use it
platforms.json   where each app keeps its copy
docs/            partner terms, e.g. IslamHouse / QuranEnc attribution
```

Before changing translations or their attribution, read `docs/islamhouse-partnership.md`: QuranEnc translations must show `Source: QuranEnc.com` with the translation name and version number where they appear.

## Where the data comes from

Written by `python tools/origins.py`; do not edit by hand.

<!-- origins: tools/origins.py -->
### data/quran/

| File | Used for | How | From |
|---|---|---|---|
| `text-uthmani.txt` | The Arabic text with full marks: text pages, sharing ayahs, AI answers | Downloaded | [Tanzil: Quran text](https://tanzil.net/download/) |
| `text-simple.txt` | The Arabic text without marks, for search | Downloaded | [Tanzil: Quran text](https://tanzil.net/download/) |
| `surahs.json` | The surah list: names, ayah counts and pages | Made by `build-surahs.js` | [Quran.com: surah list and v2 layout](https://api.quran.com), [alquran.cloud](https://alquran.cloud), `data/mushaf/v4/app/layout.json` |

### data/mushaf/v4/

| File | Used for | How | From |
|---|---|---|---|
| `app/layout.json` | Which word sits on which line of each page, in the apps | Made by `build_v4.py` | `sources/mushaf/quran-qcf4/`, `app/fonts/` |
| `app/fonts/` | The mushaf page fonts the apps draw with | Downloaded | [nuqayah/qpc-fonts: v4 fonts](https://github.com/nuqayah/qpc-fonts/tree/master/mushaf-v4-hafs) |
| `app/glyphs/` | Each glyph's width, which Android lays out lines by | Made by `build_v4.py` | `app/fonts/` |
| `app/end-pages.json` | The pages after the last surah, in Android | Made by `build_end_pages.py` | `sources/mushaf/end-pages.txt` |
| `web/layout.json` | Which word sits on which line of each page, on the website | Made by `build_v4_web.py` | `app/layout.json` |
| `web/fonts/` | The mushaf fonts the website draws with, one per page | Made by `build_v4_web.py` | `app/fonts/` |

### data/mushaf/tajweed/

| File | Used for | How | From |
|---|---|---|---|
| `app/layout.json` | The Tajweed mushaf's lines, in Android | Made by `build_tajweed.py` | `data/mushaf/v4/app/layout.json`, `sources/mushaf/v2-layout.json` |
| `app/fonts/` | The Tajweed colour fonts, one per page | Downloaded | [QUL: Tajweed fonts](https://static-cdn.tarteel.ai/qul/fonts/quran_fonts/v4-tajweed/ttf/) |
| `app/glyphs/` | Each Tajweed glyph's width, for Android | Made by `build_tajweed.py` | `app/fonts/` |
| `web/` | The Tajweed mushaf on the website: lines, fonts, medallions, rules | Made by `build_tajweed_web.py` | `app/` |

### data/mushaf/surah-names/

| File | Used for | How | From |
|---|---|---|---|
| `app/fonts/` | Surah names in the mushaf's hand, in the apps | Downloaded | [Quran.com: surah-name font](https://static.qurancdn.com/fonts/quran/surah-names/v1/sura_names.woff2) (Yusuf's name widened by hand to fit) |
| `app/glyphs/` | Each surah name glyph's width, for Android | Made by `glyphs.py --write surah-names` | `app/fonts/` |
| `web/` | Surah names in the mushaf's hand, on the website | Made by `build_surah_names_web.py` | `app/fonts/` |

### data/translations/

| File | Used for | How | From |
|---|---|---|---|
| `index.json` | The list of translations to choose from | Made by `fetch_quranenc.py` | [QuranEnc: translations](https://quranenc.com), [Tanzil: translations](https://tanzil.net/trans/), [fawazahmed0/quran-api: Saheeh International](https://github.com/fawazahmed0/quran-api) |
| `sahih/` | Saheeh International, an English translation | Downloaded | [fawazahmed0/quran-api: Saheeh International](https://github.com/fawazahmed0/quran-api) |
| `tanzil-*/` | Translations in languages QuranEnc does not have | Downloaded | [Tanzil: translations](https://tanzil.net/trans/) |
| `<id>/` | The translations shown under each ayah | Downloaded | [QuranEnc: translations](https://quranenc.com) |

### data/tafsir/

| File | Used for | How | From |
|---|---|---|---|
| `muyassar/` | Tafsir al-Muyassar, shown with each ayah | Downloaded | [fawazahmed0/quran-api: Tafsir al-Muyassar](https://github.com/fawazahmed0/quran-api) |

### data/words/

| File | Used for | How | From |
|---|---|---|---|
| `meaning/en/` | Each word's English meaning, on the website | Downloaded | [npm: English word meanings](https://www.npmjs.com/package/@kmaslesa/holy-quran-word-by-word-full-data) |
| `meaning/<lang>/` | Each word's meaning in other languages | Downloaded | [Quran.com: word meanings and pronunciation](https://api.quran.com) |
| `pronunciation/latin/` | How each word sounds, in Latin letters, on the website | Downloaded | [Quran.com: word meanings and pronunciation](https://api.quran.com) |
| `lists/meaning-en.txt` | Each word's English meaning, in Android | Made by `build_word_lists.py` | `meaning/en/` |
| `lists/pronunciation-latin.txt` | How each word sounds, in Latin letters, in Android | Made by `build_word_lists.py` | `pronunciation/latin/` |
| `lists/pronunciation-hindi.txt` | How each word sounds, in Hindi letters, in Android | Made by `build_hindi_pronunciation.py` | `data/quran/text-uthmani.txt` |

### data/recitation/

| File | Used for | How | From |
|---|---|---|---|
| `recitations.json` | The reciters to choose from | By hand | The reciters on our audio server |
| `timing/*/*.ali-al-hudhaify.timing.json` | When each ayah and word of Ali Al-Hudhaify's is recited | Downloaded | [quran-word-align by Voltaro Studio (CC BY 4.0): timings of mp3quran.net's recordings](https://huggingface.co/datasets/voltarostudio/quran-word-timings-mp3quran) |
| `timing/` | When each ayah and word is recited, to follow the recitation | Downloaded | [QUL: recitation timings](https://qul.tarteel.ai/resources/recitation) |

### sources/mushaf/

| File | Used for | How | From |
|---|---|---|---|
| `quran-qcf4/` | Input for building the v4 layout | Downloaded | [quran-qcf4 (npm): v4 layout](https://www.npmjs.com/package/quran-qcf4) |
| `qul-v4-layout/` | Reference the v4 layout is checked against | Downloaded | [QUL: v4 layout, for checking ours](https://qul.tarteel.ai/resources/mushaf-layout/19) |
| `v2-layout.json` | Input for the Tajweed layout, whose fonts number glyphs by its codes | Downloaded | [Quran.com: surah list and v2 layout](https://api.quran.com) |
| `end-pages.txt` | Input for building the end pages | By hand | Typed from the mushaf's last pages |
<!-- /origins -->
