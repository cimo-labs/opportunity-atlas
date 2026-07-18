# Product Brief — TEMPLATE (fill in before handing to the agent)

The implementing agent gets this file + PLAYBOOK.md + your data. Everything the agent
knows about your product comes from here — write it like a brief for a new hire.

## Product

<2-4 sentences: what the product is, who uses it, what a "user" and a "session" mean,
the monetization model, and the lifecycle (trial → paid? browse → purchase? enroll →
complete?).>

## Data

<One entry per file/table. For each: grain (one row = ?), key columns, join keys,
time semantics (event time vs ingestion time, timezone), and any known quirks.>

- `events.csv` — one row per user event: user_id, timestamp, event_type, properties...
- `users.csv` — one row per user: signup date, plan, ...

## Business question

<What decision will the opportunity atlas inform? Who consumes it? e.g. "which user
segments have the highest-value intervention opportunities to reduce churn, and what
should those interventions be — to plan next quarter's experiment portfolio.">

## Outcome signal for gating

<The realized outcome the geometry gates audit against — churn / conversion /
retention / completion. Give the exact column + definition + any exclusions. This is
for AUDITING the map's geometry, not something the judge sees.>

## Decision context

<When would interventions ship relative to the journey? This sets the observation
window — beliefs must be built only from behavior observable BEFORE the intervention
point. Also list any fields that leak the outcome (cancellation timestamps, refund
flags, unregistration dates) — the agent must exclude them from journeys, and will be
audited on it.>

## Known nuisance partitions

<Variables that partition users but are NOT opportunity structure: course/module,
geography, platform, acquisition channel. The Phase-2 nuisance-purity check runs
against these.>
