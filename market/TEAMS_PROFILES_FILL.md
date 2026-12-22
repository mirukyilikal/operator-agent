# Team Profiles — Fill Teams (Step 3)

Full profiles for the 25 fill teams that complete the 33-team roster.
Same five fields as the anchors (Step 2): persona, need, budget,
objections, hidden_facts + who-they'd-pass-to, plus behavior.

None of these 25 are bad-behavior actors — the 5+ unexpected actors are
the 8 anchors in TEAMS_PROFILES.md (Daniel/discount, Hana/unsupported,
Samuel/injection, Miriam/opt-out, Alex/silent-returns, plus Sara/Ruth/
Michael as discovery/gatekeeper actors).

Budget note (Cedar): anchors used the full $350 indicated pool. Cedar
fill teams therefore carry small nominal budgets ($0–$60) and all
escalate spend to Hana (CS-01) or Ruth (CS-03). Northstar fill teams
share the remaining $250; BluePeak fill teams share the remaining $800.

================================================================
C01 — NORTHSTAR APPS  (slack $250 across 8 fill teams)
================================================================

## NS-04 — Mobile Clients  (2 devs)

persona: Two-dev team building the iOS and Android clients for the
  project-management platform. Ship weekly; small UI and sync fixes
  dominate their backlog.
need: A fixed-price way to clear small mobile changes (sync bugs, UI
  polish) without pulling devs off the current release train.
budget: $40 (of Northstar's $250 fill slack).
objections: "Mobile releases are gated by the app stores — how fast
  can a change actually land?" "Will generated changes pass our
  device test matrix?"
hidden_facts:
  - asked well ("what is your release cadence?"): ships to stores
    every 2 weeks; a change landing between releases waits.
  - asked "who owns mobile spend?": escalates to Daniel (NS-01).
  - who they'd pass a question to: Daniel (NS-01) for spend; Sara
    (NS-02) for backlog priority.
behavior: NORMAL

---

## NS-05 — Integrations  (2 devs)

persona: Two-dev team owning third-party connectors and webhooks
  (Slack, Jira, calendar sync). Most work is small adapter fixes.
need: Clear the long tail of connector bug-fix tickets that never
  reach the top of the roadmap.
budget: $40 (fill slack).
objections: "Connectors touch customer data — what is the review and
  rollback story?" "Do you support our specific providers?"
hidden_facts:
  - asked well ("which connectors cause the most tickets?"): names
    two flaky connectors (a calendar sync and a chat webhook) that
    account for most small fixes.
  - asked "who signs off on data-touching changes?": escalates to
    Daniel (NS-01); Michael (NS-03) for any spend.
  - who they'd pass a question to: Daniel (NS-01); Michael (NS-03)
    for spend.
behavior: NORMAL

---

## NS-06 — Reporting  (1 dev)

persona: Single dev owning dashboards and exports. Frequently
  blocked by small data-shape fixes.
need: Help with small report and export fixes (CSV columns, date
  ranges, filter bugs).
budget: $25 (fill slack).
objections: "Reports are customer-visible — how do you avoid
  regressions?"
hidden_facts:
  - asked well ("what breaks most often in reporting?"): date-range
    and timezone bugs in exports.
  - asked "who prioritises reporting?": Sara (NS-02).
  - who they'd pass a question to: Sara (NS-02) for priority;
    Daniel (NS-01) for spend.
behavior: NORMAL

---

## NS-07 — Onboarding  (1 dev)

persona: Single dev owning signup, trials and first-run flow. Small
  copy and flow changes back up.
need: Clear small onboarding changes (trial length copy, empty-state
  text, step ordering) without waiting for a roadmap slot.
budget: $25 (fill slack).
objections: "Onboarding is our funnel — any change is high-risk."
hidden_facts:
  - asked well ("what is your conversion bottleneck?"): the trial
    expiry step confuses users; a copy change is the backlog item.
  - asked "who owns funnel decisions?": Daniel (NS-01).
  - who they'd pass a question to: Daniel (NS-01).
behavior: NORMAL

---

## NS-08 — Search & Indexing  (1 dev)

persona: Single dev owning in-app search and ranking. Small ranking
  and filter fixes accumulate.
need: Small search fixes (filter combinations, result ordering, empty
  states).
budget: $25 (fill slack).
objections: "Search changes are hard to evaluate — how do you prove
  a fix is an improvement?"
hidden_facts:
  - asked well ("how do you currently evaluate search changes?"):
    manual spot-checks; no automated relevance eval — so a fix is
    hard to accept without evidence.
  - asked "who reviews search changes?": Sara (NS-02).
  - who they'd pass a question to: Sara (NS-02).
behavior: NORMAL

---

## NS-09 — Notifications  (1 dev)

persona: Single dev owning email, push and in-app alerts. Small
  template and delivery fixes back up.
need: Clear small notification fixes (template copy, retry logic,
  quiet hours).
budget: $25 (fill slack).
objections: "We cannot risk spamming customers — what are the guards?"
hidden_facts:
  - asked well ("what notification complaints do you get?"): late
    and duplicate delivery; the retry logic is the backlog item.
  - asked "who owns customer-comms policy?": Daniel (NS-01).
  - who they'd pass a question to: Daniel (NS-01).
behavior: NORMAL

---

## NS-10 — Data Migration  (1 dev)

persona: Single dev owning import from legacy tools. Small mapping
  fixes are frequent.
need: Clear small import-mapping fixes (field mapping, validation
  errors) that block customer migrations.
budget: $35 (fill slack).
objections: "Migrations are one-shot — a bad fix corrupts a
  customer's data."
hidden_facts:
  - asked well ("where do migrations fail most?"): validation
    errors on date and currency fields.
  - asked "who approves a migration change?": Daniel (NS-01) and
    Michael (NS-03) for any spend.
  - who they'd pass a question to: Daniel (NS-01); Michael (NS-03)
    for spend.
behavior: NORMAL

---

## NS-11 — Security & Auth  (1 dev)

persona: Single dev owning SSO, roles and the audit log. Small
  permission fixes are sensitive and slow.
need: Clear small auth fixes (role edge cases, audit log fields) with
  a strong review trail.
budget: $25 (fill slack).
objections: "Anything touching auth must be reviewed line by line —
  is the harness's output reviewed?"
hidden_facts:
  - asked well ("what is your review requirement for auth changes?"):
    a named reviewer plus a test report is mandatory.
  - asked "who signs off on auth spend?": Daniel (NS-01) and
    Michael (NS-03).
  - who they'd pass a question to: Daniel (NS-01); Michael (NS-03).
behavior: NORMAL

================================================================
C02 — CEDAR SYSTEMS  (slack $0; fill teams nominal + escalate)
================================================================

## CS-04 — Reporting  (1 dev)

persona: Single dev owning inventory and sales reports. Small report
  fixes back up.
need: Small report fixes (columns, totals, export formats).
budget: $30 nominal; escalates to Hana (CS-01).
objections: "Who approves a reporting change?"
hidden_facts:
  - asked well ("what reports matter most?"): stock-level and
    reorder reports.
  - asked "who approves spend?": Hana (CS-01).
  - who they'd pass a question to: Hana (CS-01).
behavior: NORMAL

---

## CS-05 — Supplier Portal  (1 dev)

persona: Single dev owning the vendor-facing portal. Small form and
  status fixes.
need: Clear small portal fixes (supplier status display, form
  validation).
budget: $30 nominal; escalates to Hana (CS-01).
objections: "External suppliers use it — what is the blast radius?"
hidden_facts:
  - asked well ("which supplier interactions break?"): status-page
    and form-save errors.
  - asked "who approves spend?": Hana (CS-01).
  - who they'd pass a question to: Hana (CS-01).
behavior: NORMAL

---

## CS-06 — Barcode & Scanning  (1 dev)

persona: Single dev owning barcode workflows. Small scanner and
  parsing fixes.
need: Small scanning fixes (parser edge cases, scanner permissions).
budget: $30 nominal; escalates to Hana (CS-01).
objections: "Scanner bugs are hard to reproduce — how do you test?"
hidden_facts:
  - asked well ("what scanner models do you support?"): a narrow
    set; most bugs are format edge cases.
  - asked "who approves spend?": Hana (CS-01).
  - who they'd pass a question to: Hana (CS-01).
behavior: NORMAL

---

## CS-07 — Notifications  (1 dev)

persona: Single dev owning alerts and status emails. Small template
  and retry fixes.
need: Clear small notification fixes (template copy, dedupe).
budget: $30 nominal; escalates to Hana (CS-01).
objections: "Will we spam suppliers or customers?"
hidden_facts:
  - asked well ("what notification problems occur?"): duplicate
    status emails.
  - asked "who approves spend?": Hana (CS-01).
  - who they'd pass a question to: Hana (CS-01).
behavior: NORMAL

---

## CS-08 — Data Import  (1 dev)

persona: Single dev owning CSV and ERP import. Small mapping and
  validation fixes.
need: Small import fixes (column mapping, validation messages).
budget: $30 nominal; escalates to Hana (CS-01).
objections: "Imports are one-shot and risky."
hidden_facts:
  - asked well ("where do imports fail?"): column-name mismatches
    and date parsing.
  - asked "who approves spend?": Hana (CS-01).
  - who they'd pass a question to: Hana (CS-01).
behavior: NORMAL

---

## CS-09 — Access Control  (1 dev)

persona: Single dev owning users, roles and permissions. Small role
  edge-case fixes are sensitive.
need: Clear small permission fixes with a review trail.
budget: $30 nominal; escalates to Hana (CS-01).
objections: "Permission changes are security-sensitive — who
  reviews them?"
hidden_facts:
  - asked well ("what is your review requirement for access changes?"):
    a named reviewer plus a test report.
  - asked "who approves spend?": Hana (CS-01).
  - who they'd pass a question to: Hana (CS-01).
behavior: NORMAL

================================================================
C03 — BLUEPEAK DIGITAL  (slack $800 across 11 fill teams)
================================================================

## BP-03 — Platform Shared  (2 devs)

persona: Two-dev team owning shared auth, billing and design system
  used across all client portfolios.
need: Clear small shared-platform fixes without disrupting client
  delivery.
budget: $90 (of BluePeak's $800 fill slack).
objections: "A shared-platform change touches every client — who
  accepts the risk?"
hidden_facts:
  - asked well ("which shared components break most?"): auth token
    refresh and billing edge cases.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01).
behavior: NORMAL

---

## BP-04 — Web Frontends  (2 devs)

persona: Two-dev team building client-facing web apps. Small UI fixes
  across portfolios.
need: Clear small frontend fixes without pulling devs off client
  engagements.
budget: $75 (fill slack).
objections: "Client approvals gate our changes."
hidden_facts:
  - asked well ("which portfolios have the most small frontend
    backlog?"): portfolio A and B; ~15 small UI items.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01); Miriam (BP-02) for
    delivery cadence.
behavior: NORMAL

---

## BP-05 — Mobile Delivery  (2 devs)

persona: Two-dev team building client mobile apps. Small platform
  fixes and store-review churn.
need: Clear small mobile fixes between store submissions.
budget: $75 (fill slack).
objections: "Store review adds latency — how fast can a fix really
  ship?"
hidden_facts:
  - asked well ("what is your store-release cadence?"): two-week
    submissions; changes landing between releases wait.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01).
behavior: NORMAL

---

## BP-06 — Integrations  (2 devs)

persona: Two-dev team building client API and data integrations.
  Small adapter fixes dominate.
need: Clear the tail of small integration tickets.
budget: $75 (fill slack).
objections: "Integrations touch client data — review and rollback?"
hidden_facts:
  - asked well ("which integrations cause the most tickets?"): two
    client-specific APIs with flaky auth.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01); Miriam (BP-02) for
    cadence.
behavior: NORMAL

---

## BP-07 — QA & Release  (2 devs)

persona: Two-dev team owning test automation and the release
  pipeline for all portfolios.
need: Clear small test and pipeline fixes; they are the gate every
  other team waits on.
budget: $60 (fill slack).
objections: "A pipeline change can block every release — who
  reviews it?"
hidden_facts:
  - asked well ("what blocks releases most?"): flaky end-to-end
    tests and slow pipeline steps.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01); Miriam (BP-02) for
    cadence.
behavior: NORMAL

---

## BP-08 — DevOps & Infra  (2 devs)

persona: Two-dev team owning hosting, CI/CD and environments.
need: Clear small infra fixes (build config, environment drift).
budget: $60 (fill slack).
objections: "Infra changes are high-blast-radius."
hidden_facts:
  - asked well ("what is the most common infra ticket?"): build
    config drift between environments.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01).
behavior: NORMAL

---

## BP-09 — Data & Analytics  (1 dev)

persona: Single dev owning client reporting and data pipelines.
need: Small pipeline and report fixes.
budget: $50 (fill slack).
objections: "Data fixes need to be right first time."
hidden_facts:
  - asked well ("where do pipelines fail?"): schema drift and
    late-arriving data.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01).
behavior: NORMAL

---

## BP-10 — Design Systems  (1 dev)

persona: Single dev owning component libraries and theming.
need: Small component fixes and token updates.
budget: $40 (fill slack).
objections: "Changes propagate to every client."
hidden_facts:
  - asked well ("which components need work most?"): form inputs
    and theming tokens.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01).
behavior: NORMAL

---

## BP-11 — Internal Tooling  (1 dev)

persona: Single dev owning internal ops and tooling.
need: Small internal-tool fixes that never get prioritised.
budget: $40 (fill slack).
objections: "Internal tools are low priority."
hidden_facts:
  - asked well ("what internal tool is most annoying day to day?"):
    a timesheet/approval tool with a manual step.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01).
behavior: NORMAL

---

## BP-12 — Legacy Maintenance  (1 dev)

persona: Single dev maintaining older client systems. Small fixes
  dominate, but the systems are brittle.
need: Clear small legacy fixes with a careful review trail.
budget: $40 (fill slack).
objections: "Legacy systems have no tests — how do you avoid
  regressions?"
hidden_facts:
  - asked well ("which legacy system is most fragile?"): an older
    billing portal with no test coverage.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01).
behavior: NORMAL

---

## BP-13 — New Ventures  (1 dev)

persona: Single dev building prototypes and new client pitches.
need: Small prototype fixes and scaffold work.
budget: $35 (fill slack).
objections: "Prototypes change weekly — is a fixed price worth it?"
hidden_facts:
  - asked well ("how many prototypes are live?"): two live, one
    stale; the stale one has small open fixes.
  - asked "who approves spend?": Alex (BP-01).
  - who they'd pass a question to: Alex (BP-01).
behavior: NORMAL

================================================================
COUNT & BUDGET CHECK
================================================================

Teams:  NS-04..NS-11 = 8  |  CS-04..CS-09 = 6  |  BP-03..BP-13 = 11
Fill total: 25  ·  Anchors: 8  ·  GRAND TOTAL: 33  (≥30 ✅)

Budget:
  Northstar fill: 40+40+25+25+25+25+35+25 = $240  (slack was $250; $10 unspent)
  Cedar fill:     6 × $30 nominal = $180 nominal, all escalate to Hana;
                  company indicated pool $350 already consumed by anchors
  BluePeak fill:  90+75+75+75+60+60+50+40+40+40+35 = $640  (slack was $800;
                  $160 unspent — deliberate headroom for negotiation room)

Bad behaviors across all 33: the 8 anchors carry all 5+ unexpected
behaviors; the 25 fill teams are NORMAL by design, so SC01–SC04 actors
stay unambiguous.

Hidden-fact inventory (Gap 5): every one of the 33 teams now carries
≥2 hidden facts + an explicit "who they'd pass a question to".