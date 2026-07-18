"""Embedding helpers for the playbook pipeline.

Default model: all-MiniLM-L6-v2 (384d, fast). Do NOT reach for larger/newer embedding
models by default — on numeric-heavy journey logs the quality gradient was NEGATIVE
(see VALIDATION_EVIDENCE.md round 4/4b); test with the Phase-2 harness instead.
Embed the WHOLE rendered journey text (per-line mean-pooling loses signal).

st_encode returns embeddings via tensor->tolist rather than .numpy(); this is a
defensive workaround for torch/numpy ABI mismatches and is harmless on healthy stacks.
"""

import numpy as np

_ST_CACHE = {}


def st_model(name="all-MiniLM-L6-v2"):
    if name not in _ST_CACHE:
        from sentence_transformers import SentenceTransformer
        _ST_CACHE[name] = SentenceTransformer(name, device="cpu")
    return _ST_CACHE[name]


def st_encode(name, texts):
    t = st_model(name).encode(list(texts), convert_to_tensor=True, batch_size=64,
                              show_progress_bar=False)
    return np.array(t.cpu().tolist())


def tfidf_svd(texts, dims=20, stop=None):
    """Cheap lexical baseline for the harness. Never ship a TF-IDF map (split-half
    ARI 0.48 in validation) — this exists only as a comparison space."""
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    X = TfidfVectorizer(min_df=2, ngram_range=(1, 2), stop_words=stop).fit_transform(texts)
    return TruncatedSVD(n_components=dims, random_state=0).fit_transform(X)


def hybrid(embedding, features_z):
    """Concat unit-ish embedding with z-scored features scaled by 1/sqrt(k).
    Expected Phase-2 winner on most product data — but verify, don't assume."""
    return np.hstack([embedding, features_z])
