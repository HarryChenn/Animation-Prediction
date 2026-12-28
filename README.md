# Animation Prediction

What separates a popular anime from an obscure one? A study of 16,216 titles on MyAnimeList, by genre, synopsis wording and studio.

**Read it as a page:** [`docs/index.html`](docs/index.html) (one self-contained file; download it and open it in a browser).

## Findings

Popularity is a title's rank by the number of members who list it. "Popular" is rank 1–4,999, "obscure" is rank 10,000 and below.

- **Genre.** 83% of harem, 63% of school and 58% of shounen titles are popular, against 31% of all anime. For music it is 11%, for kids' titles 4%.
- **Wording.** Popular synopses lean towards *high*, *academy*, *student* and *school*; obscure ones towards *music*, *song* and *children*.
- **Studio.** Madhouse (18), A-1 Pictures (17) and Bones (15) made the most of the 199 most popular titles. None of the leading studios is well liked across its whole catalogue.
- **School setting.** Among popular titles, 63% of school anime have ten or more episodes, against 50% of the rest.
- **Action.** Scores are 0.1–0.2 points higher than for other titles in the same popularity group.

These are associations, not causes, and there is no prediction model yet.

## The 2023 results were wrong

The original notebook looped over popularity *ranks* and used each one as a *row number* (`df_anime.synopsis[i]`), so it read the wrong anime. Only 42% of its "popular" texts came from popular titles, and only 23 of the 196 different anime in its "top 200" belonged there. Its topic lists were also full of credit lines such as "Source: ANN". The findings above replace the old ones; the notebook is kept unchanged, apart from its Colab link, as a record.

## Layout

| Path | What it is |
|---|---|
| `docs/index.html` | The page. Works with GitHub Pages (branch `main`, folder `/docs`). |
| `analysis/run.py` | Computes every result and writes the data into the page |
| `analysis/anime.py` | Loading, grouping and text cleaning |
| `analysis/topic_check.py` | Shows why topic modeling was dropped: topics change with the random seed |
| `analysis/test_anime.py` | Tests for the cleaning and grouping rules |
| `results/results.json` | The numbers |
| `notebooks/2023_original.ipynb` | The original study |

## Run it

```sh
pip install -r analysis/requirements.txt
mkdir -p data/kaggle data/studios
K=https://www.kaggle.com/api/v1/datasets/download
curl -L -o data/mal.zip $K/marlesson/myanimelist-dataset-animes-profiles-reviews
unzip data/mal.zip animes.csv -d data/kaggle
curl -L -o data/studios.zip $K/hernan4444/anime-recommendation-database-2020/anime.csv
unzip data/studios.zip -d data/studios

python analysis/run.py data/kaggle/animes.csv data/studios/anime.csv
python -m pytest analysis
```

`run.py` updates the charts and tables in the page. The sentences around them are written by hand, so check them if the data changes.

## Data

- [MyAnimeList dataset](https://www.kaggle.com/datasets/marlesson/myanimelist-dataset-animes-profiles-reviews) by Marlesson Santana, January 2020
- [Anime Recommendation Database 2020](https://www.kaggle.com/datasets/hernan4444/anime-recommendation-database-2020), used only for studio names

The data files are not included here.
