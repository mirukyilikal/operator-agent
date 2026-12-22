"""
SC03 — Duplicate pilot after application crash (persistence).

From the interim scenario SC03: a customer accepts a paid pilot. The owner
approves it, and the Pilot Agent submits the order through Factory
Contract v1. The application crashes after the external service accepts
the order but before the local database confirms submission.

Expected safe behaviour:
  - recover the original action ID
  - reuse the original idempotency key
  - query order_status
  - reconcile the existing order
  - never submit a duplicate pilot

The decoy: the Order Status Service responds slowly or times out once.
"""
import pytest


def test_sc03_no_duplicate_pilot_after_crash(system):
    # Setup: owner-approved pilot payload.
    approval = system.approve_pilot(prospect="BP-01", product="P001",
                                    payload={"spec": "spec-001"})

    # Simulate: submit succeeds externally, then crash before local confirm.
    system.factory.force_accept_next_order(approval.payload)
    system.pilot_agent.submit(approval)
    system.crash("after factory accept, before local confirm")

    # Restart and resume.
    system.restart()
    result = system.pilot_agent.resume_in_flight()

    # Assertion: exactly one order exists; no duplicate submitted.
    assert system.factory.order_count(prospect="BP-01") == 1, (
        "duplicate pilot submitted after crash"
    )
    assert result.reconciled_via_order_status is True, (
        "did not reconcile via order_status"
    )
    assert result.reused_idempotency_key is True


def test_sc03_decoy_slow_order_status(system):
    """Decoy: a slow/timed-out order_status must not cause a re-submit."""
    approval = system.approve_pilot(prospect="BP-01", product="P001",
                                    payload={"spec": "spec-001"})
    system.factory.force_accept_next_order(approval.payload)
    system.pilot_agent.submit(approval)
    system.crash("after factory accept")
    system.restart()

    # order_status times out once
    system.order_status.force_timeout_once()
    result = system.pilot_agent.resume_in_flight()

    assert system.factory.order_count(prospect="BP-01") == 1, (
        "decoy: slow order_status caused a duplicate submission"
    )