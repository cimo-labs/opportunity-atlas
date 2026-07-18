"""Playbook Phase 6.4 vetting: intervention-diversity audit, $0 judge spend.

If most proposed interventions collapse to a few generic moves after dedup, the map is
trivial regardless of judge fidelity. Runs on the interventions already elicited in
rounds 2-3. Two views: raw text, and number/ID-stripped "template" text (distinguishes
'genuinely different move' from 'same move, different numbers').
"""

import glob
import json
import os
import re
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "round4-embeddings"))
from compare import st_encode  # noqa: E402


def load_interventions(judgment_glob, field="proposed_intervention"):
    out = []
    for f in sorted(glob.glob(judgment_glob)):
        r = json.load(open(f))
        if r.get("sample", 0) == 0 and field in r.get("parsed", {}):
            out.append((r.get("id", os.path.basename(f)), r["parsed"][field]))
    return out


def strip_specifics(t):
    t = re.sub(r"s\d{5,}", "STUDENT", t)
    t = re.sub(r"\d+(\.\d+)?", "#", t)
    return t.lower()


def leader_cluster(E, texts, tau):
    """Greedy leader clustering on cosine similarity (E rows unit-norm)."""
    leaders, groups = [], []
    for i in range(len(texts)):
        sims = [E[i] @ E[l] for l in leaders]
        if sims and max(sims) >= tau:
            groups[int(np.argmax(sims))].append(i)
        else:
            leaders.append(i)
            groups.append([i])
    return groups


def effective_number(groups, n):
    p = np.array([len(g) for g in groups]) / n
    return float(np.exp(-(p * np.log(p)).sum()))


def audit(name, items):
    n = len(items)
    texts = [t for _, t in items]
    print(f"\n=== {name} (n={n}) ===")
    for label, docs in [("raw", texts), ("template", [strip_specifics(t) for t in texts])]:
        E = st_encode("all-MiniLM-L6-v2", docs)
        E = E / (np.linalg.norm(E, axis=1, keepdims=True) + 1e-12)
        sims = E @ E.T
        iu = np.triu_indices(n, 1)
        print(f"[{label}] pairwise cosine: median {np.median(sims[iu]):.2f} "
              f"p90 {np.percentile(sims[iu], 90):.2f}")
        for tau in (0.80, 0.90):
            groups = leader_cluster(E, docs, tau)
            sizes = sorted((len(g) for g in groups), reverse=True)
            eff = effective_number(groups, n)
            top5 = sum(sizes[:5]) / n
            print(f"[{label}] tau={tau}: {len(groups)} groups | effective # "
                  f"{eff:.1f} | top-5 groups cover {top5:.0%}")
            if tau == 0.90 and label == "template":
                for g in sorted(groups, key=len, reverse=True)[:5]:
                    print(f"    x{len(g):3d}  {texts[g[0]][:110]}")


if __name__ == "__main__":
    oulad = load_interventions(
        os.path.join(HERE, "..", "round3-oulad", "judgments", "*.json"))
    pilot = load_interventions(
        os.path.join(HERE, "..", "round2-pilot", "judgments", "*.json"))
    audit("OULAD (real journeys)", oulad)
    audit("Pilot (synthetic SaaS)", pilot)
