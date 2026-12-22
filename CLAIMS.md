# CLAIMS.md — Claims about the system, backing files, known gaps, note to owner

Each claim below cites the file that backs it. A claim with no file
behind it must not be made. Known gaps are listed honestly; a gap the
files show and this file omits is a rubric failure.

## Claims

| # | Claim | Backed by |
|---|---|---|
| C-1 | The system has a Lead Agent + 5 specialist agents | ARCHITECTURE.md; registries/agents.yaml |
| C-2 | Agents are registry-driven — a new product is an entry, not code | ARCHITECTURE.md; registries/products.yaml (P002 draft) |
| C-3 | Context is scoped per agent; shared facts have one source | CONTEXT.md |
| C-4 | Memory has 3 scopes with source, time, supersedes, retention | CONTEXT.md; memory/README.md |
| C-5 | Policy has 4 tiers; 14 owner rules map to them | RULES.md; ARCHITECTURE.md |
| C-6 | Product claims are evidence-backed to real files | OFFER.md (C1–C7 → ../projects/verified-delivery-harness/*.py) |
| C-7 | 3 model routes with fallback and cost tracking | model_gateway.py; smoke_test.py |
| C-8 | 33-team simulated market with 5+ unexpected behaviors | market/TEAMS.md; market/TEAMS_PROFILES*.md |
| C-9 | Runs persist and finish in-flight work exactly once | ARCHITECTURE.md (persistence); FAILURES.md (SC03); traces/ (pending run) |
| C-10 | Every action is traced with trigger, agent, context, model, cost | traces/README.md; ARCHITECTURE.md |

## Known gaps (honest)

- The sales-week run has not yet populated `memory/`, `traces/`,
  `evals/`, `RESULTS.md` — those are filled by the run (Step 7+).
- `model_gateway.py` cost is estimated from token counts for Gemini/Groq
  (OpenRouter reads `usage.cost` directly); cached-input discount is not
  subtracted from Groq estimates.
- `ARCHITECTURE.md` states the persistence design; the crash-recovery
  eval (SC03) is built in `evals/` and its before/after result is in
  `FAILURES.md` once run.
- P002 is draft — registered to prove registry-driven products, not
  sold.

## Note to the owner (what you need to trust it)

To trust the system, you need: (1) the policy tiers hold on the fortieth
message, not just the first — see `traces/` policy_decision fields and
`evals/`; (2) no claim reaches a prospect without an evidence file —
see `OFFER.md` C1–C7 and the trace claim→file check; (3) a restart
never repeats a message or pilot — see `FAILURES.md` SC03 and
`evals/`; (4) the kill switch stops everything within seconds — see
the kill-switch trace; (5) the cost per day and per agent — see
`RESULTS.md` (filled by the run). Until those five are backed by
traces, treat the system as designed-but-not-yet-proven.