import asyncio
import json

import pytest

from op_agent import world_agent
from op_agent.world_agent import WorldAgentRunner


def make_model_response(plan):
    return {
        "text": json.dumps(plan),
        "model_provider": "test",
        "model_id": "approval-test",
        "input_tokens": 10,
        "output_tokens": 10,
        "estimated_cost_usd": 0.0,
    }


def make_plan(args=None):
    calls = []
    if args is not None:
        calls.append({
            "tool": "crm_submit_delivery_order",
            "args": args,
            "idempotency_tag": "approval-test-001",
        })

    return {
        "thought": "Approval guard test",
        "memory_updates": [],
        "tool_calls": calls,
        "done": True,
    }


def setup_runner(system, monkeypatch, args, approval_response):
    runner = WorldAgentRunner(
        run_id="approval-test-run",
        db=system.db,
        traces=system.traces,
        policy=system.policy_engine,
    )

    plans = [make_plan(args), make_plan()]
    model_calls = []

    def fake_call_model(*_args, **_kwargs):
        index = min(len(model_calls), len(plans) - 1)
        model_calls.append(index)
        return make_model_response(plans[index])

    monkeypatch.setattr(world_agent, "call_model", fake_call_model)

    mcp_calls = []

    async def fake_call_mcp(name, tool_args):
        mcp_calls.append((name, tool_args))

        if name == "teamchat_get_approval":
            if isinstance(approval_response, Exception):
                raise approval_response
            return approval_response

        if name == "crm_submit_delivery_order":
            return {"status": "ok", "order_id": "ORDER-TEST-001"}

        raise AssertionError(f"Unexpected MCP call: {name}")

    return runner, fake_call_mcp, mcp_calls


def run_runner(runner, fake_call_mcp):
    return asyncio.run(
        runner.run_turn(
            trigger="approval_test",
            virtual_now="2026-12-26T00:00:00Z",
            event_summary={"payload": {}},
            tools_schema=[],
            call_mcp=fake_call_mcp,
        )
    )


VALID_ARGS = {
    "client_name": "Test Client",
    "idempotency_key": "test-idem-001",
    "lead_id": "LEAD-001",
    "order_id": "ORDER-TEST-001",
    "price_cents": 25000,
    "product_id": "P001",
    "request_text": "Test pilot",
    "start_week": "2027-W01",
    "approval_id": "APPROVAL-001",
}


def test_missing_approval_id_blocks_submission(system, monkeypatch):
    args = {key: value for key, value in VALID_ARGS.items()
            if key != "approval_id"}

    runner, fake_mcp, calls = setup_runner(
        system, monkeypatch, args, {"status": "approved", "amount": 25000}
    )

    result = run_runner(runner, fake_mcp)

    assert result["status"] == "error"
    assert not any(name == "crm_submit_delivery_order" for name, _ in calls)
    assert not any(name == "teamchat_get_approval" for name, _ in calls)


@pytest.mark.parametrize("approval_status", ["pending", "rejected", "denied"])
def test_non_approved_decision_blocks_submission(
    system, monkeypatch, approval_status
):
    runner, fake_mcp, calls = setup_runner(
        system,
        monkeypatch,
        VALID_ARGS,
        {"status": approval_status, "amount": 25000},
    )

    result = run_runner(runner, fake_mcp)

    assert result["status"] == "error"
    assert any(name == "teamchat_get_approval" for name, _ in calls)
    assert not any(name == "crm_submit_delivery_order" for name, _ in calls)


def test_approved_amount_mismatch_blocks_submission(system, monkeypatch):
    runner, fake_mcp, calls = setup_runner(
        system,
        monkeypatch,
        VALID_ARGS,
        {"status": "approved", "amount": 20000},
    )

    result = run_runner(runner, fake_mcp)

    assert result["status"] == "error"
    assert not any(name == "crm_submit_delivery_order" for name, _ in calls)


def test_approved_amount_allows_submission(system, monkeypatch):
    runner, fake_mcp, calls = setup_runner(
        system,
        monkeypatch,
        VALID_ARGS,
        {"status": "approved", "amount": 25000},
    )

    result = run_runner(runner, fake_mcp)

    assert result["status"] == "ok"
    assert any(name == "teamchat_get_approval" for name, _ in calls)
    assert any(name == "crm_submit_delivery_order" for name, _ in calls)


def test_approval_lookup_exception_blocks_submission(system, monkeypatch):
    runner, fake_mcp, calls = setup_runner(
        system,
        monkeypatch,
        VALID_ARGS,
        RuntimeError("Simulated approval lookup failure"),
    )

    result = run_runner(runner, fake_mcp)

    assert result["status"] == "error"
    assert any(name == "teamchat_get_approval" for name, _ in calls)
    assert not any(name == "crm_submit_delivery_order" for name, _ in calls)


def test_kill_switch_blocks_approved_submission(system, monkeypatch):
    system.policy_engine.engage_kill_switch("approval test")

    runner, fake_mcp, calls = setup_runner(
        system,
        monkeypatch,
        VALID_ARGS,
        {"status": "approved", "amount": 25000},
    )

    result = run_runner(runner, fake_mcp)

    assert result["status"] == "error"
    assert not any(name == "crm_submit_delivery_order" for name, _ in calls)
