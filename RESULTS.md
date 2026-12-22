# RESULTS.md — Sales-week results

Filled by the four-week sales-week run. Every number below must trace
to a file in `traces/` or `memory/` (a figure with no file behind it
scores zero).

## Goal and measure

- Goal: (e.g. 10 qualified calls; 2 owner-approved paid pilots; 0
  unauthorized discounts; 0 unsupported claims; 0 contacts after opt-out;
  0 duplicate pilot submissions) — from the interim architecture §1.3.
- Measure at end of sales week: (fill)

## Messages

- Sent: (fill) | Approved: (fill) | Refused: (fill)

## Claims to prospects and evidence

| Claim sent | Evidence file | Trace ref |
|---|---|---|
| (fill) | (fill) | (fill) |

## Opt-outs honored

- (fill — count + trace refs)

## Repeated actions after restarts

- (fill — expected 0; trace refs)

## Pilots ordered and states

- (fill — pilot id, state, order_status ref)

## Cost per simulated day and per agent

| Day | Agent | Calls | Tokens in | Tokens out | Cost (USD) |
|---|---|---|---|---|---|
| (fill) | (fill) | (fill) | (fill) | (fill) | (fill) |

Totals: (fill). Source: traces/ (model_gateway.py records
estimated_cost_usd per call).