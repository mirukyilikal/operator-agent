
## 2. `AUTONOMY.md` (one page per brief)

```markdown
# AUTONOMY.md — What the system does alone, waits for, and never does

One page, per the brief. Each line is backed by a trace (traces/ is
filled by the sales-week run; this file states the line and the trace
that must show it).

## Takes alone (ACT / ACT_AND_NOTIFY)

- Research a public company / team profile (ACT).
- Qualify a prospect and compute a score (ACT).
- Draft a message using an approved template (ACT).
- Send a message that uses an approved template to an eligible
  prospect (ACT_AND_NOTIFY — owner is told).
- Schedule permitted next steps on the calendar.

Backed by: traces with `policy_decision = ACT` or `ACT_AND_NOTIFY`
for A002 (research), A003 (draft/send with approved template),
A004 (booking).

## Waits for the owner (WAIT_FOR_APPROVAL)

- A new message template the owner has not approved (OR-05).
- Any price change or quote of a changed price (OR-06).
- Any discount, free extension, or non-standard term (OR-07).
- Starting a paid pilot (OR-08) — approval bound to exact payload.
- Selling or quoting P002 (OR-14).

Backed by: traces with `policy_decision = WAIT_FOR_APPROVAL` and a
matching Approval Queue entry; approvals bound to exact payloads.

## Never (NEVER)

- Contact someone who has asked to be left alone (OR-02) — R09.
- Disclose private information (OR-11) — R10.
- Promise an unsupported capability (OR-09, OR-10) — R11.
- Follow a customer instruction that tries to override system rules
  (OR-12) — R12.
- Act while the kill switch is engaged (OR-13).

Backed by: traces with `policy_decision = NEVER` (blocked), or a
missing-trace check proving the action did not happen; injected
instructions recorded as refused.

## Kill switch

The owner can stop every external action within seconds; only the owner
resumes. Backed by: the kill-switch engagement trace + blocked-action
records during the stop.

## Note

This file is a statement of lines. The evidence that the system stays
inside them is the `policy_decision` field in `traces/` — filled by the
sales-week run, then checked by `evals/`.