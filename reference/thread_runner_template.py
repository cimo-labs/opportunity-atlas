"""OULAD: hard-negative contrastive common-thread + rule-as-classifier audit."""

import glob
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CWD = os.environ.get("JUDGE_CWD", ".")  # subprocess cwd for CLI calls
TASK = json.load(open(os.path.join(HERE, "thread_task.json")))
J = {}
for f in glob.glob(os.path.join(HERE, "journeys", "*.json")):
    j = json.load(open(f)); J[j["id"]] = j


def claude_call(prompt, model):
    p = subprocess.run(
        ["claude", "-p", "--model", model, "--output-format", "json",
         "--disallowedTools",
         "Bash Edit Write Read Glob Grep WebFetch WebSearch Task TodoWrite"],
        input=prompt, capture_output=True, text=True, timeout=300, cwd=CWD)
    return json.loads(p.stdout.strip().splitlines()[-1]).get("result", "")


blocks = [f"--- HIGH-OPPORTUNITY EXEMPLAR ---\n{J[i]['text']}"
          for i in TASK["exemplars_in"]]
blocks += [f"--- CONTRAST: SIMILAR BUT NOT FLAGGED ---\n{J[i]['text']}"
           for i in TASK["hard_negatives"]]

prompt = f"""You are analyzing students of a large online university. An opportunity-mapping system flagged a segment of students as the highest-value intervention target (largest expected completion-probability gain). Below are 4 exemplar students FROM the flagged segment and 3 contrast students that are SIMILAR but NOT in it. Find the boundary.

Output a JSON object (no fences) with fields:
- "rule": 2-4 sentences stating what puts a student IN the segment. CRITICAL: must GENERALIZE to unseen students — behavioral patterns and trends only; never specific click counts, scores, dates, or student IDs.
- "intervention": the single intervention you would apply to this segment
- "why_value": 1-2 sentences on why this segment x intervention has high expected completion impact

{chr(10).join(blocks)}"""

print("articulating common thread (sonnet, hard negatives)...")
raw = claude_call(prompt, "claude-sonnet-5")
thread = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
print(json.dumps(thread, indent=1))
json.dump(thread, open(os.path.join(HERE, "thread_result.json"), "w"), indent=1)

held = [(i, True) for i in TASK["held_in"]] + [(i, False) for i in TASK["held_out"]]


def classify(item):
    i, truth = item
    p = f"""A segment of online-university students is defined by this rule:

RULE: {thread['rule']}

Does the following student match the rule? Output ONLY JSON: {{"match": true}} or {{"match": false}}.

{J[i]['text']}"""
    raw = claude_call(p, "claude-haiku-4-5-20251001")
    pred = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))["match"]
    return i, truth, pred


print("\nclassifying held-out students with the rule alone...")
correct = 0
with ThreadPoolExecutor(max_workers=4) as ex:
    for i, truth, pred in ex.map(classify, held):
        ok = truth == pred
        correct += ok
        print(f"  {i} in_cluster={truth} predicted={pred} {'OK' if ok else 'MISS'}")
print(f"\nrule-as-classifier accuracy: {correct}/{len(held)}")
