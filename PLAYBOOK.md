# Opportunity-Atlas Playbook: Belief Cartography for E-commerce Journeys

Agent-executable methodology for turning raw user event logs + an LLM judge into a
prioritized, audited opportunity map ("atlas") — segment × intervention hypotheses ranked
for a product team, with every claim gated by an audit.

**Provenance**: validated across 4 experimental rounds (sim → planted-truth pilot → 500 real
A/B tests + 220 real journeys → geometry scale test n=1,859). Reference numbers below cite
`../FINDINGS.md`. Prescriptions marked **[PENDING]** are designed but not yet validated —
do not treat them as settled.

**What this is / is not**:
- IS: hypothesis *generation + prioritization*. Competes with "PM brainstorm + gut ranking."
- IS NOT: effect estimation. Judge beliefs are beliefs. Experiments (or time) settle them.
- Core stance (from CJE): the judge supplies **ranking only**; never use its magnitudes;
  scale comes from historical effect sizes if available, otherwise suppress numbers entirely.

---

## Phase 0 — Data audit & outcome definition

**Inputs**: event log (user_id, timestamp, event_type, properties), product description,
an outcome signal (churn / conversion / retention) for gating — the outcome is for
*auditing the geometry*, not for the judge.

1. Define observation window and outcome window with a hard boundary. Hunt for leaks:
   any field that encodes the outcome (e.g. OULAD's `date_unregistration`) must be
   excluded from journeys. List candidate leak fields explicitly and justify each keep.
2. Censor leak COHORTS, not just fields: exclude users whose outcome already realized
   inside the observation window (churned/converted before the decision point) —
   eligibility means "still undecided when the intervention would ship." (Acceptance
   test: base rate 0.53 → 0.42 after censoring 6,033 already-decided users.)
3. Report: n users, events/user distribution, outcome base rate, window dates.
4. Rule (from CJE): NEVER fabricate missing data. Fail or filter with logging.

**Gate**: n ≥ ~1,000 users with outcomes (geometry comparisons are underpowered below
~1,000 — at n=220 embedding-choice sign flips in 19–40% of draws).

## Phase 1 — Journey rendering

One plain-text document per user: header (tenure, monetization, account facts) +
weekly activity rollups (top event types with counts) + salient events (purchases,
cancellations, support contacts) in chronological order.

- Target ~120–200 words ≈ 150–250 tokens (words ≠ tokens; MiniLM truncates at 256 tokens).
- Embed the **whole rendered text** — per-line mean-pooling loses signal (dilution costs
  more than truncation: kNN-outcome AUC 0.736 whole vs 0.685 pooled).
- Rendering lever: also produce an ORDINAL variant bucketing magnitudes into words
  ("barely active", "3× usual volume") — embeddings are numerically blind. Tested once
  (acceptance run): the ordinal render ⊕ features hybrid won Gate 1. Compare both
  variants in Phase 2. If a variant wins, it wins for the EMBEDDING channel only — the
  judge still reads the numeric render (judges parse numbers fine).

## Phase 2 — Geometry harness (judge-free, ~$0) — HARD GATE

Compare candidate spaces on outcome-anchored metrics before any judge spend:

- Spaces: (a) z-scored behavioral features (frequency, recency, tenure, monetization,
  breadth — the "boring five"), (b) small sentence embedding (MiniLM-class) on rendered
  text, (c) hybrid = concat[embedding, features/√k]. Skip frontier embedding models:
  on numeric-heavy logs the quality gradient was NEGATIVE (TF-IDF 0.703 > MiniLM 0.689 >
  bge-large 0.678 kNN-outcome AUC).
- Metrics (reference implementation `../round4-embeddings/scale_test.py`):
  1. LOO kNN-8 outcome AUC + paired bootstrap between spaces,
  2. split-half centroid-transfer ARI (map reproducibility),
  3. between-cluster SD of realized outcome rate (heterogeneity capture).
- Reference numbers (OULAD n=1,859): features 0.783 AUC / 0.85 split-ARI; hybrid 0.778 /
  0.87; never ship a map from a space with split-ARI < ~0.7 (TF-IDF's 0.48 map failed to
  reproduce on a disjoint half of the same population).

**Gate 1 (space choice)**: pick the space winning AUC with split-ARI ≥ 0.7; expect hybrid,
but treat the mix as an empirical dial — it flipped with the outcome definition on the
same dataset (REES46: features win 10-day churn, MiniLM edges features on 30-day churn).
**Nuisance-partition check** (found by the fresh-agent test): high split-ARI can be
manufactured by a nuisance variable — clusters that are really "which course/module/region
the user is in" reproduce perfectly without being opportunity structure. For every known
nuisance partition (cohort, module, geography, platform), report cluster purity against
it; if the winning space's clusters are >~60% explained by a nuisance variable, either
residualize it out of the features/rendering or stratify the map within its levels.
Space-choice tie-break (acceptance test): when dAUC CIs overlap zero among qualifying
spaces, prefer lower nuisance purity, then higher heterogeneity ratio. Gate 2 is
evaluated on the CHOSEN space, not per-space. Run clustering metrics at K=4–8 × several
seeds, never a single K.
**Gate 2 (applicability)**: heterogeneity check — if between-cluster/within-cluster
outcome variation is flat (ratio ≲ 0.3; Upworthy content space was 0.18–0.23 across three
embedding families), STOP: maps don't pay on flat surfaces. Deliver that finding instead.

**On gate failure**: iterate Phase 0/1 at most twice (better outcome window, richer
rendering, different eligibility), then stop and report the negative — that IS the
deliverable. Worked example: REES46 e-commerce failed both gates on three outcome
definitions (AUC ≤0.61, het ≤0.26, split-ARI ≤0.66) — anonymous short-window marketplace
browsing without account/lifecycle context is not a mappable surface, and the $0 gate
blocked ~$40 of judge spend (`../round6-rees46/`). Expect richer signal from logged-in
product data with tenure/plan/feature context.

Clustering: KMeans for the harness; HDBSCAN acceptable for the atlas (its noise label fits
density-weighted discovery — don't force sparse users into stories). If using UMAP+HDBSCAN,
run Gate 1's split-half ARI through the FULL pipeline, and compute density/mass from the
kNN graph in the original space — never from UMAP coordinates.

## Phase 3 — Judge elicitation (rank-only)

Per user, one structured call (template: `../round2-pilot/run_judge.py`):
`journey_summary`, `user_state`, `proposed_intervention` (explicit `"none"` allowed),
current-world and intervention-world value estimates, `confidence_0_1`.

- Model: cheap fast judge for the sweep + stronger model on a ~10% subset (measure the
  gradient; haiku≈sonnet on our data, 65% vs 67% directional on real A/B tests).
  Cost anchors: haiku-class ≈ $0.01–0.04/call, sonnet-class ≈ 5×; a 200-call sweep is
  1–2 h single-threaded (the critical path) — use the threaded runner (~6 workers).
- **Judged-subset wiring**: the sweep is a UNIFORM random subsample (document n; a few
  hundred is typical). Cluster mass comes from the FULL population geometry; believed
  ranks come from the judged subset, kNN-propagated over the chosen space. Tag every
  judgment file with its run type (sweep | folklore | resample | dual) and build the
  map from sweep-only — audit panels silently bias cluster mass otherwise.
- Runner discipline: resumable, one run at a time (concurrent runs caused silent
  rate-contention failures), and **verify by counting output files** — never trust
  "0 failures" from progress logs.
- Use the two-world elicitation to force causal reasoning, then **keep only the ranking**
  of believed lift. Magnitudes are anchored junk (93/500 answered exactly "28%";
  magnitude-vs-realized ρ≈0.13).
- Any pairwise comparison: run BOTH orders (slot-B bias 0.55–0.61 in both directions).
  Dual-order is an **uncertainty tier, not a debias trick**: averaging gained nothing
  (0.642 vs 0.650), but order-consistent picks were right 0.686 while order-flipping
  picks were a coin toss (0.500). Downweight or re-elicit the flips.
- Resample a subset ×5 for uncertainty tiers — works for discrete flips and unanchored
  scales; does NOT work on anchored probabilities (corr with error went negative).
- **Known gap** (acceptance test): for outcome-probability products the toolkit has no
  working uncertainty tier — probabilities anchor (resample invalid) and dual-order
  needs a pairwise design. **[PENDING]** workaround to validate: pairwise "which of
  these two users is at greater risk?" on a subset, flip-rate as the tier.
- If magnitude *ordering* is ever needed (e.g. acquisition weighting): add an honest
  reference-class paragraph (the historical effect-size distribution). Validated: median
  believed lift moved 32% → 120% (true 116%) and magnitude-vs-realized ρ 0.05 → 0.29.
  Caveat: directional accuracy dipped 0.650 → 0.605 (within noise, negative sign) — ask
  direction and magnitude in SEPARATE calls.

## Phase 4 — Map assembly

1. Smooth believed-lift *ranks* over kNN-8 in the Phase-2 space — but run the
   diagnostic first: compare smoothed vs raw against the gating outcome and keep
   smoothing only if it helps (+0.22ρ in one validation, −0.03 in another; it is
   variance reduction, never bias correction).
2. Cluster; score clusters by smoothed-believed-rank × mass (density-weighted), with a
   **min-mass floor** (grey out clusters under ~5% mass or n<30 — a 3-user cluster is
   an anecdote) and a mass-cap sensitivity check (raw mass can dominate the ranking).
3. Output: ranked cluster table with mass, believed tier (rank language only), and
   exemplars = top believed-rank journeys NEAR the cluster centroid (both criteria).

## Phase 5 — Cluster stories with the confabulation gate

For each top cluster: contrastive common-thread explanation.
- Exemplars: top in-cluster journeys. Negatives: **hard negatives** — nearest
  out-of-cluster journeys to the centroid (easy negatives let the judge overfit exemplar
  constants; hard negatives + "must generalize, no constants" took held-out rule accuracy
  from 8/12 → 12/12 in the pilot).
- The thread must be stated as a **behavioral rule**, then scored as a classifier on
  held-out in/out journeys (`../round3-oulad/run_thread.py`).
- **Gate (numeric)**: hold out 6 in-cluster + 6 hard-negative journeys (centroid-nearest,
  never shown to the thread judge); the rule must classify ≥10/12. Clusters that fail —
  or were never storied — render greyed-out in the atlas, regardless of how compelling
  the prose is. (Judge narratives systematically outrun their scalars — the story is
  always more persuasive than it is verified.)

## Phase 6 — Audit stack (badges stamped on the atlas)

1. **Folklore audit**: plant a panel of ~30 clearly-thriving users, selected on
   BEHAVIOR ONLY (using outcome fields to pick the panel is itself a leak). The judge
   proposes interventions for ~100% of them (0/110 said "none" in validation; 30/30 in
   the acceptance test, +13.9pp believed). Report the folklore rate on the atlas cover;
   it is the reason absolute claims are suppressed.
2. **Ranking audit** (if any historical experiments exist): judge believed-rank vs realized
   effect ranks. ρ ≥ ~0.2 makes the prior worth using (sim break-even ρ≈0.15–0.2, downside
   ≈ zero because settlement washes out wrong priors).
3. **Journey-specificity audit** (`../round5-audits/run_specificity.py`): blinded judge
   matches interventions back to journeys among 5 candidates (use both random and
   nearest-neighbor distractors). Blind BOTH sides of every shared identifier — user
   IDs and catalog codes (course/product IDs) that appear in intervention and journey
   alike; the reference regex is dataset-specific, rewrite it for yours. Reference:
   0.55/0.65 vs 0.20 chance on OULAD. At-chance = boilerplate wearing journey costumes
   → stop and fix elicitation.
4. **Intervention diversity** (`../round5-audits/diversity_audit.py`): embed + leader-dedup
   proposals (raw AND number-stripped template text). Reference: effective # 166/220,
   top-5 groups ≤11% on OULAD. Collapse to a few generic moves = trivial map. Corollary
   when diversity is HIGH: the cluster-level common-thread step is the only place the
   shared move gets found — its gate (Phase 5) is load-bearing.

## Phase 7 — Output & settlement

- **Atlas artifact**: static HTML — 2-D map, density shading, rank-tier coloring, top-10
  exemplars per cluster, thread rule + audit badge per cluster, folklore rate on the cover,
  "beliefs ≠ estimates" framing in the header.
- **If experiments are possible**: portfolio via UCB acquisition (believed-rank × mass ×
  uncertainty). Run **segment-aggregate** experiments — single-unit reveals leave wrong
  priors standing far too long. Expected value from history: a mediocre judge (ρ 0.15–0.45)
  raised P(find best segment in 8 experiments) from 0.56 to 0.79.
- **If not**: hand off as a prioritized hypothesis backlog with the audits attached, and an
  explicit list of which claims an eventual experiment would settle first.

---

## Pitfalls (each one cost us something)

- Magnitude anchoring (93/500 = "28%"; 0/220 said zero) → ranking only, always.
- Position bias (60% slot B) → randomize AND dual-order pairwise elicitation.
- Narrative–scalar dissociation → prose names the danger while the scalar stays anchored;
  never let the story override the gated numbers.
- Folklore is universal (4/4 datasets) → helpfulness training, not capability; scale won't fix it.
- Easy negatives → confabulated cluster rules that overfit constants.
- Embedding prestige ≠ map quality → bge-large lost to TF-IDF on numeric logs; test per
  dataset with the Phase-2 harness.
- Silhouette is not comparable across spaces → use outcome-anchored metrics.
- UMAP density is an artifact → mass from the kNN graph in original space.
- Leak fields (unregistration dates, refund flags) → audit before rendering.
- Concurrent judge runs → silent failures; count output files.
- Prediction is not the judge's edge (logistic 0.839 > smoothed judge 0.750 > judge 0.715)
  → the judge's value is *generation and prioritization*; don't sell it as a forecaster.

## Status (updated 2026-07-06 after Round 5 vetting)

1. ~~Elicitation variants~~ DONE — dual-order = uncertainty tier; reference-class
   calibration for magnitude ordering (separate calls). Prescriptions folded into Phase 3.
2. ~~Audits 6.3/6.4~~ DONE — implemented + validated (specificity 0.55/0.65 vs 0.20;
   diversity effective # 166/220). Scripts in `../round5-audits/`.
3. ~~REES46 rehearsal Phases 0–2~~ DONE — gates FAIL (true negative, see Phase 2). The
   full Phases 3–7 rehearsal requires a dataset that PASSES the gates: real logged-in
   product data (work) or a public dataset with identity/lifecycle context.
4. ~~Fresh-agent acceptance test~~ RUN 2026-07-07 on OULAD (cold bundle, $9.34): the
   agent reached Phase 5 of 8 unaided — Phases 0–4 + folklore complete, all gates
   computed and honored (split-ARI 0.82, het 0.47, cluster believed-vs-realized ρ=0.94),
   caught the leak field AND invented the leak-cohort censoring this version now
   prescribes. Its 18-item feedback list is folded into this version; full detail in
   `acceptance-test-report.md`. Residual [PENDING]: pairwise-risk uncertainty tier
   (Phase 3 known gap); a rerun through Phase 7 on the next gate-passing dataset.
