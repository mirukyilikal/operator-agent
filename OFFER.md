## 7. Evidence and Verification

The product's technical claims must be supported by implementation evidence.

### Week 2 Implementation Evidence

The Verified Delivery Harness implementation includes the following evidence files:

- `main.py` — entry point exposing the delivery contract operations.
- `delivery_engine.py` — execution and delivery engine.
- `world_client.py` — client for communicating with the delivery contract and retrieving order status.
- `storage.py` — persistent storage for orders and delivery state.
- `policy.py` — policy enforcement for delivery operations.
- `test_harness.py` — tests covering delivery behavior.
- `test_policy.py` — tests covering policy enforcement.

### Source Repository

**Repository:** https://github.com/mirukyilikal/verified-delivery-harness

**Verified local commit:**

`34b3b3618add669f63131f26cdc31936754f9ce6`

**Commit message:** `Build verified delivery harness with relay and tests`

**Branch:** `master`

The commit hash and commit message were verified against the local Week 2 repository on December 26, 2026.

The local repository currently has no configured Git remote. Therefore, the relationship between this local commit and the public GitHub repository history has not yet been independently verified.

### Evidence-Based Capability Claims

| Claim | Description | Evidence |
|---|---|---|
| C1 | The harness accepts a specification and provides delivery contract operations. | `main.py` |
| C2 | The harness executes supported delivery operations. | `delivery_engine.py` |
| C3 | Order status can be queried and tracked. | `world_client.py` |
| C4 | Delivery state is persisted. | `storage.py` |
| C5 | Delivery operations are subject to policy checks. | `policy.py` |
| C6 | Delivery behavior has automated tests. | `test_harness.py` |
| C7 | Policy behavior has automated tests. | `test_policy.py` |

### Verification Requirements

Before presenting these claims to customers or using them in external sales material:

1. Confirm that the GitHub repository contains the referenced implementation.
2. Verify that the local commit corresponds to the intended published source.
3. Inspect the current implementation and tests supporting each claim.
4. Confirm that the proposed customer request falls within the demonstrated capabilities.
5. Avoid presenting local test results as proof of production performance or universal reliability.

The product must not be described as universally compatible or as supporting integrations that have not been tested.

No claim of guaranteed success, zero failures, unlimited capacity, or universal API compatibility is permitted without additional evidence.