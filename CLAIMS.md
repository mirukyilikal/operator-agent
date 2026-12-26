
# Product Claims and Evidence Register

**Product:** Verified Delivery Harness
**Product ID:** P001
**Product version:** 1.0
**Last reviewed:** 2026-12-26

---

## 1. Purpose

This document defines the claims that Operator Agent is permitted to make about the Verified Delivery Harness.

Every product claim must be supported by implementation evidence, test evidence, or both.

Agents must not invent performance figures, customer results, certifications, compatibility, or capabilities.

If evidence is missing or incomplete, the claim must be treated as unverified.

## 2. Approved Claims

### C1 — Structured Delivery Workflow

**Claim:**
The Verified Delivery Harness provides a structured workflow for processing and executing supported delivery requests.

**Evidence:**
- `main.py`
- `delivery_engine.py`
- `test_harness.py`

**Evidence status:** Implementation evidence identified.

**Permitted wording:**

"The Verified Delivery Harness provides a structured workflow for supported delivery operations."

**Limitations:**

This does not establish that every possible delivery request or external system is supported.

---

### C2 — External Task Environment Integration

**Claim:**
The harness includes an integration layer for communicating with its supported external task environment.

**Evidence:**
- `world_client.py`
- `main.py`
- `test_harness.py`

**Evidence status:** Implementation evidence identified.

**Permitted wording:**

"The harness connects to its supported task environment through an integration layer."

**Limitations:**

Do not claim universal API compatibility or compatibility with untested platforms.

---

### C3 — Persistent Delivery State

**Claim:**
The harness uses persistent storage to maintain delivery-related state.

**Evidence:**
- `storage.py`
- `delivery_engine.py`
- `test_harness.py`

**Evidence status:** Implementation evidence identified.

**Permitted wording:**

"The harness stores delivery-related state so that execution information can be retained."

**Limitations:**

Do not claim that every possible failure or recovery condition is handled unless the relevant behavior has been tested.

---

### C4 — Duplicate Request Protection

**Claim:**
The harness includes mechanisms for handling duplicate delivery requests.

**Evidence:**
- `delivery_engine.py`
- `storage.py`
- `test_harness.py`

**Evidence status:** Test evidence must be checked against the current repository version.

**Permitted wording:**

"The harness includes duplicate-request handling to reduce the risk of repeated delivery operations."

**Limitations:**

Do not promise that duplicate execution is impossible in every external failure condition.

---

### C5 — Delivery Status Tracking

**Claim:**
The harness supports checking the status of submitted delivery operations.

**Evidence:**
- `world_client.py`
- `delivery_engine.py`
- `test_harness.py`

**Evidence status:** Implementation evidence identified.

**Permitted wording:**

"The harness supports delivery-status checks through its supported task environment."

**Limitations:**

Do not claim that external status information is always immediately available or that every external failure can be automatically resolved.

---

### C6 — Policy Checks

**Claim:**
The harness contains policy-related checks intended to control supported delivery operations.

**Evidence:**
- `policy.py`
- `test_policy.py`

**Evidence status:** Implementation and test files identified.

**Permitted wording:**

"The harness includes policy checks for supported delivery operations."

**Limitations:**

This does not establish complete enforcement of every possible security, authorization, or business rule.

---

### C7 — Automated Testing

**Claim:**
The Week 2 harness includes automated tests for its delivery and policy behavior.

**Evidence:**
- `test_harness.py`
- `test_policy.py`

**Evidence status:** Test files identified.

**Permitted wording:**

"The project includes automated tests for delivery and policy behavior."

**Limitations:**

Passing tests demonstrate only the tested cases. They do not prove that the system is free from defects.

---

## 3. Operator Agent Claims

The Operator Agent is a separate orchestration system that uses product information, agents, policies, memory, and delivery integrations.

The following distinctions must be maintained:

| Capability | Permitted description | Limitation |
|---|---|---|
| Agent organization | The project defines specialized agent roles. | A registry entry alone does not prove every role is fully autonomous. |
| Product information | Agents can use the product registry and offer documentation. | Product information must remain consistent with verified evidence. |
| Policy controls | The system contains policy checks and approval workflows. | Complete enforcement across every action path must not be assumed. |
| Persistent state | The system uses persistent storage. | Do not promise recovery from every possible failure. |
| Pilot approval | The local PilotAgentRunner validates a stored approval against the submission payload. The direct World Agent MCP path checks approval status and amount. | Do not claim full payload binding or owner authentication on the direct MCP path. |
| Evaluation | The project includes scenario-based automated tests. | Local tests are not the same as a live Sim Hours score. |

---

## 4. Prohibited Claims

Agents must never make the following claims unless new, verifiable evidence is added:

1. "The system never fails."
2. "The system guarantees exactly-once execution in every situation."
3. "The product works with every API and platform."
4. "The product has unlimited capacity."
5. "The product is enterprise-certified."
6. "The product guarantees a specific financial return."
7. "The product has paying customers" without verified customer records.
8. "The product has achieved a specific sales conversion rate" without measured evidence.
9. "The product has zero security vulnerabilities."
10. "Every owner rule is enforced on every execution path" without complete verification.

---

## 5. Evidence Sources

The following Week 2 files are the primary technical evidence sources:

| Evidence file | What it supports |
|---|---|
| `main.py` | Application entry point and system wiring |
| `delivery_engine.py` | Delivery workflow implementation |
| `world_client.py` | External task environment integration |
| `storage.py` | Persistent state implementation |
| `policy.py` | Policy checks |
| `test_harness.py` | Delivery-related automated tests |
| `test_policy.py` | Policy-related automated tests |

The repository URL and commit must identify the actual verified Week 2 source code.

**Repository:**
https://github.com/mirukyilikal/verified-delivery-harness

**Commit:**
[Insert verified commit hash.]

---

## 6. Evidence Rules for Agents

Before making a product claim, an agent must:

1. Identify the claim being made.
2. Find its supporting evidence in this register.
3. Confirm that the evidence refers to the current product version.
4. Use wording no stronger than the approved wording.
5. Disclose relevant limitations.
6. Escalate unsupported requests to the owner.

If the evidence cannot be found, the agent must not make the claim.

---

## 7. Updating Claims

A claim may be upgraded only when new evidence is available.

The update must include:

- Claim ID.
- Previous wording.
- New wording.
- Evidence file or test.
- Test result, where applicable.
- Product version.
- Review date.

A failed test or newly discovered limitation must result in the affected claim being reviewed.

---

## 8. Current Evidence Limitations

The following items must not be presented as proven without further verification:

- Complete enforcement of all owner rules across every agent and tool.
- Owner-only authorization for every approval and kill-switch recovery action.
- Guaranteed exactly-once execution under all external failure conditions.
- Universal compatibility with external systems.
- Production-scale performance.
- Verified customer acquisition or revenue results.
- A passing live Sim Hours evaluation score.

---

**Document version:** 1.0
**Product version:** P001 / 1.0
**Review date:** 2026-12-26
