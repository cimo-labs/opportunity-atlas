"""Phase-2 geometry-harness metrics (dataset-agnostic).

Rendering and behavioral-feature extraction are dataset-specific — write your own per
the playbook (Phase 1 for rendering; the 'boring five' pattern for features: frequency,
recency, tenure, monetization, breadth, z-scored, unit block norm). These metric
functions are the standard ones the playbook's gates use.
"""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, roc_auc_score
from sklearn.neighbors import NearestNeighbors


def loo_knn_auc(X, y, k=8):
    """LOO kNN-k realized-outcome coherence (judge-free geometry quality)."""
    _, idx = NearestNeighbors(n_neighbors=k + 1).fit(X).kneighbors(X)
    return roc_auc_score(y, y[idx[:, 1:]].mean(axis=1))


def split_half_ari(X, K=6, seed=0):
    """Map reproducibility: cluster two halves independently; transfer half-A centroids
    to half B; ARI between transferred and native labels. Gate: >= 0.7."""
    rng = np.random.default_rng(seed)
    n = len(X)
    perm = rng.permutation(n)
    A, B = perm[:n // 2], perm[n // 2:]
    kmA = KMeans(n_clusters=K, n_init=10, random_state=0).fit(X[A])
    kmB = KMeans(n_clusters=K, n_init=10, random_state=0).fit(X[B])
    return adjusted_rand_score(kmA.predict(X[B]), kmB.labels_)


def heterogeneity(X, y, K=6, seeds=5):
    """Between-cluster SD of outcome rate and ratio to mean within-cluster SD
    (binary outcome). Gate 2: ratio >= ~0.3."""
    betw, within = [], []
    for s in range(seeds):
        lab = KMeans(n_clusters=K, n_init=10, random_state=s).fit_predict(X)
        rates = np.array([y[lab == c].mean() for c in range(K)])
        betw.append(rates.std())
        within.append(np.mean([np.sqrt(r * (1 - r)) for r in rates]))
    return float(np.mean(betw)), float(np.mean(betw) / np.mean(within))


def nuisance_purity(X, nuisance_labels, K=6, seed=0):
    """Gate-1 nuisance-partition check: fraction of cluster mass explained by the
    modal nuisance level per cluster. > ~0.6 means the map is reproducing a known
    partition (course, region, platform), not opportunity structure."""
    lab = KMeans(n_clusters=K, n_init=10, random_state=seed).fit_predict(X)
    nuisance_labels = np.asarray(nuisance_labels)
    purities, sizes = [], []
    for c in range(K):
        vals, counts = np.unique(nuisance_labels[lab == c], return_counts=True)
        purities.append(counts.max() / counts.sum())
        sizes.append(counts.sum())
    return float(np.average(purities, weights=sizes))


def paired_bootstrap_dauc(y, scores_a, scores_b, n_boot=2000, seed=0):
    """dAUC between two score vectors on the same units; returns (point, lo, hi)."""
    rng = np.random.default_rng(seed)
    n = len(y)
    d = []
    for _ in range(n_boot):
        m = rng.integers(0, n, n)
        if len(set(y[m])) < 2:
            continue
        d.append(roc_auc_score(y[m], scores_a[m]) - roc_auc_score(y[m], scores_b[m]))
    d = np.array(d)
    point = roc_auc_score(y, scores_a) - roc_auc_score(y, scores_b)
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
