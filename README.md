# Animation Prediction

How well can the popularity of a TV anime be predicted before it airs, what matters most, which studios rise or fade, and what makes a sequel better or worse?

**Read it as a page:** [English](https://harrychenn.github.io/Animation-Prediction/?lang=en), [中文](https://harrychenn.github.io/Animation-Prediction/?lang=zh) or [日本語](https://harrychenn.github.io/Animation-Prediction/?lang=ja). The front page shows six topics, each with example shows and links to its parts: predictions, hits, studios, good or bad, make your own, and the method.

## Findings

From 3,332 TV anime (2000–2025) on MyAnimeList. "Popularity" is the number of members who listed a show, compared with other shows of the same year.

- **About half can be seen coming.** A model that knows only what was out by January 2020 explains 48% of the differences in audience among the 1,077 shows that aired from 2020 to 2025. Updated every year, it explains 56%.
- **The biggest hits are the hardest to see coming.** 44 of the 50 biggest shows did better than expected.
- **The source is the best clue.** On its own it explains 35%, genres 23%, the studio 7%. All else equal, a shounen manga adaptation has about 3 times the audience of an original anime, a light novel or web manga about 2.6 times.
- **Original anime are giving way to light novels.** Originals fell from 24% of shows in the 2000s to 14% since 2020, light novels rose from 9% to 23%.
- **Kyoto Animation** draws almost 4 times the audience its projects suggest, all years taken together.
- **Studios rise and fade.** Of 64 studios with 15 shows or more, 11 lost audience over the years and 5 gained. ufotable went from half to 9.5 times the average audience, TMS Entertainment from 0.3 to 2.8 times. Gonzo fell from 2.9 to 0.6. Kyoto Animation fell from a peak of 13 times to about average, while its scores rose.
- **Popular is not the same as liked.** Harem, ecchi and horror score about 0.3 points lower without a clear loss of audience. Later seasons have a smaller audience and score 0.3 points higher.
- **A good score is harder to foresee than a big audience.** The same test explains 31% of the differences in score.
- **A second season keeps half the audience of the first.** The longer the wait, the more is lost. Across 73 sequels that changed studio, no clear difference is left once the wait is taken into account.
- **Several common explanations do not show up**: a studio making more shows than usual, a very long title, a first-time director or, for the most part, the season of the year.

These are associations, not causes. The page lists the limits.

## Method in short

- **Sample:** TV series, first aired 2000–2025, not for young children, episodes of 15 minutes or more, with known source, studio and genre. Missing details mark obscure titles, so keeping them would inflate the results.
- **Forecast:** ridge regression on shows up to 2019, with member counts and track records (studio, author, director, writer, cast, franchise) as of January 2020. It is tested on later shows with the counts of June 2026. The number of genre tags earns no credit, because well-known shows get more of them.
- **Effects:** linear regression with year effects over all shows; genre effects are relative to the average tag; standard errors clustered by studio.
- **Studios:** what is left after genre, source, sequel and year, pulled towards zero for studios with few shows.
- **Studios over time:** five-year averages of audience and score against the average show of the same year; the trend is a straight line, with the seasons of one franchise counted as one group.
- **Sequels:** each season against the one before, matched by title and author, where the earlier one has at least 20,000 members.
- **Older shows in the search:** 2010–2019 are predicted separately, each year from the years before it; 2000–2009 have no prediction.
- **Left out:** synopses, because volunteers rewrite those of popular titles; reviews and awards, because they come after a show has aired.

## Layout

| Path | What it is |
|---|---|
| `docs/` | The page, served by GitHub Pages: `index.html`, `style.css`, `page.js`, its words in three languages `text.js`, its data `data.js`, `names.js`, `shows.js` and `search.js`, `logos/`, and its fonts in `fonts/` |
| `analysis/anime.py` | Loading, sample rules, track records, features |
| `analysis/models.py` | Effects, studio effects, forecast |
| `analysis/stories.py` | Studios over time, sequels, scores, other factors |
| `analysis/titles.py` | Japanese and Chinese titles, every further name for the search, addresses of the cover images |
| `analysis/wikidata.py` | Fetches further names of anime for the search |
| `analysis/fonts.py` | Cuts the fonts down to the characters the page uses |
| `analysis/run.py` | Computes every result and writes the page's data |
| `analysis/test_analysis.py` | Tests, including that no forecast uses later shows |
| `results/results.json` | The numbers |
| `notebooks/2023_original.ipynb` | Earlier exploratory version, superseded by this analysis |

## Run it

```sh
pip install -r analysis/requirements.txt
mkdir -p data/2026 data/kaggle data/bangumi data/wikidata
K=https://www.kaggle.com/api/v1/datasets/download
curl -L -o data/2026.zip $K/nafiulislam490/comprehensive-myanimelist-mal-dataset-2026
unzip data/2026.zip anime_info.csv staff.csv characters.csv -d data/2026
curl -L -o data/mal.zip $K/marlesson/myanimelist-dataset-animes-profiles-reviews
unzip data/mal.zip animes.csv -d data/kaggle
curl -L -o data/bangumi/data.json https://unpkg.com/bangumi-data@0.3/dist/data.json

python analysis/wikidata.py data/wikidata
python analysis/run.py data/2026 data/kaggle/animes.csv data/bangumi/data.json data/wikidata
python -m pytest analysis
```

`run.py` updates the charts and tables in the page. The sentences around them are written by hand, in English in `docs/index.html` and in Chinese and Japanese in `docs/text.js`, so check them if the data changes. New words or titles may need characters the font files lack: a test tells, and `analysis/fonts.py` adds them.

## Data and licences

- [Comprehensive MyAnimeList Dataset 2026](https://www.kaggle.com/datasets/nafiulislam490/comprehensive-myanimelist-mal-dataset-2026) by nafiulislam490, June 2026, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The figures derived from it in `results/results.json`, `docs/data.js`, `docs/shows.js` and `docs/search.js` carry the same licence.
- [MyAnimeList dataset](https://www.kaggle.com/datasets/marlesson/myanimelist-dataset-animes-profiles-reviews) by Marlesson Santana, January 2020, for the earlier member counts.
- [bangumi-data](https://github.com/bangumi-data/bangumi-data), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), for Chinese titles and the seasons in Japanese titles (`docs/names.js`, `docs/shows.js`, `docs/search.js`).
- [Wikidata](https://www.wikidata.org/), [CC0](https://creativecommons.org/publicdomain/zero/1.0/), for further names and short forms in the search (`docs/search.js`). Which traditional and Japanese characters match which simplified ones comes from [OpenCC](https://github.com/BYVoid/OpenCC), Apache License 2.0.
- Cover images: the page shows small covers to identify the shows. They load from MyAnimeList in the visitor's browser and are not stored here; only the end of each address is, in `docs/names.js`, `docs/shows.js` and `docs/search.js`. They belong to their rights holders. Shows tagged ecchi or rated R+ or higher get a tile with the title instead, and so does any cover that does not load.
- Fonts: [Noto Serif](https://github.com/notofonts/noto-cjk) and [Source Serif](https://github.com/adobe-fonts/source-serif) by Adobe and Google for titles and [IBM Plex Sans](https://github.com/IBM/plex) by IBM for the rest, all under the [SIL Open Font License 1.1](docs/fonts/OFL.txt). `docs/fonts/` holds only the characters the page uses.
- Studio logos: Wikimedia Commons, where they are marked as public domain. [`docs/logos/sources.csv`](docs/logos/sources.csv) lists each one. The page loads a logo from `docs/logos/` if there is a file named after the studio, otherwise from Wikimedia Commons, and shows the studio's name if neither works. Logos remain trademarks of the studios and only identify them here.

The data files are not included here.
