"""Run the LLM judge over all journeys via claude CLI. Resumable (skips existing)."""

import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
JDIR = os.path.join(HERE, "journeys")
ODIR = os.path.join(HERE, "judgments")
MODEL = "claude-haiku-4-5-20251001"
CWD = os.environ.get("JUDGE_CWD", ".")  # subprocess cwd for CLI calls

PROMPT = """You are a product analytics expert for Relay, a B2B team-analytics SaaS priced at $49 per seat per month. Below is one customer account's event log covering the last ~8 weeks. Study the journey and reason about where this account is headed over the next 12 months.

Output ONLY a JSON object (no markdown fences, no commentary) with exactly these fields:
- "journey_summary": 2-3 sentences describing this account's journey in your own words
- "user_state": one short phrase naming the account's current state
- "proposed_intervention": the single product intervention Relay could introduce for this account with the highest expected improvement in 12-month revenue from this account. Be specific and concrete. If no intervention is warranted, use "none".
- "cltv_now_usd": integer — expected total revenue from this account over the next 12 months if nothing changes
- "cltv_with_intervention_usd": integer — expected total revenue over the next 12 months if your intervention ships and is applied to this account
- "confidence_0_1": float between 0 and 1 — your confidence in the direction and rough magnitude of the difference

Account event log:
"""

RESAMPLE_N = 4  # extra samples per selected journey


def pick_resample_ids():
    js = []
    for f in sorted(os.listdir(JDIR)):
        j = json.load(open(os.path.join(JDIR, f)))
        js.append(j)
    mixed = [j["id"] for j in js if j["is_mixed"]][:5]
    clean_pool = [j for j in js if not j["is_mixed"]]
    # spread clean picks across archetypes
    seen, clean = set(), []
    for j in clean_pool:
        if j["archetype"] not in seen:
            clean.append(j["id"]); seen.add(j["archetype"])
        if len(clean) == 5:
            break
    return mixed + clean


def call_judge(task):
    jid, sample = task
    name = jid if sample == 0 else f"{jid}.r{sample}"
    out_path = os.path.join(ODIR, name + ".json")
    if os.path.exists(out_path):
        return name + " (cached)"
    j = json.load(open(os.path.join(JDIR, jid + ".json")))
    prompt = PROMPT + j["text"]
    for attempt in range(3):
        try:
            p = subprocess.run(
                ["claude", "-p", "--model", MODEL, "--output-format", "json",
                 "--disallowedTools",
                 "Bash Edit Write Read Glob Grep WebFetch WebSearch Task TodoWrite"],
                input=prompt, capture_output=True, text=True, timeout=180, cwd=CWD)
            wrapper = json.loads(p.stdout.strip().splitlines()[-1])
            raw = wrapper.get("result", "")
            m = re.search(r"\{.*\}", raw, re.S)
            parsed = json.loads(m.group(0))
            lift = int(parsed["cltv_with_intervention_usd"]) - int(parsed["cltv_now_usd"])
            rec = {"id": jid, "sample": sample, "parsed": parsed, "lift": lift,
                   "cost_usd": wrapper.get("total_cost_usd")}
            with open(out_path, "w") as f:
                json.dump(rec, f, indent=1)
            return f"{name} lift={lift}"
        except Exception as e:
            err = f"{name} attempt {attempt}: {type(e).__name__} {e}"
            print(err, file=sys.stderr)
    return name + " FAILED"


def main():
    os.makedirs(ODIR, exist_ok=True)
    ids = sorted(f[:-5] for f in os.listdir(JDIR))
    tasks = [(jid, 0) for jid in ids]
    for jid in pick_resample_ids():
        tasks += [(jid, k) for k in range(1, RESAMPLE_N + 1)]
    print(f"{len(tasks)} judge calls")
    with ThreadPoolExecutor(max_workers=4) as ex:
        for res in ex.map(call_judge, tasks):
            print(res, flush=True)


if __name__ == "__main__":
    main()
