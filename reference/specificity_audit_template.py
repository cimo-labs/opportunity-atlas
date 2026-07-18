"""Playbook Phase 6.3 vetting: journey-specificity audit (blinded matching), ~$1.

A second, blinded judge sees one proposed intervention and 5 candidate journeys (the one
it was written for + 4 distractors) and must pick the match. Chance = 20%. At-chance
matching = boilerplate suggestions wearing journey costumes. Two difficulty levels:
random distractors, and hard distractors (nearest neighbors in MiniLM journey space).
Student IDs are stripped from both sides; week numbers/scores stay (they ARE the
journey-specific content being tested).

Usage: python3 run_specificity.py [--prepare|--run|--analyze]  (default: all)
"""

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
OULAD = os.path.join(HERE, "..", "round3-oulad")
CWD = os.environ.get("JUDGE_CWD", ".")  # subprocess cwd for CLI calls
MODEL = "claude-haiku-4-5-20251001"
N_TASKS = 40
ODIR = os.path.join(HERE, "specificity_judgments")
TASKS_PATH = os.path.join(HERE, "specificity_tasks.json")

PROMPT = """You are auditing an analytics pipeline. Below is ONE product intervention that was written for exactly ONE of the five student journeys shown (an online course; student IDs removed). Decide which journey the intervention was written for.

INTERVENTION:
{intervention}

{journeys}

Output ONLY a JSON object (no fences): {{"match": <1-5>, "confidence_0_1": <float>}}"""


def blind(t):
    return re.sub(r"\bs\d{5,}\b", "the student", re.sub(r"STUDENT s\d+ \| ", "", t))


def prepare():
    sys.path.insert(0, os.path.join(HERE, "..", "round4-embeddings"))
    from compare import st_encode

    J, interv = {}, {}
    for f in glob.glob(os.path.join(OULAD, "journeys", "*.json")):
        j = json.load(open(f)); J[j["id"]] = j["text"]
    for f in glob.glob(os.path.join(OULAD, "judgments", "*.json")):
        r = json.load(open(f))
        if r["sample"] == 0:
            interv[r["id"]] = r["parsed"]["proposed_intervention"]
    ids = sorted(interv)
    E = st_encode("all-MiniLM-L6-v2", [J[i] for i in ids])
    E = E / (np.linalg.norm(E, axis=1, keepdims=True) + 1e-12)
    sims = E @ E.T
    rng = np.random.default_rng(5)
    picks = rng.choice(len(ids), N_TASKS, replace=False)
    tasks = []
    for k in picks:
        others = [i for i in range(len(ids)) if i != k]
        rand = rng.choice(others, 4, replace=False).tolist()
        hard = [i for i in np.argsort(-sims[k]) if i != k][:4]
        for variant, dis in [("random", rand), ("hard", hard)]:
            order = [k] + list(dis)
            rng.shuffle(order)
            tasks.append({"tid": f"{ids[k]}.{variant}", "target": ids[k],
                          "variant": variant, "candidates": [ids[i] for i in order],
                          "answer": order.index(k) + 1})
    json.dump(tasks, open(TASKS_PATH, "w"), indent=1)
    print(f"wrote {len(tasks)} matching tasks")


def call_judge(task):
    os.makedirs(ODIR, exist_ok=True)
    out_path = os.path.join(ODIR, task["tid"] + ".json")
    if os.path.exists(out_path):
        return task["tid"] + " cached"
    J = {j["id"]: j["text"] for j in
         (json.load(open(f)) for f in glob.glob(os.path.join(OULAD, "journeys", "*.json")))}
    interv = {}
    for f in glob.glob(os.path.join(OULAD, "judgments", "*.json")):
        r = json.load(open(f))
        if r["sample"] == 0:
            interv[r["id"]] = r["parsed"]["proposed_intervention"]
    js = "\n\n".join(f"JOURNEY {n+1}:\n{blind(J[c])}"
                     for n, c in enumerate(task["candidates"]))
    prompt = PROMPT.format(intervention=blind(interv[task["target"]]), journeys=js)
    for attempt in range(3):
        try:
            r = subprocess.run(
                ["claude", "-p", "--model", MODEL, "--output-format", "json",
                 "--disallowedTools",
                 "Bash Edit Write Read Glob Grep WebFetch WebSearch Task TodoWrite"],
                input=prompt, capture_output=True, text=True, timeout=240, cwd=CWD)
            wrapper = json.loads(r.stdout.strip().splitlines()[-1])
            parsed = json.loads(re.search(r"\{.*\}", wrapper["result"], re.S).group(0))
            m = int(parsed["match"]); assert 1 <= m <= 5
            rec = {**task, "picked": m, "correct": m == task["answer"],
                   "confidence": parsed.get("confidence_0_1"),
                   "cost_usd": wrapper.get("total_cost_usd")}
            json.dump(rec, open(out_path, "w"), indent=1)
            return f"{task['tid']} {'OK' if rec['correct'] else 'X'}"
        except Exception as e:
            print(f"{task['tid']} attempt {attempt}: {type(e).__name__} {e}",
                  file=sys.stderr)
    return task["tid"] + " FAILED"


def run():
    tasks = json.load(open(TASKS_PATH))
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, res in enumerate(ex.map(call_judge, tasks)):
            if (i + 1) % 10 == 0:
                print(f"{i+1}/{len(tasks)}", flush=True)
    n_out = len(glob.glob(os.path.join(ODIR, "*.json")))
    print(f"output files: {n_out}/{len(tasks)}")


def analyze():
    recs = [json.load(open(f)) for f in glob.glob(os.path.join(ODIR, "*.json"))]
    cost = sum(r.get("cost_usd") or 0 for r in recs)
    print(f"\n=== SPECIFICITY (n={len(recs)}, chance=0.20, cost ${cost:.2f}) ===")
    for variant in ("random", "hard"):
        rs = [r for r in recs if r["variant"] == variant]
        acc = np.mean([r["correct"] for r in rs])
        se = np.sqrt(acc * (1 - acc) / len(rs))
        print(f"{variant:7s}: match accuracy {acc:.2f} ± {1.96*se:.2f} (n={len(rs)})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepare", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--analyze", action="store_true")
    a = ap.parse_args()
    if not (a.prepare or a.run or a.analyze):
        a.prepare = a.run = a.analyze = True
    if a.prepare:
        prepare()
    if a.run:
        run()
    if a.analyze:
        analyze()
