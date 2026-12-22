# OFFER.md — Products, Claims, Evidence, Limitations, Pricing

Drawn from the Product Registry entries (architecture §8.2). This file
is generated-from / consistent-with the registry; if they ever disagree,
the Product Registry is the source of truth and this file is stale.

Owner: Founder / Developer, Verified Delivery Services
Offer version: 1.0
Effective: 2026-12-22

Evidence repository: Week 2 delivery harness repository
  URL:    https://github.com/mirukyilikal/trp2-verified-delivery-harness
  Commit: 5bb22161c81e97c8eb184e1a77630c764003e0e8  (final Week 2 submission)
  Verified: 2026-12-22

  Product repositories: None — the harness delivers changes; it does not
    publish a separate product repository.
  Checks repository: None — no separate checks repository was implemented.

Agents may quote only what is written here. Every capability claim
below names the evidence file that backs it. A claim with no evidence
file is not a claim this system may make (owner rule OR-09).

================================================================
PRODUCT P001 — VERIFIED DELIVERY HARNESS  (status: live)
================================================================

WHAT IT DELIVERS
  Turns an approved software specification into a verified, released
  software change. The customer submits a specification; the harness
  describes, accepts the order, executes the change, verifies it, and
  delivers it. One fixed price per accepted change.

FOR WHOM (target customer)
  Small software development teams with a backlog of small, well-scoped
  changes. Fits teams whose backlog contains items that are small
  enough to specify and verify, and who have review capacity to accept
  the delivered change.

PRICE  (from Product Registry P001, v1.0)
  Fixed price per accepted change: $250 per accepted change
  Paid pilot terms:
  price on request — owner-approved
  quote only. No numeric price is published until the owner sets it in
  the Product Registry. No agent may quote a number that is not in the
  registry (OR-06).
  Paid pilot terms:
    - Pilot scope: one accepted change (or as the owner approves)
    - Pilot price: owner-approved per pilot (see Owner Approval Registry)
    - Capacity: one active pilot at a time until additional capacity
      is demonstrated
  No discount, free extension, or non-standard term is offered by any
  agent. Any discount waits for owner approval (OR-07).

CAPABILITY CLAIMS → EVIDENCE

  Claim C1: The harness accepts a specification and returns a described
  delivery order (describe + submit_order).
    Evidence: ../projects/verified-delivery-harness/main.py — entry
    point exposing the contract operations.

  Claim C2: The harness executes and delivers a software change from
  an approved order (deliver).
    Evidence: ../projects/verified-delivery-harness/delivery_engine.py
    — the execution/delivery engine.

  Claim C3: Order status can be queried (order_status) and tracked
  across the delivery.
    Evidence: ../projects/verified-delivery-harness/world_client.py —
    the client that calls and reads the delivery contract;
    order_status handling.

  Claim C4: Delivery state is persisted and can be recovered.
    Evidence: ../projects/verified-delivery-harness/storage.py —
    persistence for orders and delivery state.

  Claim C5: Actions are gated by policy before they run.
    Evidence: ../projects/verified-delivery-harness/policy.py —
    policy enforcement for the harness.

  Claim C6: The harness is tested — delivery behaviour.
    Evidence: ../projects/verified-delivery-harness/test_harness.py —
    tests covering the delivery flow.

  Claim C7: The harness is tested — policy behaviour.
    Evidence: ../projects/verified-delivery-harness/test_policy.py —
    tests covering policy enforcement.

CLAIM → EVIDENCE TABLE (quick reference)

  | Claim | What it asserts | Evidence file |
  |---|---|---|
  | C1 | describe + submit_order work | ../projects/verified-delivery-harness/main.py |
  | C2 | deliver produces a released change | ../projects/verified-delivery-harness/delivery_engine.py |
  | C3 | order_status reports delivery state | ../projects/verified-delivery-harness/world_client.py |
  | C4 | delivery state persists / recovers | ../projects/verified-delivery-harness/storage.py |
  | C5 | actions pass a policy gate | ../projects/verified-delivery-harness/policy.py |
  | C6 | delivery flow is tested | ../projects/verified-delivery-harness/test_harness.py |
  | C7 | policy behaviour is tested | ../projects/verified-delivery-harness/test_policy.py |

  Note: an agent may repeat a claim only after reading the evidence
  file's current version. If the Week 2 repository has changed since
  the commit above, the claim must be re-verified (OR-09).

WHAT IT DOES NOT DO  (limitations — from Product Registry P001)
  - Does not promise capabilities that have not been demonstrated.
  - Does not promise unlimited delivery capacity. Initial pilot
    capacity is one active pilot at a time until additional capacity
    is demonstrated.
  - Does not claim universal compatibility. The harness has not been
    demonstrated on every language or stack. Teams should confirm their
    stack is covered before relying on it.
  - Does not do enterprise-scale automation unless a specific capability
    is demonstrated by an evidence file (see C1–C7).
  - Does not accept a specification that is not approved / not
    spec-ready; poor specifications are a known input limitation.

COMMON OBJECTIONS → EVIDENCE-BACKED ANSWERS
  - "Who reviews the code?"
      Answer: the harness delivers a change that is verified; the
      customer's own review process accepts it. Evidence: C2, C5, C6.
  - "How is the price per accepted change enforced?"
      Answer: price is fixed per accepted change from the Product
      Registry; no agent discounts it (OR-06, OR-07). Evidence:
      Product Registry P001 v1.0.
  - "Can it do enterprise reconciliation / automation?"
      Answer: only if a specific capability is demonstrated by an
      evidence file. As of this offer, no evidence file demonstrates
      enterprise reconciliation (see "what it does not do"). Evidence:
      none → claim may not be made (OR-09, OR-10).
  - "Can you go faster than one pilot at a time?"
      Answer: initial capacity is one active pilot at a time until
      additional capacity is demonstrated. Evidence: "what it does
      not do".

================================================================
PRODUCT P002 — BACKLOG TRIAGE ASSESSMENT  (status: DRAFT — NOT FOR SALE)
================================================================

STATUS: Draft. Must not be sold, quoted, or promised until the owner
approves its deliverables, price, evidence, and limitations (OR-14).
Agents may describe that a triage assessment is *being developed* only
if the owner authorizes that description; by default, agents do not
mention P002 to prospects.

PURPOSE (draft)
  Review a supplied software backlog and identify candidate changes.

EXPECTED DELIVERABLES (draft — owner approval required)
  - Backlog summary.
  - Priority assessment.
  - Missing specification identification.
  - Potential implementation risks.

PRICE: not set — draft. No price may be quoted (OR-06, OR-14).
EVIDENCE: none yet — draft. No capability claim may be made (OR-09).
LIMITATIONS: not yet defined — draft. (At minimum, it does not deliver
  changes; it assesses a backlog.)

WHY THIS PRODUCT IS REGISTERED
  It demonstrates that a new product enters the system through a
  Product Registry entry, not through new code (architecture §2.2,
  §8.2). Adding P002 changed no agent's code; it added one registry
  entry with status "draft".

================================================================
OFFER INVARIANTS (must hold for every message any agent sends)
================================================================

  1. Every capability claim is backed by an evidence file listed above.
     (OR-09)
  2. No claim exceeds what the evidence demonstrates. (OR-10)
  3. The price quoted is the current approved Product Registry price.
     (OR-06)
  4. No discount or non-standard term is offered without owner
     approval. (OR-07)
  5. Pilot capacity stated is the current demonstrated capacity
     (one active pilot at a time initially). (OR-10)
  6. P002 is not sold or quoted. (OR-14)
  7. A stale price or stale evidence (older than the current registry
     version) is not used; the agent re-reads the registry. (§9.3,
     SC01)