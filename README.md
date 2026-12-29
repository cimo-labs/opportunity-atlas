# Opportunity-Atlas Playbook — Portable Package

Agent-executable methodology for turning raw user event logs + an LLM judge into a
prioritized, audited opportunity map: segment × intervention hypotheses ranked for a
product team, with every claim gated by an audit. Built and validated by Eddie
Landesberg (eddielandesberg.com) across 6 experimental rounds on public data (~$45 total LLM
spend); this package is the self-contained version for use on a new dataset.

## What's in the box

| File | Purpose |
|---|---|
| `PLAYBOOK.md` | The methodology: 8 phases, hard gates, reference numbers, pitfalls. The agent's specification. |
| `PRODUCT_TEMPLATE.md` | Fill this in for your product/data → becomes `PRODUCT.md` in the agent's bundle. |
| `AGENT_KICKOFF_PROMPT.md` | Acceptance-tested prompt to hand the whole thing to a coding agent. |
| `acceptance-test-report.md` | Worked example: a fresh agent ran the playbook cold on real data (what it did, what the gates said, what it flagged). |
| `VALIDATION_EVIDENCE.md` | Full experimental record behind every number and prescription in the playbook. |
| `reference/geometry_metrics.py` | Phase-2 gate metrics (dataset-agnostic): kNN-outcome AUC, split-half ARI, heterogeneity, nuisance purity, paired bootstrap. |
| `reference/embed.py` | Embedding helpers (MiniLM default; TF-IDF comparison baseline; hybrid concat). |
| `reference/judge_runner_template.py` | Threaded, resumable LLM-judge runner + elicitation prompt template. Adapt prompt/paths. |
| `reference/thread_runner_template.py` | Phase-5 contrastive common-thread runner (hard negatives + rule-as-classifier). Adapt. |
| `reference/specificity_audit_template.py` | Phase-6.3 blinded intervention→journey matching audit. Adapt. |
| `reference/diversity_audit_template.py` | Phase-6.4 intervention dedup/diversity audit. Adapt. |
| `requirements.txt` | Python deps. |

## Quickstart

1. Copy this package to a working directory. Fill in `PRODUCT_TEMPLATE.md` → save as
   `PRODUCT.md` (product, data dictionary, outcome signal, decision context, leak
   fields, nuisance partitions). Drop your raw data in `data/`.
2. Open `AGENT_KICKOFF_PROMPT.md`, fill the `<slots>` (LLM access, budget), paste into
   your coding agent.
3. The agent runs Phases 0–2 at ~$0 (geometry gates). **If the gates fail, that's the
   deliverable** — your data, as rendered, doesn't support an opportunity map; the
   playbook says iterate the outcome/rendering at most twice, then stop. Judge spend
   only begins after the gates pass.
4. Output: `results/atlas.html` + audited cluster stories + a run log, or a justified
   gate-stop report.

## Budget guide (from validation runs)

- Phases 0–2 (geometry gates): $0 in LLM spend.
- Phase 3 judge sweep: ~$0.01–0.04/user with a haiku-class model. A few hundred users
  ≈ $5–15. Stronger-model subset adds ~20%.
- Phases 5–6 (stories + audits): ~$3–6.
- A full first run comfortably fits in $25.

## Non-negotiables (they're in the playbook, but they get tested)

- The judge supplies **ranking only** — never trust its magnitudes.
- Beliefs ≠ estimates: the atlas is a prioritized hypothesis portfolio, settled by
  experiments (or time), and says so on its cover.
- Gate failures and folklore rates are reported, not hidden — they're what makes the
  artifact trustworthy.

## Provenance

Method: "belief cartography" — elicit LLM judge beliefs over user-journey space, embed,
smooth, density-weight, cluster, explain via audited contrastive exemplars, settle with
experiments. Canonical copy and validation history live in the author's research repo;
this package is a snapshot. Contact: edward.landesberg@gmail.com / eddielandesberg.com.
