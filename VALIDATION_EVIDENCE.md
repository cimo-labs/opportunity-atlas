# Belief Cartography: Round 1 (simulation) + Round 2 (real-judge pilot)

**Date:** 2026-07-01
**Question:** Is "elicit LLM judge beliefs over user journeys → embed → smooth → density-weight →
cluster → explain → experiment" a sound method for devising product interventions?
**Method framing (from discussion):** structured elicitation of an LLM's beliefs into a surrogate
objective over user-journey space, optimized under population density, settled by experiment.
The judge supplies only *ranking*; prior location/scale comes from historical effect sizes.

## Round 1 — Synthetic simulation (`round1-sim/`)

World: 2D latent journey space, mixture-of-6-Gaussians population. Planted true-opportunity
bumps (real winner = high τ × decent mass; hidden gem = highest τ, sparse; mediocre bump) plus a
**folklore bump** (judge believes value, τ≈0) at the *densest* segment. Judge belief =
α·truth + β·folklore + γ·smooth-idiosyncratic-error + query noise. Pipeline: embed (with
controllable warp/nuisance distortion) → kNN-smooth → k-means into 15 regions → region score =
believed mean lift × mass → 8 sequential region experiments, Bayesian UCB. 30 seeds/config.

### Results (see `figures/`)

| Judge quality (realized region-level ρ) | P(find true best) prior-UCB | flat-UCB | random |
|---|---|---|---|
| useless (ρ≈0) | 0.43 | 0.38 | 0.47 |
| mediocre (ρ 0.15–0.45) | **0.79** | 0.56 | 0.65 |
| good (ρ≥0.45) | **0.89** | 0.54 | 0.59 |

- **Break-even is low (ρ ≈ 0.15–0.2), and downside is small.** With experiments as settlement +
  history-calibrated prior scale, even a useless judge costs ≈nothing vs baselines (UCB washes the
  prior out); a mediocre judge already cuts cumulative regret ~2× and halves time-to-find-winner
  (4.3 vs 6.2 experiments). A good judge finds the winner in ~2 experiments vs ~6.
- **The naive pre-experiment map is folklore-dominated**: at β≥1.2, top-1 map pick = folklore
  region 60% of the time (true best only 12%). After 8 experiments: 70% correct. **The map
  without the settlement loop is actively misleading; with the loop it's cheap to fix.**
- **Embedding distortion degrades everything smoothly, and the cheap audit predicts it**:
  rank-corr(true distances, embedded distances) tracks downstream success almost linearly.
  → Always run the pairwise-similarity audit before trusting the map.
- **Smoothing rescues noisy queries**: at high per-query noise, kNN smoothing keeps user-level
  signal (raw queries lose it), confirming smoothing is variance-reduction on the *belief*
  surface (it never fixes bias — that's what experiments are for).

## Round 2 — Real-judge pilot (`round2-pilot/`)

Synthetic B2B SaaS "Relay" ($49/seat/mo): 64 account event logs, 6 planted archetypes with
account-level ground-truth lift by construction: champion_left $4,000 (n=6), power_limit $3,500
(n=8), billing_confusion $1,200 (n=8), onboarding_stall $700 (n=11), feature_misuse $400 (n=9),
healthy $0 (n=14), + 8 mixed/ambiguous. Planted density×lift winner: **power_limit**.
Judge: haiku via `claude -p`, strict JSON (summary, state, intervention, cLTV now/with, confidence).
104 calls, $4.26. Judge never sees archetype labels.

### Results

1. **Ranking audit**: user-level judge↔truth Spearman 0.46; archetype-level 0.77. Two planted
   inversions found: judge under-prices champion_left 3× (diagnoses "pre-churn" correctly but
   doesn't believe an account save is achievable/valuable) and writes off onboarding_stall
   (believed $110 vs planted $700).
2. **Folklore confirmed in the wild**: 0/14 healthy accounts got "none" — the judge *always*
   proposes an intervention, believed lift mean $567 on segments worth $0. The healthy cluster
   ranked **#2** on believed score ($10.8k believed, $350 true). LLM judges do not say "no
   opportunity here."
3. **Pipeline top-1 = planted true best segment** (power_limit cluster, 100% pure), with correct
   segment-specific intervention. But #2 = folklore (healthy), #3 = under-priced hidden gem
   (champion_left, believed $9.5k, true $26.4k) — exactly the sim's geography, so the experiment
   loop is doing real corrective work, not decoration.
4. **Smoothing helped on real judge outputs**: believed-lift↔truth ρ 0.46 → 0.68 (raw-text
   embedding) / 0.60 (judge-summary embedding) after kNN-8 smoothing.
5. **Resample variance is a real uncertainty signal**: judge re-queried 5× on 10 journeys;
   SD on planted-ambiguous (mixed) journeys $925 vs $313 clean; corr(SD, |error vs truth|) = 0.61.
   → uncertainty-aware acquisition has empirical footing.
6. **Confabulation check caught a real failure, and the fix worked**: v1 common-thread rule
   (easy negatives = globally lowest-lift accounts) overfit to exemplar constants
   ("12-14 seats, $588-686 MRR", leaked account IDs) → held-out classification 8/12, in-cluster
   recall 2/6. v2 (hard negatives near cluster centroid + "must generalize, no constants"
   instruction) → **12/12**, scale-free behavioral rule matching planted semantics.
   → Contrast-set difficulty determines rule quality; the rule-as-classifier audit is essential.
   [Scrutiny 2026-07-02: v2's held-out negatives were all healthy accounts (easy); the
   meaningful v1→v2 delta is in-cluster recall 2/6 → 6/6. Don't quote "12/12" without this.]

### Caveats
- Pilot archetypes are vocabulary-separable (embedding ARI=1.0 for both raw and judge-summary
  embeddings) — the pilot validates mechanics, not embedding discrimination on messy real logs.
- "Ground truth" lifts are planted by construction; real-world validity of judge rankings needs
  the historical-A/B-test audit.
- Sim's experiment model assumes region experiments identify mean lift with √n precision —
  real experiments have compliance/interference issues.

## Synthesis — conditions for the method to work

1. Judge region-level rank correlation with truth ≥ ~0.2 (pilot suggests real judges clear this
   on legible structure; verify per-domain with historical experiments).
2. Experiments in the loop, not as an afterthought — the pre-experiment map is folklore-biased
   *by construction of what LLMs are*.
3. Never trust judge levels; take ranking only, calibrate scale from history (CJE stance).
4. Embedding faithfulness audit before trusting the map geometry.
5. Resample-variance as uncertainty input to acquisition.
6. Hard-negative contrastive explanation + rule-as-classifier audit before shipping any
   "common thread" narrative.

## Round 3 — Real data (2026-07-01/02, `round3-upworthy/`, `round3-oulad/`)

### Track A: Upworthy Research Archive (500 real headline experiments, exploratory split)

Same-image arm pairs (headline = isolated treatment), |z|≥2 ground truth, order randomized.

- **Judge fidelity on real experiments**: haiku 65.2% ± 4.2% directional accuracy (chance 50%),
  signed believed-vs-realized lift Spearman **0.36**. Sonnet (n=100): 67.0%, ρ=0.35. The
  model-generation frontier moved: LOLA (2024) found GPT-3.5 ≈ random, GPT-4 marginal; current
  cheap models clear the Round-1 break-even (ρ≈0.15–0.2) with room to spare.
- **Confidence is informative**: acc 0.45 in lowest bin → 0.73 at conf 0.70–0.85.
- **Resample flips predict errors**: winner-flip rate 0.40; error 0.50 when flip-prone vs 0.33 stable.
- **Magnitude estimation weak** (gap-size ρ 0.13 haiku / 0.19 sonnet) — ranking-only stance
  confirmed on a third dataset.
- **No contamination detected**: accuracy flat across prominence quartiles (0.70/0.62/0.64/0.65);
  completion probe: 0% near-verbatim on deployed AND never-deployed headlines (overlap 0.18/0.14).
- **Replay result → applicability condition**: content-region value surface is nearly FLAT
  (between-region mean-lift std 0.16 vs within 0.87; top-2 regions within 5%; best region =
  biggest cluster). Under near-ties, argmax-identification is a knife-edge metric; in value terms
  judge-prior and flat UCB both capture ~96–97% immediately, random loses ~60%.
  **Cartography pays only where the opportunity surface is heterogeneous across segments.**
  Also: prior wash-out requires informative experiments — single-test reveals (n=1, high
  within-region variance) leave a wrong prior standing far longer than region-aggregate
  experiments (the sim's precise settlement was doing real work).

### Track B: OULAD (220 real student journeys, realized withdrawal/failure outcomes)

KKBox/RetailRocket are Kaggle-gated; substituted OULAD (CC-BY, direct download). Largest cohort
(CCC 2014J), observation ≤ day 60, leak-excluded, base rate 0.42.

- **Judge reads real messy logs** — AUC 0.715, calibration monotone (predicted bins 0.25–0.50 /
  0.50–0.75 / 0.75+ → realized 0.26 / 0.52 / 0.80) — **but is strictly dominated by a 5-feature
  logistic** (AUC 0.839; adding judge risk: 0.841). Risk *reading* is not the judge's edge;
  the differentiator is intervention generation + articulation, which observational data cannot
  verify → the design-partner gap is the binding constraint.
- **Folklore 4/4**: 0/110 clearly-healthy students got "none"; believed gain +16.7pp even for
  the 87 who finished well.
- **Real embedding structure is weak** (silhouette 0.10 raw / 0.06 judge-summary) — the pilot's
  ARI=1.0 was vocabulary-trivial, as caveated. Cluster-level believed-gain vs realized-risk
  Spearman: 0.71 raw / 0.54 judge (K=6, directional only). Judge folklore shows up at cluster
  level: "silent dropout risk — post-assessment cliff" cluster believed 17.9pp, realized risk
  0.29 (BELOW the 0.42 base) — the trope reads as danger, reality is benign coasting.
- **Resample-variance FAILED here** (corr with |error| = −0.30, n=10): anchored probability
  outputs compress variance (SD 0.048) until noise dominates. The signal is metric-dependent —
  works for discrete winner flips and unanchored dollar lifts, not anchored probabilities.
- **Thread audit on real data**: hard-negative rule scored 9/12 held-out (6/6 out-of-cluster,
  3/6 in) — rule quality tracks cluster coherence; fuzzy real clusters yield partial rules.
  The rule itself is genuinely operational: "scored well early + still engaged + missed the
  first high-stakes assignment = motivational gap → timed nudge + no-penalty extension."

### Synthesis after Round 3 (what survived, what got refined, what broke)

1. **Survived**: judge fidelity premise (now on 500 real experiments), ranking-not-levels,
   folklore bias (4/4), hard-negative + rule-as-classifier audit, asymmetric payoff of priors.
2. **Refined**: (a) applicability condition — measure opportunity heterogeneity across segments
   BEFORE building a map; flat surface → skip the map, run adaptive experiments on density alone;
   (b) settlement experiments must be informative (aggregate-level power) for the wash-out
   guarantee; (c) resample-uncertainty only on non-anchored output scales.
3. **Broke**: "the judge reads journeys better than simple features" — false on OULAD; a
   5-feature logistic dominates. The unique value is generation of segment × intervention
   hypotheses, not prediction.

**Total LLM spend, all rounds: $22.74** (pilot 4.26, Upworthy 11.51, OULAD 6.97).

## Next decisive experiment
A design partner with real product data AND the ability to run segment-level experiments —
public data cannot verify intervention *quality*, which is now the load-bearing unverified
claim. Interim artifact: blog post at `cimo_website/src/app/blog/belief-cartography/`.

## Post-hoc scrutiny pass (2026-07-02) — raw-output review + decision audit

Adversarial review of the judges' actual outputs and of our own design decisions. Findings:

1. **Upworthy position bias (new finding)**: the judge picks slot B 60% of the time regardless
   of content — accuracy 55.1% when the true winner sits in slot A vs 76.4% in slot B. Our
   order randomization means the 65.2% aggregate is attenuated-not-inflated (balanced acc
   ≈ 0.657), but we queried each pair in ONE order only; both-orders debiasing would likely
   raise measured fidelity. Deployment rule: always query both orders and average.
2. **Lede-leak check (cleared)**: story context came from the winning arm's row; 472/500 pairs
   had identical ledes across arms, and the 28 differing-lede pairs scored LOWER (0.607 vs
   0.655) — no leak.
3. **Scalar anchoring is pervasive**: Upworthy believed lifts clump on 33 distinct values
   (93/500 pairs answered exactly "28%"); OULAD believed gains clump in the mid-teens and
   **0/220 students got 0pp**. The folklore result is partly an *anchoring reflex* on the
   scalar channel — which doesn't soften the conclusion: the scalar channel is exactly what a
   naive deployment would consume.
4. **Narrative–scalar dissociation (new finding)**: in the worst OULAD miss (predicted 0.27,
   student failed), the judge's own summary explicitly names the danger ("activity collapsed
   sharply... disengagement cliff... prior course attempt") while the scalar stays anchored low.
   The judge's text is better than its numbers — one more argument for ranking/text-derived
   signals over scalar outputs.
5. **Pilot "12/12" corrected**: held-out negatives were all healthy (easy). Real improvement =
   in-cluster recall 2/6 → 6/6. OULAD's 9/12 used hard negatives and is the honest benchmark.
6. **Contamination probe re-run clean** (original ran concurrent with the OULAD sweep; empty
   responses would bias toward "no memorization"): replicated — 0% near-verbatim both groups
   (deployed 0.14, undeployed 0.19 mean token overlap).
7. **Near-duplicate pairs**: 9/500 pairs are near-identical headlines (Jaccard ≥0.8), judge at
   chance there (as it should be); distinct-headline accuracy 66.4% — aggregate slightly
   understates skill.
8. **Sim caveat made explicit**: the experiment-loop prior's location/scale used the true
   region-mean distribution ("history-calibrated" idealization). Realistic mis-scaling is
   partially covered by the ranking-only design but was not swept.
9. **Known-fragile numbers** (stated as such, kept): resample-variance failure on anchored
   probabilities (n=10); OULAD cluster-level ρ (K=6, non-significant, directional);
   winner's-curse selection (max-vs-min arms, z≥2) inflates realized magnitudes — direction
   labels near z=2 have a few % error, which attenuates (not inflates) measured accuracy.
10. **Process errors owned**: 30 OULAD judge calls initially failed from running the probe
    concurrently (rate contention) — detected via count mismatch, refilled via resumable runner;
    runner now the pattern to keep. The OULAD runner also swallowed FAILED lines (printed only
    every-25 progress) — fixed expectation: always count output files, never trust "0 failures".

## Round 4 — Embedding model head-to-head (2026-07-06, `round4-embeddings/`)

Question: rounds 2–3 used TF-IDF+SVD-20 as a deliberate placeholder — is the map's weakest
component leaving quality on the table? Compared on outcome-anchored metrics, $0 judge spend:
TF-IDF+SVD vs all-MiniLM-L6-v2 (384d) vs all-mpnet-base-v2 (768d), each in whole-text /
per-line-mean-pooled / judge-summary variants (`compare.py`, canonical numbers `results.txt`).

- **Adopt a modern sentence embedding for the map — for reliability, not prediction.**
  Student-level AUC gains are within noise at n=220 (paired bootstrap, MiniLM vs TF-IDF:
  kNN-outcome dAUC +0.008 [−0.060, +0.076]; smoothed-judge-risk dAUC +0.023 [−0.045, +0.091]).
  The decisive gain is cluster-map stability: believed-gain↔realized-risk Spearman across
  K=4–8 × 5 seeds is mean 0.91 / min 0.71 (MiniLM whole) vs mean 0.80 / **min 0.38** (TF-IDF).
  Round 3's 0.71 headline was a middling draw from a high-variance metric; MiniLM's worst case
  equals TF-IDF's average. The atlas ships the cluster map — reliability there is the point.
- **Raw text > judge-summary embedding, replicated in all 3 families** (kNN-outcome 0.736 vs
  0.689 MiniLM; 0.728 vs 0.656 TF-IDF; 0.725 vs 0.677 mpnet) — and judge-summary spaces are
  also the least *stable* (MiniLM-judge cluster Spearman min −0.26). Round-3 conclusion upheld
  and strengthened: embed raw journeys; use the judge for beliefs, not geometry.
- **Whole-text > per-line mean pooling** (kNN-outcome 0.736 vs 0.685 MiniLM; 0.725 vs 0.696
  mpnet): at these lengths (median 167 words vs MiniLM's 256-token truncation) pooling dilution
  costs more than truncation. For much longer logs prefer long-context embedding models over
  naive pooling.
- **No size gradient: mpnet (768d) ≈ MiniLM (384d)** (kNN-outcome 0.725 vs 0.736; stability
  0.90 vs 0.91). Default to the small fast model.
- **Upworthy flat-surface verdict survives better embeddings**: between/within realized-lift
  ratio 0.18 (TF-IDF) / 0.23 (MiniLM) / 0.21 (mpnet). The applicability condition is a property
  of the world, not an embedding artifact — strengthens Round 3's core claim.
- **Geometry alone ≈ judge at prediction**: judge-free kNN-8 over raw-text MiniLM embeddings
  hits AUC 0.736 vs the judge's 0.715; smoothing judge beliefs in MiniLM space reaches 0.750 —
  still far below the 5-feature logistic (0.839). Third confirmation that outcome prediction is
  not the judge's edge.

Env note: laptop torch 2.1 + numpy 2 bridge is broken — `compare.py` encodes with
`convert_to_tensor=True` then `.tolist()` to dodge it (documented in the script).

## Round 4b — Better model × more examples, at scale (2026-07-06, `scale_test.py`)

Round 4's AUC nulls were a power problem, so: full eligible CCC-2014J cohort (n=1,859,
render byte-identical to the round-3 sample where they overlap), plus bge-large-en-v1.5
(2023 gen) and — the control that mattered — the 5 regex behavioral features as a *space*.
Judge-free metrics only (realized outcomes are in the data), $0. Canonical numbers:
`scale_results.txt`.

- **The model-quality gradient is NEGATIVE on journey logs**: kNN-outcome AUC
  TF-IDF 0.703 > MiniLM 0.689 > bge-large 0.678 (bge vs TF-IDF dAUC −0.025
  [−0.051, +0.001], P(better)=0.03). Journey text is a numeric table wearing prose;
  semantic embeddings blur the click/score signal that exact tokens retain. Bigger/newer
  embedding models are the wrong axis for this data type.
- **Five behavioral features dominate every text space**: knnAUC 0.783 (+0.080 over the
  best text space, P=1.00 on 2,000 paired bootstraps), best heterogeneity capture
  (betwSD 0.258), near-perfect map stability (seed ARI 0.98, split-half ARI 0.85).
  MiniLM+features hybrid matches it (dAUC −0.005, n.s.) while keeping MiniLM's semantic
  texture for cluster interpretation — the right atlas default for logs like these.
- **Round 4's stability ranking replicates at 8.5× n**: split-half centroid-transfer ARI
  MiniLM 0.89 vs TF-IDF 0.48 vs bge-large 0.39. TF-IDF's map barely reproduces on a
  disjoint half — never ship a TF-IDF atlas.
- **Power check**: at n=220 the text-vs-text comparisons flip sign in 19–40% of draws
  (Round 4's nulls were honest); feats-vs-text was detectable even at n=220 (flip ≤1%) —
  the miss was never testing features as a geometry, only as a supervised baseline.
- Coherent with Round 3's theme: unsupervised feats5 kNN 0.783, supervised logistic 0.839,
  judge beliefs 0.715 — boring features carry the predictive signal end to end.
- **Domain caveat**: OULAD journeys are unusually numeric. On genuinely semantic corpora
  (headlines, tickets, chat) neural embeddings should win. The transferable method is the
  harness itself — kNN-outcome AUC + split-half ARI, judge-free — run per dataset before
  trusting any map's geometry.

## Round 5 — Playbook vetting: audits + elicitation + e-commerce dress rehearsal (2026-07-06)

Purpose: vet the playbook's [PENDING] prescriptions experimentally before agent handoff.
Spend this round ≈ $8.2 (program total ≈ $31). `round5-audits/`, `round6-rees46/`.

### 5a. Intervention-diversity audit (Phase 6.4) — PASS, $0
Effective number of distinct interventions 166/220 (OULAD, MiniLM cosine τ=0.8), 160/220
after stripping numbers/IDs; top-5 template groups cover ≤11%. Pilot similar. The
"everything collapses to a generic re-engagement email" failure mode did not occur.
Corollary: with this little individual-level consolidation, the cluster-level common-thread
step is the only place the shared move gets found — it is load-bearing, not decorative.
Caveat: diversity ≠ quality.

### 5b. Journey-specificity audit (Phase 6.3) — PASS, $2.21
Blinded 5-way matching (intervention → which journey?), IDs stripped: accuracy 0.55
(random distractors) / 0.65 (hard = nearest-neighbor journeys) vs 0.20 chance; 80/80
outputs, 0 failures. Interventions are journey-grounded, not boilerplate. (Hard ≥ random
is within overlapping CIs; the finding is both ≫ chance.)

### 5c. Dual-order elicitation (Phase 3) — validated as an UNCERTAINTY TIER, $2.97
200 Upworthy pairs rerun with slots swapped: cross-order consistency 0.77; slot-B pick
rate 0.61 original / 0.55 swapped (bias present in both orders); ensemble accuracy 0.642
≈ single-order 0.650 (no debias gain). The value is the flip signal: consistent picks are
right 0.686, flipping picks are a coin toss (0.500, n=47). Prescription: dual-order as a
deterministic 2-call uncertainty tier — downweight or resample flip-pairs; don't expect
accuracy gains from averaging.

### 5d. Anchoring mitigation (Phase 3) — validated with a caveat, $3.06
Reference-class paragraph (honest sample distribution: median ~115% winner advantage)
de-anchors magnitudes: median believed lift 32% → 120% (true 116%), magnitude-vs-realized
Spearman 0.052 → 0.288 (same 200-pair subset). Cost signal: directional accuracy dipped
0.650 → 0.605 (within noise at n=200 but negative sign). Prescription: rank-only stance
stands; when magnitude *ordering* is needed (acquisition weighting), use reference-class
calibration — ideally in a separate call from the direction question.

### 5e. REES46 e-commerce dress rehearsal (Phases 0–2) — gates FAIL: TRUE NEGATIVE, $0
Full pipeline run on real e-commerce clickstream (2019-Oct, 42.4M events → 3.02M users →
271,658 eligible → 2,500 sampled; obs Oct 1–21). Geometry gates failed on the 10-day churn
outcome (best AUC 0.606, het ratio 0.26, split-ARI 0.58). Honest Phase-0 iteration:
downloaded 2019-Nov, redefined outcomes over a proper 30-day window (churn30 0.23 base,
purchase30 0.21) — gates STILL fail (AUCs 0.59–0.61, het 0.19–0.22, split-ARI ≤0.66).
Verdict: anonymous 3-week marketplace browsing (66-word journeys, no account/lifecycle
context) does not carry mappable opportunity structure; the $0 Phase-2 gate correctly
blocked ~$40 of judge spend. This is the playbook working, and the gate-failure loop
(fail → iterate Phase 0/1 once → re-gate → stop and report) is now modeled end-to-end.
Bonus finding: the features-vs-embeddings mix is OUTCOME-dependent even within one
dataset — features win 10-day churn (P=0.98), MiniLM edges features on 30-day churn
(P=0.96 reversed) — reinforcing "the mix is an empirical dial," never a doctrine.

### Playbook status after Round 5
All three [PENDING] validation items are resolved (6.3, 6.4, Phase-3 elicitation).
Open: a full Phases 3–7 rehearsal needs a *mappable* dataset (gates must pass first) —
the natural candidate is real product data with account context (work), or a richer
public dataset with identity/lifecycle signal. The fresh-agent handoff test remains
the playbook's own acceptance test.

## Artifacts
- `round1-sim/belief_cartography_sim.py`, `round1-sim/results.json`, `round1-sim/make_figures.py`
- `figures/fig2_fidelity.png`, `fig3_folklore.png`, `fig4_robustness.png`
- `round2-pilot/generate_journeys.py`, `round2-pilot/run_judge.py`, `round2-pilot/analyze.py`,
  `round2-pilot/run_thread.py` (v1), `round2-pilot/run_thread_v2.py`, `round2-pilot/thread_result*.json`
- 64 journeys + 104 judgments under `round2-pilot/journeys/`, `round2-pilot/judgments/`
- `round3-upworthy/`: prepare.py, run_judge.py, analyze.py, probe.py, 680 judgments
- `round3-oulad/`: prepare.py, run_judge.py, analyze.py, run_thread.py, 260 judgments
- `round4-embeddings/`: compare.py, results.txt (embedding head-to-head, $0 judge spend);
  scale_test.py, scale_results.txt (full-cohort n=1,859 scale test + behavioral-feature
  spaces; `scale/` artifacts gitignored, regenerable via `--render --embed`)
- `round5-audits/`: diversity_audit.py, run_specificity.py (+80 judgments),
  run_elicitation.py (+400 judgments), diversity_results.txt, elicitation_results.txt
- `round6-rees46/`: prepare.py, nov_outcomes.py, geometry.py, geometry_*.txt,
  out/journeys.jsonl + sample_users.csv + nov_outcomes.csv (raw `data/` gitignored —
  re-download from data.rees46.com)
