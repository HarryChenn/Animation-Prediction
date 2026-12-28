# Animation Prediction

How well can the popularity of a TV anime be predicted before it airs, and what matters most?

**Read it as a page:** https://harrychenn.github.io/Animation-Prediction/. It includes a search over all tested titles and an estimator for made-up ones.

## Findings

From 2,044 TV anime (2000–2018) on MyAnimeList. "Popularity" is the number of members who listed a title, compared with other titles of the same year.

- **About 40% can be seen coming.** Genre, source material, studio track record and franchise explain 39% of the differences in audience among 1,192 titles from 2010–2018, each predicted from earlier years only (30–42% depending on the year).
- **Studio and source tell more than genre.** Leaving either out costs 11 points; leaving genre out costs 4.
- **Light novel adaptations** have about 2.5 times the audience of similar original anime, **psychological** titles about twice the average tag.
- **School and harem have no advantage of their own.** They look 1.6 and 2 times as popular, but not once source, studio, year and tags are equal.
- **Popular is not the same as liked.** Harem, ecchi and horror score about 0.3 points lower without a smaller audience. Later seasons lose a fifth of the audience and score 0.29 points higher.

These are associations, not causes. The page lists the limits.

## Method in short

- **Sample:** TV series, first aired 2000–2018, not for young children, episodes of 15 minutes or more, with known source, studio and genre. Missing details mark obscure titles, so keeping them would inflate the results.
- **Effects:** linear regression with year effects; genre effects are relative to the average tag, because little-known titles carry fewer tags; standard errors clustered by studio.
- **Studios:** what is left after genre, source, franchise and year, shrunk towards zero for studios with few titles.
- **Left out:** synopses, because volunteers rewrite those of popular titles and their length alone gives much of the answer away; and reviews, because they have no dates.
- **Prediction:** ridge regression, refitted for each test year on earlier years. The number of tags earns no credit.

## Layout

| Path | What it is |
|---|---|
| `docs/index.html` | The page, one self-contained file served by GitHub Pages |
| `analysis/anime.py` | Loading, sample rules, features |
| `analysis/models.py` | Effects, studio effects, prediction |
| `analysis/run.py` | Computes every result and writes the data into the page |
| `analysis/test_analysis.py` | Tests, including that no prediction uses later years |
| `results/results.json` | The numbers |
| `notebooks/2023_original.ipynb` | Earlier exploratory version, superseded by this analysis |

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

- [MyAnimeList dataset](https://www.kaggle.com/datasets/marlesson/myanimelist-dataset-animes-profiles-reviews) by Marlesson Santana, January 2020: members, scores, genres, dates, synopses
- [Anime Recommendation Database 2020](https://www.kaggle.com/datasets/hernan4444/anime-recommendation-database-2020): format, source, studio, episode length

The data files are not included here.
