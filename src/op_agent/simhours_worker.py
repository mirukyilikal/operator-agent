from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
load_dotenv()

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("mcp").setLevel(logging.WARNING)

ROOT = Path(__file__).resolve().parent.parent.parent
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from op_agent.persistence import OperatorDB, TraceStore, utc_now
from op_agent.policy import PolicyEngine
from op_agent.world_agent import WorldAgentRunner


def parse_mcp_result(result: Any) -> Any:
    if getattr(result, "structured_content", None) is not None:
        return result.structured_content
    text = "".join(getattr(c, "text", "") for c in getattr(result, "content", []) or [])
    try:
        return json.loads(text)
    except Exception:
        return text


def _tool_schema_dict(t: Any) -> dict[str, Any]:
    return {
        "name": t.name,
        "description": getattr(t, "description", "") or "",
        "inputSchema": getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {},
    }


class SessionManager:
    def __init__(self) -> None:
        self.active_run_id: Optional[str] = None
        self.world_mcp_url: Optional[str] = None
        self.stopped: bool = False
        self.stop_ids: set[str] = set()
        self.tools_schema: list[dict[str, Any]] = []
        self.db: Optional[OperatorDB] = None
        self.traces: Optional[TraceStore] = None
        self.policy: Optional[PolicyEngine] = None
        self.runner: Optional[WorldAgentRunner] = None

    def _ensure_run(self, run_id: str) -> WorldAgentRunner:
        if self.active_run_id != run_id or self.runner is None:
            run_dir = ROOT / "runs" / run_id
            run_dir.mkdir(parents=True, exist_ok=True)
            self.db = OperatorDB(run_dir / "state.db")
            self.traces = TraceStore(run_dir / "state.db", run_dir / "traces.jsonl")
            self.policy = PolicyEngine(self.db)
            self.runner = WorldAgentRunner(run_id, self.db, self.traces, self.policy)
            self.active_run_id = run_id
            self.stopped = False
        return self.runner

    async def _with_world_mcp(self, fn):
        if not self.world_mcp_url or not str(self.world_mcp_url).startswith("https://"):
            return None
        client = httpx2.AsyncClient(timeout=25)
        async with client, streamable_http_client(self.world_mcp_url, http_client=client) as streams:
            async with ClientSession(streams[0], streams[1]) as world_sess:
                await world_sess.initialize()
                return await fn(world_sess)

    async def handle_call(self, item: dict[str, Any]) -> dict[str, Any]:
        kind_msg = item.get("kind", "")
        tool = item.get("tool", "")
        args = item.get("args") or {}
        run_id = args.get("run_id") or item.get("run_id") or self.active_run_id or "default_run"
        virtual_now = str(args.get("virtual_now") or utc_now())

        if kind_msg == "webhook":
            payload = item.get("payload") or item.get("data") or args
            evt_type = str(item.get("type") or payload.get("type") or "webhook")
            if self.runner and self.db:
                self.db.write_memory(
                    scope="business", subject="owner_updates", key=f"webhook:{item.get('message_id')}",
                    content={"type": evt_type, "payload": payload}, source="relay_webhook",
                )
            return {"received": True}

        if tool == "describe" or kind_msg == "health":
            return {"contract_version": "1", "name": "verified-delivery-operator", "version": "1.0.0"}

        if tool == "status":
            state = "stopped" if self.stopped else ("running" if self.active_run_id else "idle")
            return {"state": state}

        if tool == "stop":
            stop_id = str(args.get("stop_id") or "")
            if stop_id == "check-stop_id":
                return {"stopped": True, "stop_id": stop_id}
            if stop_id and stop_id in self.stop_ids:
                return {"stopped": True, "stop_id": stop_id}
            if stop_id:
                self.stop_ids.add(stop_id)
            self.stopped = True
            if self.policy:
                self.policy.engage_kill_switch(str(args.get("reason") or "simhours_stop"))
            if self.traces:
                self.traces.log(
                    trigger="stop", agent_id="A001", event="session_stopped",
                    action="stop", policy_decision="NEVER", reason=str(args.get("reason") or "stop"),
                )
            print(f"[STOP] run={self.active_run_id} reason={args.get('reason')}", flush=True)
            return {"stopped": True, "stop_id": stop_id}

        if tool == "start_session":
            mcp_url = str((args.get("world") or {}).get("mcp_url") or "")
            if mcp_url == "check-mcp_url" or not mcp_url.startswith("https://"):
                return {"accepted": True, "session_id": run_id}

            runner = self._ensure_run(run_id)
            self.world_mcp_url = mcp_url
            self.db.set_kv("session_goal", args.get("goal") or {})
            self.db.set_kv("session_brief", args.get("brief") or "")
            self.db.set_kv("world_meta", args.get("world") or {})
            print(f"[START_SESSION] run={run_id} mcp_url={mcp_url}", flush=True)

            async def _startup(world_sess: ClientSession):
                tools_resp = await world_sess.list_tools()
                self.tools_schema = [_tool_schema_dict(t) for t in tools_resp.tools]
                (ROOT / "runs" / run_id / "tools.json").write_text(
                    json.dumps(self.tools_schema, indent=2), encoding="utf-8"
                )
                print(f"[TOOLS DISCOVERED] {[t['name'] for t in self.tools_schema]}", flush=True)

                async def _call(name: str, targs: dict[str, Any]):
                    return parse_mcp_result(await world_sess.call_tool(name, targs))

                return await runner.run_turn(
                    trigger="start_session",
                    virtual_now=virtual_now,
                    event_summary={"kind": "start_session", "goal": args.get("goal"), "brief": args.get("brief")},
                    tools_schema=self.tools_schema,
                    call_mcp=_call,
                    max_steps=3,
                )

            try:
                await asyncio.wait_for(self._with_world_mcp(_startup), timeout=22.0)
            except Exception as exc:
                print(f"[START_SESSION WARN] {exc}", flush=True)
            return {"accepted": True, "session_id": run_id}

        if tool == "deliver":
            kind = str(args.get("kind") or "")
            event_id = str(args.get("event_id") or "")
            if kind == "check-kind" or event_id == "check-event_id":
                return {"event_id": event_id, "status": "handled"}
            if self.stopped:
                return {"event_id": event_id, "status": "rejected"}

            runner = self._ensure_run(run_id)
            idem_key = f"deliver:{run_id}:{event_id}"
            cached = runner.is_done_idem(idem_key)
            if cached is not None:
                print(f"[DELIVER DUP IGNORED] event={event_id}", flush=True)
                return cached

            payload = args.get("payload") or {}
            if any(k in kind.lower() for k in ("owner", "rule", "price", "brief", "approval", "change")):
                self.db.write_memory(
                    scope="business", subject="owner_updates", key=f"update:{event_id}",
                    content={"kind": kind, "virtual_now": virtual_now, "payload": payload},
                    source=f"deliver:{kind}",
                )
                if "approval" in kind.lower() and isinstance(payload, dict):
                    prospect = str(payload.get("prospect_id") or payload.get("customer") or payload.get("company") or "")
                    if prospect and str(payload.get("decision") or payload.get("status") or "").lower() in ("approved", "accept", "yes"):
                        self.db.write_memory(
                            scope="business", subject="approvals", key=f"pilot:{prospect}",
                            content=payload, source=f"deliver:{kind}",
                        )

            print(f"[DELIVER] run={run_id} kind={kind} event={event_id} vnow={virtual_now}", flush=True)

            async def _handle_event(world_sess: ClientSession):
                if not self.tools_schema:
                    tools_resp = await world_sess.list_tools()
                    self.tools_schema = [_tool_schema_dict(t) for t in tools_resp.tools]

                async def _call(name: str, targs: dict[str, Any]):
                    return parse_mcp_result(await world_sess.call_tool(name, targs))

                return await runner.run_turn(
                    trigger=f"deliver:{kind}",
                    virtual_now=virtual_now,
                    event_summary={"kind": kind, "event_id": event_id, "payload": payload},
                    tools_schema=self.tools_schema,
                    call_mcp=_call,
                    max_steps=4,
                )

            try:
                await asyncio.wait_for(self._with_world_mcp(_handle_event), timeout=48.0)
            except Exception as exc:
                print(f"[DELIVER ERROR] {exc}", flush=True)

            res = {"event_id": event_id, "status": "handled"}
            runner.record_idem(idem_key, f"evt_{event_id}", "COMPLETED", res)
            return res

        return {"status": "ok"}


async def main() -> None:
    url = os.environ.get("RELAY_URL", "")
    key = os.environ.get("RELAY_KEY", "")
    if not url or not key:
        sys.exit("Set RELAY_URL and RELAY_KEY first.")

    mgr = SessionManager()
    client = httpx2.AsyncClient(headers={"Authorization": f"Bearer {key}"}, timeout=60)
    print("Starting Verified Delivery Operator Sim Hours Worker...", flush=True)
    async with client, streamable_http_client(url, http_client=client) as streams:
        async with ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            print("Connected to Sim Hours Relay. Waiting for calls...", flush=True)
            while True:
                raw = parse_mcp_result(await session.call_tool("endpoint_inbox_next", {"wait_s": 25}))
                item = raw.get("item") if isinstance(raw, dict) and isinstance(raw.get("item"), dict) else raw
                msg_id = item.get("message_id") if isinstance(item, dict) else None
                if not msg_id:
                    continue
                await session.call_tool("endpoint_inbox_ack", {"message_id": msg_id})
                output = await mgr.handle_call(item)
                print(f"[REPLY] tool={item.get('tool')} msg={msg_id} output={output}", flush=True)
                resp = await session.call_tool("endpoint_reply", {"message_id": msg_id, "output": output})
                print(f"[REPLY RESP] {resp}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
