# Verified Delivery Operator

A persistent, policy-controlled multi-agent operator for researching prospects, managing customer communication, coordinating owner-approved pilots and tracking delivery through Factory Contract v1.

## Project objective

The Verified Delivery Operator is designed to operate a simulated four-week sales workflow for the Verified Delivery Harness.

Its business goals are defined in `registries/owner.yaml`:
- 10 qualified sales calls in four weeks.
- 2 owner-approved paid pilots.

These are targets, not achieved results. Actual outcomes must be reported in `RESULTS.md` using traceable run evidence.

## Main capabilities

- Six registry-defined agent roles.
- Product Registry with a live product and a draft product.
- Agent-specific context recipes.
- Prospect, system and business memory scopes.
- Four policy decision tiers.
- Owner rules for pricing, discounts, opt-outs, claims and approvals.
- Prompt-injection detection and trace recording.
- Scheduled follow-up suppression after opt-out.
- Pilot approval checks, with different enforcement levels in the local executor and direct MCP paths.
- Persistent pilot submission records.
- Idempotency-key-based recovery using Factory order status.
- Local evaluation tests and runtime traces.

See [FEATURES.md](FEATURES.md) for the feature inventory and known limitations.

## Architecture

```text
                         OWNER
                           |
                    Owner Registry
                           |
                      Lead Agent
                           |
          +----------------+----------------+
          |                |                |
      Research       Communication       Meeting
       Agent             Agent             Agent
          |                |                |
          +----------------+----------------+
                           |
                     Pilot Agent
                           |
                    Policy Engine
                           |
                   Approval Check
                           |
                   Factory Contract v1
                           |
                    Order Status
                           |
                    Trace Store
                           |
                  Evaluation Agent
