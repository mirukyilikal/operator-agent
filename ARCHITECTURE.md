# ARCHITECTURE.md — Verified Delivery Operator

The system is a persistent, registry-driven multi-agent operator that
runs sales for the products its owner registers. This file is ≤2 pages
per the brief. The full interim world is in the architecture document
(`WEEK 3 — THE OPERATOR AGENT`).

## Agents, roles and tools

One Lead Agent and five specialist agents, all instances of one agent
schema (registry-driven — adding an agent is an entry, not code).

| Agent | Role | Tools |
|---|---|---|
| A001 Lead | Plan, assign, monitor, report, resolve conflicts | Agent/Product/Rules Registry, Pipeline DB, Memory, Scheduler, Approval Queue, Trace Store |
| A002 Research | Find and qualify prospect teams; compute qualification score | Market Directory, Company Profiles, Product Registry, Evidence Repo, Prospect Memory |
| A003 Communication | Draft/send outreach, answer questions, handle objections, detect opt-out and injection | Mail Sandbox, Prospect Memory, Product Registry, Evidence Repo, Policy Engine |
| A004 Meeting | Schedule qualified calls with the owner | Calendar Sandbox, Approval Queue, Pipeline DB, Prospect Memory |
| A005 Pilot | Submit approved pilots through Factory Contract v1, track delivery, update customer | Product Registry, Approval Queue, Factory v1 Adapter, Order Status, Pipeline DB, Mail Sandbox |
| A006 Evaluation | Review traces, measure completion, cost, failures; recommend improvements | Trace Store, Evaluation Dataset, Cost Tracker, Metrics |

## How work moves between agents

Events (reply, new prospect, owner decision, pilot status, follow-up
due) or the heartbeat start work. The Lead Agent creates a plan and
assigns tasks. Each specialist runs through the same executor: load
record → build context from recipe → call Model Gateway → validate →
Policy Engine → act → trace → write memory. Results return to the Lead,
which updates the pipeline and the owner report.

## Where one agent was chosen over several, and why

- **One Communication Agent for all conversation**, not one per prospect:
  the context recipe already scopes it to one prospect's file, so a
  per-prospect agent would add instances without adding isolation.
  Cost: a single agent must re-build context per prospect (measured:
  per-prospect context stays small, ~1 prospect file + offer + history).
- **One Lead Agent, not a graph of leads**: the business is small (33
  teams, 4 weeks); a multi-lead graph would add coordination cost with
  no measured gain. Anthropic's multi-agent finding (15× tokens, poor
  fit when agents share context) applies here — the agents *do* share
  the pipeline and product registry, so fewer agents is cheaper.
- **Evaluation as a separate agent**: it reads traces, not conversations;
  keeping it separate enforces the context boundary (no customer data
  enters the Evaluation Agent).

## Persistence and resume

Checkpoints persist run state (LangGraph-style: checkpointer for one
thread, store for long-term memory). Message states: PENDING →
POLICY_CHECKED → APPROVED → SENDING → SENT (plus BLOCKED, CANCELLED,
FAILED_REQUIRES_REVIEW). Pilot states: DRAFT → AWAITING_OWNER_APPROVAL
→ APPROVED → SUBMITTING → SUBMITTED → TRACKING → DELIVERED (plus
REJECTED, BLOCKED, FAILED_REQUIRES_RECONCILIATION). Every external
action carries a unique action ID + idempotency key; on restart the
system queries `order_status` before re-submitting (SC03).

## Policy tiers

ACT / ACT_AND_NOTIFY / WAIT_FOR_APPROVAL / NEVER. RULES.md holds 14
owner rules (OR-01…OR-14); each maps to a Policy Engine tier (R01–R12
in the interim doc). Approval is bound to exact action, recipient,
product version, price and payload (OR-08, §9.3).

## How a new product, owner rule or agent enters

- **New product**: a Product Registry entry (schema in `registries/products.yaml`)
  with evidence links and status; no code change. P002 (Backlog Triage
  Assessment) is the proof — added as a draft entry, no code changed.
- **New owner rule**: a RULES.md entry + Rules Registry entry; the
  Policy Engine cites it. No agent code change.
- **New agent**: an Agent Registry entry (schema in `registries/agents.yaml`)
  run by the same executor; no code change.

## Models

Three routes via the Model Gateway (`model_gateway.py`): Gemini
`gemini-3.1-flash-lite` (primary), Groq `openai/gpt-oss-120b`
(secondary), OpenRouter `openrouter/free` (free fallback). Routing
table by task type; every call records provider, model, tokens and
estimated cost into the trace. Pricing constants are in
`model_gateway.py`.