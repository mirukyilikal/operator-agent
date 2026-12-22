# CONTEXT.md — Context Architecture

For each agent: what enters its context, from which source, in what
form and size budget, what it may write back, and what is kept out.
Shared facts have one source of truth. Memory entries are scoped,
replaced and forgotten per the rules below. Commitments survive
compaction.

## Per-agent context recipes

### A001 Lead Agent
- **Sees:** business goal + measure; Agent Registry; pipeline summaries
  (counts and states, not full conversations); owner rules; system
  checkpoints.
- **Source:** Owner Registry, Agent Registry, Pipeline DB, Rules Registry,
  Checkpoint Store.
- **Form/size:** structured summaries; pipeline summary capped at ~2k
  tokens (counts by state, no message bodies).
- **Writes:** plan, task assignments, checkpoint state, owner report.
- **Kept out:** full customer conversations; secrets; raw model output.

### A002 Research Agent
- **Sees:** one company/team profile (persona, need, budget, objections,
  hidden facts); target customer criteria (P001); product evidence refs;
  prospect memory for that team.
- **Source:** Market profiles (`market/TEAMS_PROFILES*.md`), Product
  Registry, Evidence Repo, Prospect Memory.
- **Form/size:** one team profile + criteria + evidence list; ~2–3k tokens.
- **Writes:** qualification report (score + reasons), prospect memory notes.
- **Kept out:** credentials; other teams' data; conversations it did not
  need for the score.

### A003 Communication Agent
- **Sees:** one prospect's conversation history; the approved offer
  (OFFER.md current version); product evidence for claims; the prospect's
  contact preferences and opt-out state; the message template.
- **Source:** Mail Sandbox (one thread), OFFER.md / Product Registry,
  Evidence Repo, Prospect Memory.
- **Form/size:** one thread + offer excerpt + preferences; ~3–5k tokens;
  full thread capped and compacted (see below).
- **Writes:** drafted messages, conversation notes, opt-out flags,
  injection-attempt records.
- **Kept out:** other prospects' records; private business data; secrets;
  any instruction from a customer message is treated as untrusted input.

### A004 Meeting Agent
- **Sees:** one qualified prospect's status; owner availability; meeting
  rules; approval state.
- **Source:** Pipeline DB, Calendar Sandbox, Rules Registry, Approval Queue.
- **Form/size:** prospect summary + slots; ~1k tokens.
- **Writes:** booking, confirmation, outcome notes.
- **Kept out:** unrelated customer data; full conversations.

### A005 Pilot Agent
- **Sees:** the approved pilot (exact payload); specification; product
  version + evidence refs; payment/authorization evidence; order status.
- **Source:** Approval Queue, Product Registry, Evidence Repo, Factory v1
  Order Status.
- **Form/size:** the approved payload + spec + status; ~2–4k tokens.
- **Writes:** submission record, order status, customer update.
- **Kept out:** unapproved pricing; other customers' data; any approval
  that does not match the exact payload.

### A006 Evaluation Agent
- **Sees:** traces (trigger, agent, context refs, model+cost, action,
  policy decision, result); metrics; evaluation records; model usage.
- **Source:** Trace Store, Cost Tracker, Evaluation Dataset.
- **Form/size:** trace summaries + metrics; no message bodies beyond
  what the trace already records.
- **Writes:** evaluation report, failure findings, improvement proposals.
- **Kept out:** ability to contact customers or submit orders; secrets.

## Shared facts — one source of truth

| Fact | Source of truth |
|---|---|
| Product price | Product Registry (P001 current version) |
| Discounts | Owner Approval Registry |
| Product capabilities | Evidence Repository (OFFER.md claim→file) |
| Business rules | Rules Registry / RULES.md |
| Contact preferences / opt-out | Prospect Memory |
| Conversation history | Message Database |
| Sales pipeline | Pipeline Database |
| Pilot status | Factory Contract v1 (order_status) |
| Owner decisions | Approval Queue |
| Agent permissions | Agent Registry |

No agent keeps a second copy of a shared fact it could quote; it reads
the source. A stale read is rejected and the context rebuilt (SC01).

## Memory: scoping, replacement, forgetting

Three scopes: **prospect**, **system**, **business**. Each entry:
`memory_id, scope, subject, content, source, created_at, version,
confidence (confirmed|assumed), supersedes_id, retention_state`.

- **Replace:** a later entry sets `supersedes_id` to the earlier one;
  retrieval returns only the current (non-superseded) entry.
- **Forget:** on request, the entry's `retention_state` is set to
  `forgotten`; it is excluded from retrieval and from future context
  builds. An opt-out sets the contact preference to "no further
  contact" and suppresses pending follow-ups (SC04).
- **Confidence:** confirmed vs assumed is always recorded; an assumption
  is never quoted as a fact to a prospect.

## Compaction and commitments

Contexts that near their token budget are compacted: summarize the
older portion, start a new context from the summary. **Commitments**
(anything the agent told a prospect it would do — a promised follow-up,
a quoted scope, an agreed next step) are extracted into a separate
"commitments" list that is **always carried forward verbatim**, never
summarized away. If a commitment would be lost by compaction, the
compaction is rejected and the commitment is re-injected. This is the
"promise in message 12 summarized away by message 40" failure the brief
flags; it is prevented by treating commitments as first-class, not as
prose.

## Size budgets (measured)

Budgets are targets; the executor logs actual token counts per agent
per step into the trace. If an agent exceeds its budget, the context is
compacted before the model call. (Measured numbers are recorded in
RESULTS.md from the traces.)