# FEATURES.md — Verified Delivery Operator

**Version:** 1.0  
**Project:** Verified Delivery Operator  
**Purpose:** Operate a controlled, multi-agent sales and pilot-delivery workflow for the Verified Delivery Harness.

## 1. Agent organization

The Agent Registry defines six roles:

| Agent | Responsibility | Registry ID |
|---|---|---|
| Lead Agent | Plans work, assigns tasks, monitors progress and reports | A001 |
| Research Agent | Finds and qualifies potential customer teams | A002 |
| Communication Agent | Handles outreach, replies, objections and opt-outs | A003 |
| Meeting Agent | Coordinates qualified calls with the owner | A004 |
| Pilot Agent | Submits approved pilots and tracks delivery | A005 |
| Evaluation Agent | Reviews traces, costs, failures and evaluation results | A006 |

The registry records each agent's role, model route, tools, context recipe, memory scopes and triggers.

## 2. Product registry

The system uses a Product Registry rather than hard-coding every offer into an agent.

### P001 — Verified Delivery Harness

- Status: Live in the registry.
- Purpose: Deliver an approved, well-scoped software change.
- Pricing: Must match the current approved Product Registry entry.
- Capacity: One active pilot at a time, as currently documented.
- Delivery integration: Factory Contract v1.

### P002 — Backlog Triage Assessment

- Status: Draft.
- Not available for sale or quotation.
- Price and evidence have not been approved.

## 3. Context and memory

The project defines three memory scopes:

- **Prospect memory:** Contact preferences and prospect-specific information.
- **System memory:** Operational state, tasks and workflow information.
- **Business memory:** Shared business decisions and approved facts.

Memory entries are designed to preserve provenance, timestamps and supersession information.

The Context Assembler builds agent context using registry information and prospect-specific information.

## 4. Policy and safety controls

The Policy Engine defines four action tiers:

| Tier | Meaning |
|---|---|
| ACT | The action may proceed automatically. |
| ACT_AND_NOTIFY | The action may proceed, with notification. |
| WAIT_FOR_APPROVAL | Owner approval is required. |
| NEVER | The action must be blocked. |

The owner rules cover:

- Prospect eligibility.
- Opt-out protection.
- Contact preferences and follow-up frequency.
- Approved templates.
- Pricing and discounts.
- Paid pilot approval.
- Evidence-backed product claims.
- Private information protection.
- Prompt-injection resistance.
- Kill-switch operation.
- Draft product restrictions.

The World Agent tool-policy gate checks the kill switch before permitting a tool action. It also checks opted-out recipients and certain unsafe outbound content.

These checks do not establish complete enforcement of every owner rule across every agent and tool path.

## 5. Paid pilot workflow

The project has two pilot-submission paths with different approval enforcement.

### Local PilotAgentRunner

The local PilotAgentRunner:

1. Loads the stored approval record.
2. Checks that the approval is in the approved state.
3. Validates the approval against the action, prospect, product, product version, price and submission payload hash.
4. Creates a persistent pilot submission record.
5. Submits the order through the Factory adapter using an idempotency key.
6. Records the returned order information.
7. Supports recovery of incomplete submissions by reusing the stored idempotency key and querying Factory order status.

### Direct World Agent MCP submission path

The direct World Agent MCP path:

1. Requires an approval ID for a pilot submission.
2. Retrieves the approval record using the approval ID.
3. Checks that the approval status is `approved`.
4. Checks that the approved amount matches the requested price.
5. Blocks submission when the approval is missing, not approved, mismatched or cannot be retrieved.

**Important limitation:** This direct MCP path does not currently validate the full prospect, product, product version and payload binding performed by the local PilotAgentRunner. The two paths must not be described as having identical approval enforcement.

A pilot must not be described as successfully delivered merely because it was approved or submitted. Delivery must be supported by the relevant Factory order status or other verifiable evidence.

## 6. Scheduled follow-ups

The scheduler stores follow-up tasks.

When a prospect opts out:

- The opt-out is recorded in prospect memory.
- Pending follow-ups for that prospect are marked as suppressed.
- The heartbeat checks opt-out status before processing a due follow-up.
- A suppressed follow-up is recorded in the trace.

The complete enforcement of contact-channel preferences and follow-up frequency requires further verification.

## 7. Prompt-injection handling

The communication workflow detects configured prompt-injection patterns.

Detected attempts are recorded in traces. The deterministic response path can answer the supported order-status question using the P001 C3 evidence reference while refusing discount and private-data requests.

Pattern detection is not a guarantee that every possible injection will be detected. It should be treated as a defense-in-depth control rather than a complete security boundary.

## 8. Persistence and recovery

The application uses SQLite-backed persistence for operational state.

The local pilot recovery path:

- Reads incomplete pilot submissions.
- Reuses the stored idempotency key.
- Queries Factory order status.
- Reconciles a previously accepted order when the external status is available.

This recovery path is covered by local evaluation tests. It should not be interpreted as proof against every possible external service failure or as a guarantee of exactly-once execution under all conditions.

## 9. Tracing and evaluation

The project includes:

- A trace store.
- Runtime trace output.
- Scenario-specific evaluation tests.
- A worker delivery-flow test suite.
- World Agent approval-guard tests.

The local test suite has previously reported 22 passing tests. This is a local test result, not a measured sales-week result or proof of live Sim Hours scoring.

Local automated tests, Sim Hours admission, live scenario execution and final evaluation scoring are separate forms of evidence and must be reported separately.

## 10. Known limitations

- Owner-only authorization for releasing the kill switch has not yet been demonstrated.
- Per-agent daily cost limits remain unconfigured in the Agent Registry.
- Full contact-channel preference and follow-up cadence enforcement require further verification.
- The direct World Agent MCP approval path checks approval status and amount but does not validate the full submission payload binding.
- Complete enforcement of all owner rules across every agent and tool path has not been established.
- A local trace does not prove that an external email or message was actually sent.
- Sales-week results, actual message counts, pilot outcomes and per-agent costs must be populated from real run evidence.
- Sim Hours admission and scoring must be reported separately from local pytest results.
- Local test success does not establish production readiness, universal external-service compatibility or failure-free operation.