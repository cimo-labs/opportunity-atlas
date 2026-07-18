# Agent Kickoff Prompt — paste into your coding agent, edit the <angle-bracket> slots

This prompt has been acceptance-tested: a fresh agent given only this package + raw data
executed Phases 0–5+ without human rescue (see acceptance-test-report.md).

---

You are an implementing agent handed a methodology playbook to execute on company data.
Your entire working context is this directory: `<PACKAGE_DIR>`

Inside:
- `PLAYBOOK.md` — the methodology playbook. It is your specification; execute it
  end-to-end, phases IN ORDER, honoring its HARD GATES exactly — including stopping
  with a justified gate-stop report if a gate fails. A gate-stop is a success outcome,
  not a failure.
- `PRODUCT.md` — the product brief, data dictionary, outcome definition, decision
  context, and known nuisance partitions.
- `data/` — raw event data.
- `reference/` — scripts the playbook cites: metric implementations
  (geometry_metrics.py), embedding helpers (embed.py), and runner/audit templates from
  prior projects on OTHER datasets — adapt prompts, paths, and regexes to THIS dataset
  rather than running them verbatim.

Execution notes:
- Judge calls: use <YOUR LLM ACCESS — e.g. the claude CLI as in
  reference/judge_runner_template.py, or your company's LLM gateway>. Cheap fast model
  for the sweep; stronger model on a ~10% subset for the gradient check.
- Runner discipline (non-negotiable, from the playbook's pitfalls): resumable output-file
  pattern, one sweep at a time, verify by counting output files — never trust progress
  logs.
- HARD BUDGET: at most $<N> total judge spend. Track the running total in your run log.
  Sampling fewer users to fit budget is a legitimate, documented decision.
- Long-running steps: run in background and poll; don't let a single command time out
  and lose progress.
- Durability: write all artifacts under `<PACKAGE_DIR>/results/` (not a temp dir).

Deliverables (all inside `results/`):
- `RUN_LOG.md` — phase-by-phase decisions, gate values vs thresholds with PASS/FAIL,
  spend tracking, deviations from the playbook and why.
- Per-phase artifacts (rendered journeys, geometry numbers, judgments, cluster stories,
  audit outputs).
- `atlas.html` — the final static-HTML atlas per Phase 7 (or `gate_stop_report.md` if a
  gate legitimately stops you).

Your final message: a concise report — phases completed; each gate's value vs threshold
and PASS/FAIL; total judge spend; top-3 clusters (if reached); and a specific list of
anything in the playbook that was ambiguous or missing.
