# Playbook Acceptance-Test Report — Fresh-Agent Run on OULAD-style VLE Data

Reconstructed 2026-07-18 from the executing agent's own context after `/private/tmp`
was purged (all on-disk artifacts under `scratchpad/handoff-test/results/` lost).
Numbers marked **[exact]** were read directly from tool output during the run and are
quoted verbatim; numbers marked **[approx]** are reconstructed from memory or were
in flight when state was lost.

Executor: fresh implementing agent; working context = the handoff directory only
(PLAYBOOK.md, PRODUCT.md, data/, four reference-script dirs). No access to FINDINGS.md
or any prior-round context. HARD budget $15 judge spend.

---

## 1. Run summary

- **Dataset**: online-university VLE event data (OULAD schema). 32,593 enrollment rows
  (student × module × presentation), 10.66M clickstream rows, 22 module-presentations,
  presentations 234–269 days long. **[exact]**
- **Unit of analysis**: enrollment (same student may appear in several; treated as
  separate journeys, logged).
- **Observation window**: enrollment-time facts + all behavior with day ≤ 56 (first 8
  weeks; day 0 = course start). Chosen because PRODUCT.md pins the decision context to
  early-presentation pilots and most modules have 1–2 assessed TMAs inside 8 weeks.
- **Outcome**: bad = `final_result ∈ {Withdrawn, Fail}`; outcome window day 57 → end.
- **Eligibility / leak-cohort exclusions** **[exact]**:
  - 45 rows missing `date_registration` → dropped (filter-with-logging rule).
  - 6,033 enrollments unregistered on/before day 56 → dropped (outcome realized inside
    the observation window; not interventable at the pilot decision point).
  - 9 registered after day 56 → dropped (no observable window).
  - **Eligible n = 26,506**, bad-outcome base rate **0.420**
    (Pass 12,357 / Fail 7,034 / Withdrawn 4,091 / Distinction 3,024).
  - Data-quality: 93 Withdrawn rows had no unregistration date → kept, logged.
- **Leak-field audit**: `final_result`, `date_unregistration`, all events with
  day > 56 excluded from journeys; kept with justification: assessment schedule
  (known in advance), in-window submissions/scores/banked flags, enrollment-time
  demographics (age band, education, IMD, disability), credits, prev attempts,
  registration lead, course metadata. `gender`/`region` omitted editorially (word
  budget), not as leaks.
- **Working sample**: uniform random n=6,000 (seed 0) of the eligible pool for all
  downstream phases (compute-bounded; ≥ the 1,000 power floor; uniform to keep mass
  unbiased). Clicks/user in window: median 352, p10 45, p90 1,303; 2.2% zero-click.
  **[exact]**
- **Rendering**: one plain-text doc per enrollment — header, assessment schedule,
  pre-course + weeks 1–8 rollups (top-3 activity types), submissions with scores /
  "NO submission recorded by day 56", last-activity tail. Median 179 words (p10 142,
  p90 193) **[exact]**. Two variants: A numeric counts; B ordinal buckets
  ("no/light/moderate/heavy/very heavy activity", nonzero weekly-click quantile edges
  16/45/104/194 **[exact]**) per the playbook's [PENDING] magnitude-bucketing lever.
- **Features ("boring five")**: log1p total clicks + active days (frequency),
  days-since-last-activity (recency; zero-click fallback = registration date),
  registration lead (tenure), studied_credits (monetization analog), distinct activity
  types (breadth); z-scored, 6 columns.

## 2. How far the run got

| Phase | Status |
|---|---|
| 0 — data audit & outcome | **COMPLETE**, gate PASS |
| 1 — journey rendering | **COMPLETE** (6,000 journeys × 2 variants + features) |
| 2 — geometry harness | **COMPLETE**, both hard gates PASS ($0) |
| 3 — judge elicitation | **COMPLETE**: 180-user haiku sweep + 15-user sonnet gradient + 30-user folklore panel; 224/224 judgment files verified, 0 failures **[exact]** |
| 4 — map assembly | **COMPLETE** (K=6 map on the 180 judged users) |
| 5 — cluster stories + confabulation gate | **IN FLIGHT at loss of state**: launched for top-3 clusters (c0, c5, c3); sonnet thread articulation had started; no held-out accuracies observed before the purge → gate **NOT SCORED** |
| 6 — audit stack | 6.1 folklore **COMPLETE**; 6.2 ranking audit SKIPPED (no historical experiments — playbook conditional not met); 6.3 specificity + 6.4 diversity **NOT RUN** (scripts written & adapted, blocked behind Phase 5 in the one-run-at-a-time queue) |
| 7 — atlas | **NOT BUILT** (generator script written and numpy-2-patched; awaited Phase 5/6 outputs) |

Last verified live state: 224 judgment files on disk, cumulative judge spend **$9.34**
**[exact]**; Phase 5 subsequently spent an unknown further ≤ ~$0.5 **[approx]** before
processes were stopped. Total spend ≈ **$9.3–9.8 of $15** — under budget.

## 3. Gate scorecard

| Gate | Value | Threshold | Verdict |
|---|---|---|---|
| Phase 0: users with outcomes | 26,506 | ≥ ~1,000 | **PASS** [exact] |
| Gate 1: space choice — chosen hybrid_B split-ARI | 0.82 (min 0.73 over 5 seeds) | ≥ 0.7 | **PASS** [exact] |
| Gate 1 disqualification: raw AUC winner minilm_B (0.724) split-ARI | 0.68 | ≥ 0.7 | correctly REJECTED [exact] |
| Gate 2: heterogeneity ratio (chosen space) | 0.47 (between-cluster SD 0.211 ≈ 21pp) | ≥ ~0.3 | **PASS** [exact] |
| Phase 5: rule-as-classifier on 12 held-out | not scored (in flight) | ≥ 10/12 (self-set; playbook gives none) | **N/A** |

## 4. Key numbers

**Phase 2 geometry table** (n=6,000, base rate 0.416, K=6, 5 seeds) **[exact]**:

| space | kNN-8 outcome AUC | split-ARI mean (min) | het between-SD | het ratio |
|---|---|---|---|---|
| features (boring five) | 0.684 | 0.80 (0.74) | 0.212 | 0.48 |
| minilm_A (numeric render) | 0.712 | 0.98 (0.97) | 0.151 | 0.32 |
| minilm_B (ordinal render) | 0.724 | 0.68 (0.67) | 0.138 | 0.29 |
| hybrid_A | 0.698 | 0.81 (0.70) | 0.211 | 0.47 |
| hybrid_B | 0.703 | 0.82 (0.73) | 0.211 | 0.47 |

Paired bootstrap dAUC **[exact]**: minilm_B − minilm_A **+0.013 [+0.001, +0.024]**
(ordinal bucketing IS visible to the semantic channel — the [PENDING] lever validated
directionally); minilm_A − hybrid_B +0.009 [−0.005, +0.022] (tie); hybrid_B − features
+0.019 [+0.010, +0.029]; minilm_A − features +0.027 [+0.013, +0.041].

**Covariate-dominance check [exact]**: minilm_A K=6 clusters vs course module:
ARI 0.45, mean top-module purity **0.78** (its 0.98 split-ARI reproduces the course
catalog, not behavior). hybrid_B and features: ARI 0.07, purity 0.34.
→ **Chosen space: hybrid_B** = concat[unit-norm MiniLM(ordinal render), z-features/√6]
(deviation from the literal "AUC winner" rule; justified by statistical tie +
module-dominance + het 0.47 vs 0.32; the judge still read the numeric render A).

**Phase 3**: sweep 180 haiku calls, ~$0.037/call, $6.64; **0/180 "none"**, 0/180
zero-lift, mean believed lift +20.3pp (recorded only as anchoring evidence) **[exact]**.
Sonnet subset n=15 (~$0.19/call): haiku↔sonnet believed-lift rank Spearman **0.44**
**[exact]** — kept haiku for the sweep. ×5 resampling skipped: elicited scale is an
anchored probability, which the playbook itself says resampling can't tier (deviation
logged). Dual-order N/A (no pairwise comparisons in this design).

**Phase 4 map** (180 judged, K=6; score = mean smoothed believed rank × mass) **[exact]**:

| rank | cluster | mass | smoothed believed rank | realized bad rate | tier |
|---|---|---|---|---|---|
| 1 | c0 | 29% (n=53) | 0.50 | 0.28 | Top priority |
| 2 | c5 | 22% (n=39) | 0.57 | 0.38 | High |
| 3 | c3 | 13% (n=24) | 0.68 | 0.74 | Elevated |
| 4 | c4 | 17% (n=31) | 0.40 | 0.37 | Middle |
| 5 | c1 | 17% (n=30) | 0.34 | 0.03 | Lower |
| 6 | c2 | 2% (n=3) | 0.72 | 1.00 | Lowest (tiny) |

Cluster-level Spearman(believed rank, realized bad rate) = **0.94** (6 pts, coarse)
**[exact]**. User-level Spearman: smoothed 0.34 vs raw 0.37 — smoothing did NOT help
at user level here (pilot had 0.46→0.68) **[exact]**. Top-3 storied clusters: c0, c5,
c3. Qualitative reads **[approx]**, from exemplar inspection before loss: c0 ≈ broad
moderately-engaged mainstream with mixed early TMA results; c5 ≈ engaged-but-slipping
(activity decay / weak second assessment); c3 ≈ high-risk minimal-engagement with
missed early submissions. Thread rules were being articulated when state was lost.

**Phase 6.1 folklore [exact]**: panel of 30 clearly-thriving students (behavior-only
selection: all due assessments submitted, mean score ≥ 85, active ≥ 8/9 week-slots,
above-median clicks): judge proposed interventions for **30/30** — folklore rate
**1.00**, mean believed lift on the thriving **+13.9pp** (median +12.5pp). Replicates
the playbook's universal-folklore finding (0/110).

**Spend**: $9.34 verified at 224 files; ≈$9.3–9.8 final **[approx]**. Under the $15 cap;
the $15 cap itself forced sweep 220→180 (documented, playbook-sanctioned).

## 5. Playbook feedback (the point of the exercise), ranked by severity

### High severity

1. **Gate 1 is blind to nuisance-partition reproducibility.** Split-half ARI rewards
   any reproducible structure, including trivial covariate identity. Here the numeric
   MiniLM space posted split-ARI 0.98 because its clusters were 78% course-module
   pure (ARI vs module 0.45) — a map of the course catalog, not of student behavior —
   while ALSO winning AUC among ARI-qualified spaces. The literal Gate-1 rule ("pick
   the AUC winner with split-ARI ≥ 0.7") selects this degenerate space. The playbook
   needs: (a) a mandatory covariate-dominance check (cluster purity / ARI against
   known nuisance labels: course, cohort, platform, geography), (b) an explicit
   tie-breaking rule when AUC differences are inside the paired-bootstrap CI (I chose
   the tied space with 0.47 vs 0.32 heterogeneity and no module dominance), and
   (c) a statement of whether Gate 2 heterogeneity participates in space CHOICE or
   only in the go/no-go.
2. **Phase 3's uncertainty toolkit self-cancels for outcome-probability products.**
   The prescribed two-world elicitation on a churn/completion product naturally elicits
   anchored probabilities; the playbook's own caveat says ×5 resampling "does NOT work
   on anchored probabilities", and dual-order applies only to pairwise designs. Net:
   for the most common product shape, the playbook prescribes NO working uncertainty
   tier. It should either specify an unanchored two-world scale (e.g. ordinal outcome
   tiers, or rank-among-peers) or explicitly bless running without uncertainty tiers.
3. **Judged-subset ↔ population wiring is unspecified.** Nothing says how many users
   to judge, that the judge sample must be uniform for mass to mean anything, that
   Phase 4 clusters the judged subset (vs the full population with transfer), or how
   run types should be segregated. Concretely: the folklore panel produces judgment
   files in the same format/location as the sweep; without an invented tagging
   convention and an explicit filter, thriving-selected panel users silently enter
   the map and bias mass. This nearly happened; I patched it mid-run.
4. **Phase 5 confabulation gate has no numeric pass criterion.** "Fails held-out
   validation" is not operational: no accuracy threshold, no held-out n, no guidance
   on class balance (6 in / 6 out?) or on whether held-out negatives should also be
   hard. I invented ≥10/12 on 6+6 centroid-nearest. The 8/12→12/12 reference implies
   n=12 but a pass line is never stated. Also unstated: whether clusters below the
   storied top-k render normally or greyed on the atlas.

### Medium severity

5. **Leak COHORTS are not covered, only leak FIELDS.** In any churn-like dataset, some
   users' outcomes are realized inside the observation window (here 6,033 enrollments
   unregistered by day 56 — 19% of the population, heavily Withdrawn). Excluding them
   changes the base rate from ~0.53 to 0.420 and changes what "Withdrawn" means in the
   outcome. The playbook needs a paragraph on eligibility-at-decision-point censoring:
   who is interventable at pilot time, and the double role of the churn timestamp as
   both outcome component and censoring variable.
6. **"Boring five" underspecified.** May frequency span multiple columns? What is
   recency for zero-activity users (the no-fabrication rule collides with needing a
   numeric value — I fell back to registration date and logged it)? Do enrollment-time
   covariates (prev attempts) belong? And in the hybrid, "features/√k": k = number of
   feature columns? Must the embedding be unit-normalized first? (Reference `st_encode`
   does NOT normalize; hybrid geometry silently depends on this. I unit-normalized and
   documented.)
7. **When a render variant wins for embeddings, what does the JUDGE read?** The ordinal
   lever is framed purely as an embedding fix, but adopting it changes the rendered
   artifact. I split: ordinal text → embedding, numeric text → judge. Reasonable, but
   invented; the playbook should state that judge input and embedding input may differ
   and give the default.
8. **Cluster scoring "smoothed-believed-rank × mass" needs guardrails.** Mass dominates:
   a 29%-mass cluster at rank 0.50 outranks a 13%-mass cluster at rank 0.68 — arguably
   backwards for "highest-value opportunity"; and a 2%-mass n=3 cluster still receives
   a tier. Needs: a minimum-n floor, a note on the rank-vs-mass trade-off (or a UCB-style
   formula reference), and whether tiny KMeans clusters should be treated as HDBSCAN-style
   noise.
9. **Smoothing is presented as unconditionally beneficial; it wasn't here.** Pilot
   ρ 0.46→0.68 vs this run's user-level 0.37→0.34 (slightly worse). Fine for variance
   reduction on beliefs, but the playbook should add a cheap diagnostic (compare raw vs
   smoothed against the outcome, or split-half of the belief surface) instead of the
   bare prescription.
10. **Specificity-audit blinding rules don't generalize.** The reference blinds
    student IDs via a dataset-specific regex (silently no-ops on other ID formats)
    and says "week numbers/scores stay". It says nothing about non-ID identifiers
    that appear on both sides — course/presentation codes here — which let the
    matcher win on catalog identity rather than journey content. I stripped codes
    from the intervention side only; the principle ("remove anything that indexes a
    catalog entity; keep journey-content specifics") should be stated.
11. **Folklore panel construction unspecified.** "Plant a panel of clearly-thriving
    users": thriving by what definition, selected how, n=? Selecting on OUTCOME would
    be a subtle leak of exactly the kind Phase 0 bans; I used behavior-only criteria
    (all assessments submitted, mean ≥85, ≥8/9 active weeks, above-median clicks,
    n=30). Codify behavior-only selection.

### Low severity

12. **No cost/runtime anchors.** Haiku ≈ $0.037/call on ~1.4k-token journey prompts;
    sonnet ≈ 5× that; a 180-call sweep at 4 workers took ~2 h and the one-run-at-a-time
    rule makes it the critical path. A budgeting table and a "probe 5 calls first"
    instruction would have saved planning cycles (I did both, but by invention).
13. **K=6 is load-bearing but never justified.** All reference metrics and my run fix
    K=6; the atlas's cluster count is a product decision. The playbook should either
    prescribe a K-sensitivity pass (compare.py's `--stability` exists but is buried)
    or explain why 6.
14. **Word target vs truncation limit straddle.** ~150–250 words ≈ 200–330 MiniLM
    tokens, i.e. the upper half of the target already exceeds the ~256-token truncation
    the same bullet warns about. Tighten to ~150–200 words or specify tokens.
15. **The scratch-cwd requirement for CLI calls is unexplained.** Reference scripts
    hardcode an absolute scratchpad path; nothing says WHY the subprocess cwd matters
    (presumably: isolate the judge from any project CLAUDE.md/context). State the
    intent so an agent in a different tree can honor it (I used an empty dir inside
    results/).
16. **"Exemplars: top in-cluster journeys" is ambiguous** — nearest-centroid, highest
    believed rank, or both? Held-in/held-out selection geometry (hard vs random) for
    the Phase 5 classifier is likewise unstated; I used centroid-nearest everywhere.
17. **Environment landmines live outside the playbook.** The torch/numpy bridge
    workaround exists only in compare.py's `st_encode` docstring, and NumPy 2 removed
    `ndarray.ptp` (bit my atlas script). One "environment notes" box would help.
18. **Wording nit on Gate 2**: "ratio ≲ 0.3" — is a single space at 0.29 a fail for
    that space or for the surface? With other spaces at 0.47 the surface clearly isn't
    flat; say Gate 2 is evaluated on the best qualifying space.

**What worked well (keep)**: the $0 Phase-2 harness caught both the ordinal-instability
and the module-dominance problems before any judge spend; the folklore audit replicated
exactly (30/30); resumable-runner + count-files discipline made the purge survivable up
to Phase 4; the rank-only stance was easy to honor end-to-end.

## 6. Notes for the next agent running this cold

- Launch the judge sweep as early as gates allow; it is the wall-clock critical path
  (~2 h for 180 calls at 4 workers, one runner at a time). Run $0 audits (diversity)
  and write Phase 4–7 scripts while it runs.
- Before trusting split-ARI, crosstab candidate-space clusters against every known
  nuisance covariate (course/module/cohort). High ARI + high purity = catalog map.
- Tag every judge-call file with its run purpose (sweep/panel/strong) and filter map
  assembly to the uniform sweep only.
- Probe 5 calls, then size the sweep to budget; sonnet ≈ 5× haiku here.
- Select folklore panels and Phase-5 exemplars on in-window behavior only — never on
  outcome.
- Environment: import `st_encode` from round4-embeddings/compare.py for ALL embedding
  (torch/numpy bridge workaround); NumPy 2 removed `ndarray.ptp` (use `np.ptp`);
  python stdout is block-buffered under nohup — empty logs do not mean dead processes
  (check `pgrep` before relaunching).
- Journeys at ~180 words: whole-doc embed, and keep the ordinal-render variant in the
  Phase-2 lineup — it beat numeric on AUC here and stabilized inside the hybrid.
