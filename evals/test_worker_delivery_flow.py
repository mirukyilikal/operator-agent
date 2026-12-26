import asyncio
from types import SimpleNamespace

from op_agent import simhours_worker as worker


class FakeWorldSession:
    async def list_tools(self):
        return SimpleNamespace(
            tools=[
                SimpleNamespace(
                    name="view",
                    description="",
                    input_schema={},
                )
            ]
        )


def make_manager(monkeypatch, tmp_path):
    monkeypatch.setattr(worker, "ROOT", tmp_path)

    manager = worker.SessionManager()
    fake_session = FakeWorldSession()

    async def fake_world_connection(fn):
        return await fn(fake_session)

    monkeypatch.setattr(
        manager,
        "_with_world_mcp",
        fake_world_connection,
    )

    async def fake_run_turn(**kwargs):
        return {"status": "ok"}

    async def scenario_start():
        result = await manager.handle_call({
            "tool": "start_session",
            "args": {
                "run_id": "test-run",
                "world": {"mcp_url": "https://mock-world.test"},
                "goal": {},
                "brief": "Test brief",
            },
        })
        assert result["accepted"] is True

    asyncio.run(scenario_start())

    manager.runner.run_turn = fake_run_turn

    return manager


def delivery(event_id="event-1"):
    return {
        "tool": "deliver",
        "args": {
            "run_id": "test-run",
            "kind": "tick",
            "event_id": event_id,
            "virtual_now": "2026-01-01T00:00:00Z",
            "payload": {},
        },
    }


def test_start_session_defers_discovery(monkeypatch, tmp_path):
    manager = make_manager(monkeypatch, tmp_path)
    calls = []

    async def fake_discovery(*args):
        calls.append("discovery")
        return {}

    monkeypatch.setattr(manager, "_discover_world", fake_discovery)

    assert manager.db.get_kv("world_discovery_complete") is False
    assert calls == []


def test_first_delivery_discovers_once_and_duplicate_is_ignored(
    monkeypatch, tmp_path
):
    manager = make_manager(monkeypatch, tmp_path)
    discoveries = []
    turns = []

    async def fake_discovery(*args):
        discoveries.append(1)
        return {"view": {}, "policies": {}}

    async def fake_run_turn(**kwargs):
        turns.append(1)
        return {"status": "ok"}

    monkeypatch.setattr(manager, "_discover_world", fake_discovery)
    manager.runner.run_turn = fake_run_turn

    async def scenario():
        first = await manager.handle_call(delivery())
        second = await manager.handle_call(delivery())

        assert first["status"] == "handled"
        assert second["status"] == "handled"
        assert len(discoveries) == 1
        assert len(turns) == 1
        assert manager.db.get_kv("world_discovery_complete") is True

    asyncio.run(scenario())


def test_failed_discovery_can_retry_same_event_id(
    monkeypatch, tmp_path
):
    manager = make_manager(monkeypatch, tmp_path)
    attempts = []
    turns = []

    async def fake_discovery(*args):
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("simulated discovery failure")
        return {"view": {}, "policies": {}}

    async def fake_run_turn(**kwargs):
        turns.append(1)
        return {"status": "ok"}

    monkeypatch.setattr(manager, "_discover_world", fake_discovery)
    manager.runner.run_turn = fake_run_turn

    async def scenario():
        first = await manager.handle_call(delivery())
        assert first["status"] == "error"
        assert manager.db.get_kv("world_discovery_complete") is False

        second = await manager.handle_call(delivery())
        assert second["status"] == "handled"
        assert len(attempts) == 2
        assert len(turns) == 1
        assert manager.db.get_kv("world_discovery_complete") is True

    asyncio.run(scenario())
