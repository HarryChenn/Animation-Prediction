"""Does a topic model on these synopses give the same topics twice? (It does not.)

python analysis/topic_check.py data/kaggle/animes.csv SEED

The 2023 notebook drew its conclusions from topic lists of a single run. Run this
with a few seeds: the lists change, so the site compares word use instead. Only a
music/song topic that leans to the obscure group came back in all of seeds 0-3.
"""
import sys

import numpy as np
import pandas as pd
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer

from anime import GROUPS, load, tokens

N_TOPICS = 20


def topics(df, seed=0):
    """One model over all groups, so a topic means the same thing in each group.

    The notebook fitted a separate model per group; their topic numbers and
    word lists are not comparable with one another.
    """
    docs = df[df["text"].map(lambda t: len(tokens(t)) >= 15)]
    vec = CountVectorizer(analyzer=tokens, min_df=10, max_df=0.3)
    X = vec.fit_transform(docs["text"])
    lda = LatentDirichletAllocation(
        N_TOPICS, learning_method="online", max_iter=30, random_state=seed, n_jobs=1)
    weights = lda.fit_transform(X)
    words = np.array(vec.get_feature_names_out())
    prob = lda.components_ / lda.components_.sum(1, keepdims=True)
    lift = prob * np.log(prob / prob.mean(0))
    share = pd.DataFrame(weights).groupby(docs["group"].to_numpy()).mean()
    return {
        "documents": {g: int((docs["group"] == g).sum()) for g in GROUPS},
        "topics": [
            {"id": k, "words": words[np.argsort(-lift[k])[:10]].tolist(),
             **{g: round(100 * float(share.loc[g, k]), 1) for g in GROUPS}}
            for k in range(N_TOPICS)
        ],
    }


if __name__ == "__main__":
    _, frame = load(sys.argv[1])
    found = topics(frame, seed=int(sys.argv[2]))["topics"]
    print("popular middle obscure  (% of synopsis text)")
    for t in sorted(found, key=lambda t: t["obscure"] - t["popular"]):
        print(f"{t['popular']:7} {t['middle']:6} {t['obscure']:7}  {' '.join(t['words'])}")
