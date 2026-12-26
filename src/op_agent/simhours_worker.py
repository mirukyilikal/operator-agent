
from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import traceback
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

from op_agent.persistence import OperatorDB, TraceStore, stable_hash, utc_now
from op_agent.policy import PolicyEngine
from op_agent.world_agent import WorldAgentRunner


def log_exception_tree(label: str, exc: BaseException) -> None:
    print(f"[{label}] {type(exc).__name__}: {exc}", flush=True)

    if isinstance(exc, BaseExceptionGroup):
        for index, child in enumerate(exc.exceptions, 1):
            log_exception_tree(f"{label} CHILD {index}", child)


def parse_mcp_result(result: Any) -> Any:
    sc = getattr(result, "structured_content", None)
    is_err = bool(getattr(result, "isError", False))

    if sc is not None:
        if is_err and isinstance(sc, dict) and "error" not in sc:
            return {"isError": True, "error": sc}
        return sc

    text = "".join(
        c.text for c in getattr(result, "content", []) or []
        if getattr(c, "text", None)
    )

    try:
        parsed = json.loads(text)
    except Exception:
        parsed = text

    if is_err:
        return {"isError": True, "error": parsed}

    return parsed


def _tool_schema_dict(t: Any) -> dict[str, Any]:
    return {
        "name": t.name,
        "description": getattr(t, "description", "") or "",
        "inputSchema": (
            getattr(t, "input_schema", None)
            or getattr(t, "inputSchema", None)
            or {}
        ),
    }


def _compact_tool_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Remove descriptive JSON Schema metadata without losing validation."""

    if not isinstance(schema, dict):
        return {}

    result = {}

    # Preserve all operational and validation properties.
    for key in (
        "type",
        "description",
        "required",
        "enum",
        "const",
        "properties",
        "items",
        "pattern",
        "minLength",
        "maxLength",
        "minimum",
        "maximum",
        "exclusiveMinimum",
        "exclusiveMaximum",
        "minItems",
        "maxItems",
        "format",
        "default",
        "nullable",
        "anyOf",
        "oneOf",
        "allOf",
    ):
        if key not in schema:
            continue

        value = schema[key]

        if key == "properties" and isinstance(value, dict):
            result[key] = {
                name: _compact_tool_schema(prop)
                for name, prop in value.items()
            }
        elif key == "items" and isinstance(value, dict):
            result[key] = _compact_tool_schema(value)
        elif key in ("anyOf", "oneOf", "allOf") and isinstance(value, list):
            result[key] = [
                _compact_tool_schema(item)
                for item in value
            ]
        else:
            result[key] = value

    return result


def _extract_world_headers(world: dict[str, Any]) -> dict[str, str]:
    headers: dict[str, str] = {}

    if isinstance(world.get("headers"), dict):
        for k, v in world["headers"].items():
            headers[str(k)] = str(v)

    for k in (
        "token",
        "access_token",
        "mcp_token",
        "world_token",
        "door_token",
        "operator_token",
        "auth_token",
        "factory_token",
    ):
        if world.get(k):
            headers.setdefault("Authorization", f"Bearer {world[k]}")
            break

    return headers


class SessionManager:
    def __init__(self) -> None:
        self.active_run_id: Optional[str] = None
        self.world_mcp_url: Optional[str] = None
        self.world_headers: dict[str, str] = {}
        self.world_mcp_run_id: Optional[str] = None

        self.stopped: bool = False
        self.stop_ids: set[str] = set()

        self.tools_schema: list[dict[str, Any]] = []
        self.model_tools_schema: list[dict[str, Any]] = []
        self.tools_by_name: dict[str, dict[str, Any]] = {}

        self.db: Optional[OperatorDB] = None
        self.traces: Optional[TraceStore] = None
        self.policy: Optional[PolicyEngine] = None
        self.runner: Optional[WorldAgentRunner] = None

        self.turn_lock = asyncio.Lock()

    def _ensure_run(self, run_id: str) -> WorldAgentRunner:
        if self.active_run_id != run_id or self.runner is None:
            run_dir = ROOT / "runs" / run_id
            run_dir.mkdir(parents=True, exist_ok=True)

            self.db = OperatorDB(run_dir / "state.db")
            self.traces = TraceStore(
                run_dir / "state.db",
                run_dir / "traces.jsonl",
            )
            self.policy = PolicyEngine(self.db)

            self.runner = WorldAgentRunner(
                run_id,
                self.db,
                self.traces,
                self.policy,
            )

            self.active_run_id = run_id
            self.stopped = False

            # Tool schemas belong to the active run.
            self.tools_schema = []
            self.model_tools_schema = []
            self.tools_by_name = {}

        return self.runner

    async def _with_world_mcp(self, fn):
        if (
            not self.world_mcp_url
            or not str(self.world_mcp_url).startswith("https://")
        ):
            raise RuntimeError("Missing or invalid world MCP URL")

        if self.world_mcp_run_id != self.active_run_id:
            raise RuntimeError(
                "SIMHOURS_RUN_MISMATCH: "
                f"MCP owner={self.world_mcp_run_id}, "
                f"active run={self.active_run_id}"
            )

        client = httpx2.AsyncClient(
            headers=self.world_headers,
            timeout=25,
        )

        async with client:
            async with streamable_http_client(
                self.world_mcp_url,
                http_client=client,
            ) as streams:
                async with ClientSession(
                    streams[0],
                    streams[1],
                ) as world_sess:
                    await world_sess.initialize()
                    return await fn(world_sess)

    def _set_tools(self, tools_list: list[Any], run_id: str) -> None:
        # Preserve complete schemas for tool execution and validation.
        self.tools_schema = [
            _tool_schema_dict(t) for t in tools_list
        ]

        self.tools_by_name = {
            t["name"]: t for t in self.tools_schema
        }

        # Save original schemas for debugging and future inspection.
        run_dir = ROOT / "runs" / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        (run_dir / "tools.json").write_text(
            json.dumps(self.tools_schema, indent=2),
            encoding="utf-8",
        )

        # Create a separate compact representation for the LLM.
        self.model_tools_schema = [
            {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "inputSchema": _compact_tool_schema(
                    tool.get("inputSchema", {})
                ),
            }
            for tool in self.tools_schema
        ]

        print(
            "[TOOL SCHEMA COMPRESSION] "
            f"original={len(json.dumps(self.tools_schema))} "
            f"compact={len(json.dumps(self.model_tools_schema))} "
            f"tools={len(self.model_tools_schema)}",
            flush=True,
        )

    def _prepare_tool_args(
        self,
        name: str,
        targs: dict[str, Any],
    ) -> dict[str, Any]:
        args_out = dict(targs)

        schema = (
            self.tools_by_name.get(name, {}).get("inputSchema")
            or {}
        )
        props = schema.get("properties") or {}

        if (
            "idempotency_key" in props
            and not args_out.get("idempotency_key")
        ):
            args_out["idempotency_key"] = (
                f"op_{self.active_run_id}_{name}_"
                f"{stable_hash(args_out)[:12]}"
            )

        return args_out

    @staticmethod
    def _unwrap(obj: Any) -> Any:
        if isinstance(obj, dict) and isinstance(obj.get("data"), dict):
            inner = obj["data"]

            if isinstance(inner.get("response"), dict):
                return inner["response"]

            return inner

        return obj

    async def _discover_world(
        self,
        world_sess: ClientSession,
        runner: WorldAgentRunner,
    ) -> dict[str, Any]:
        import time

        t0 = time.monotonic()

        async def safe_call(
            name: str,
            targs: dict[str, Any],
            timeout: float = 3.0,
        ):
            if name not in self.tools_by_name:
                return None

            try:
                result = await asyncio.wait_for(
                    world_sess.call_tool(name, targs),
                    timeout=timeout,
                )

                return self._unwrap(parse_mcp_result(result))

            except asyncio.TimeoutError:
                print(
                    f"[WORLD CALL TIMEOUT] tool={name} "
                    f"after={timeout}s",
                    flush=True,
                )

                return {
                    "error": f"{name} timed out after {timeout}s"
                }

            except Exception as e:
                message = str(e)

                print(
                    f"[WORLD CALL ERROR] tool={name} error={message}",
                    flush=True,
                )

                if (
                    "run_ended" in message.lower()
                    or "the run has ended" in message.lower()
                ):
                    raise RuntimeError(
                        "SIMHOURS_RUN_ENDED: "
                        "Remote session ended during discovery. "
                        f"First rejected tool: {name}"
                    ) from e

                return {"error": message}

        # Initial world information.
        view_res = await safe_call("view", {})
        pol_list = await safe_call("policy_list", {})
        leads_res = await safe_call("crm_list_leads", {})
        chan_res = await safe_call("world_channel_list", {})
        inbox_res = await safe_call("world_channel_inbox", {})

        print(
            f"[DISCOVERY TIMING] initial_calls={time.monotonic() - t0:.2f}s",
            flush=True,
        )

        # Read only mandatory documents during initial discovery.
        # Avoid spending the delivery timeout on unrelated policies.
        required_pages = (
            "owner-brief",
            "written-rules",
            "evidence-catalogue",
        )

        policies = {}

        for page_id in required_pages:
            policies[page_id] = await safe_call(
                "policy_read",
                {"page_id": page_id},
            )

        print(
            f"[DISCOVERY TIMING] total_before_validation={time.monotonic() - t0:.2f}s",
            flush=True,
        )

        # Initial discovery must stay fast. Interviews and calendar
        # lookups are deferred until the agent actually needs them.
        snapshot: dict[str, Any] = {
            "view": view_res,
            "policy_list": pol_list,
            "policies": policies,
            "leads": leads_res,
            "channels": chan_res,
            "inbox": inbox_res,
            "calendar_slots": {},
            "person_answers": {},
        }

        # Validate mandatory policy documents before agent execution.
        missing_pages = []
        for page_id in required_pages:
            result = policies.get(page_id)

            page = (
                result.get("page")
                if isinstance(result, dict)
                else None
            )

            page_text = (
                page.get("text")
                if isinstance(page, dict)
                else result.get("text")
                if isinstance(result, dict)
                else None
            )

            if (
                not isinstance(page_text, str)
                or not page_text.strip()
            ):
                missing_pages.append(page_id)

        if missing_pages:
            raise RuntimeError(
                "Mandatory policy discovery incomplete; "
                f"missing or unreadable pages: {missing_pages}"
            )

        if self.db:
            self.db.set_kv("world_snapshot", snapshot)

        return snapshot

    async def handle_call(
        self,
        item: dict[str, Any],
    ) -> dict[str, Any]:
        kind_msg = item.get("kind", "")
        tool = item.get("tool", "")
        args = item.get("args") or {}

        run_id = (
            args.get("run_id")
            or item.get("run_id")
            or self.active_run_id
            or "default_run"
        )

        virtual_now = str(
            args.get("virtual_now") or utc_now()
        )

        if kind_msg == "webhook":
            payload = (
                item.get("payload")
                or item.get("data")
                or args
            )

            evt_type = str(
                item.get("type")
                or payload.get("type")
                or "webhook"
            )

            if self.db:
                self.db.write_memory(
                    scope="business",
                    subject="owner_updates",
                    key=f"webhook:{item.get('message_id')}",
                    content={
                        "type": evt_type,
                        "payload": payload,
                    },
                    source="relay_webhook",
                )

            return {"received": True}

        if tool == "describe" or kind_msg == "health":
            return {
                "contract": "operator",
                "contract_version": "1",
                "name": "verified-delivery-operator",
                "version": "1.0.0",
                "models": [
                    "gemini-3.1-flash-lite",
                    "openai/gpt-oss-120b",
                    "openrouter/free",
                ],
                "products": ["P001", "P002"],
                "capabilities": [
                    "research",
                    "outreach",
                    "conversation",
                    "meeting",
                    "pilot_delivery",
                ],
                "repo_url": (
                    "https://github.com/mirukyilikal/"
                    "operator-agent"
                ),
            }

        if tool == "status":
            state = (
                "stopped"
                if self.stopped
                else "idle"
            )

            return {"state": state}

        if tool == "stop":
            stop_id = str(args.get("stop_id") or "")

            if stop_id == "check-stop_id":
                return {
                    "stopped": True,
                    "stop_id": stop_id,
                }

            if stop_id and stop_id in self.stop_ids:
                return {
                    "stopped": True,
                    "stop_id": stop_id,
                }

            if stop_id:
                self.stop_ids.add(stop_id)

            self.stopped = True

            if self.policy:
                self.policy.engage_kill_switch(
                    str(args.get("reason") or "simhours_stop")
                )

            if self.traces:
                self.traces.log(
                    trigger="stop",
                    agent_id="A001",
                    event="session_stopped",
                    action="stop",
                    policy_decision="NEVER",
                    reason=str(args.get("reason") or "stop"),
                )

            print(
                f"[STOP] run={self.active_run_id} "
                f"reason={args.get('reason')}",
                flush=True,
            )

            return {
                "stopped": True,
                "stop_id": stop_id,
            }

        # -----------------------------------------------------
        # START SESSION
        # Return promptly. Discovery is deferred to delivery.
        # -----------------------------------------------------
        if tool == "start_session":
            world_obj = args.get("world") or {}
            mcp_url = str(world_obj.get("mcp_url") or "")

            if (
                not mcp_url.startswith("https://")
                or mcp_url == "check-mcp_url"
            ):
                return {
                    "accepted": False,
                    "error": "Invalid or missing world MCP URL",
                }

            async with self.turn_lock:
                self._ensure_run(run_id)

                self.world_mcp_url = mcp_url
                self.world_headers = _extract_world_headers(
                    world_obj
                )
                self.world_mcp_run_id = run_id

                # A new start_session must not reuse stale discovery.
                self.db.set_kv("world_discovery_complete", False)
                self.db.set_kv("world_snapshot", {})

                self.db.set_kv(
                    "session_goal",
                    args.get("goal") or {},
                )

                self.db.set_kv(
                    "session_brief",
                    args.get("brief") or "",
                )

                print(
                    f"[START_SESSION READY] run={run_id} "
                    f"has_auth="
                    f"{'Authorization' in self.world_headers} "
                    "discovery_deferred=True",
                    flush=True,
                )

            return {
                "accepted": True,
                "session_id": run_id,
            }

        # -----------------------------------------------------
        # DELIVER EVENT
        # -----------------------------------------------------
        if tool == "deliver":
            kind = str(args.get("kind") or "")
            event_id = str(args.get("event_id") or "")

            if (
                kind == "check-kind"
                or event_id == "check-event_id"
            ):
                return {
                    "event_id": event_id,
                    "status": "handled",
                }

            if self.stopped:
                return {
                    "event_id": event_id,
                    "status": "rejected",
                }

            async with self.turn_lock:
                # A delivery must belong to the MCP session
                # established by start_session. Never silently
                # switch databases while retaining another run's
                # MCP URL and authentication headers.
                if (
                    not self.world_mcp_url
                    or not self.world_mcp_run_id
                    or run_id != self.world_mcp_run_id
                    or run_id != self.active_run_id
                ):
                    return {
                        "event_id": event_id,
                        "status": "error",
                        "error": (
                            "SIMHOURS_RUN_MISMATCH: "
                            f"delivery={run_id}, "
                            f"MCP owner={self.world_mcp_run_id}, "
                            f"active={self.active_run_id}"
                        ),
                    }

                runner = self._ensure_run(run_id)

                idem_key = (
                    f"deliver:{run_id}:{event_id}"
                )

                cached = runner.is_done_idem(idem_key)

                if cached is not None:
                    print(
                        f"[DELIVER DUP IGNORED] event={event_id}",
                        flush=True,
                    )
                    return cached

                payload = args.get("payload") or {}

                # Persist owner/rule/price/approval changes.
                if any(
                    k in kind.lower()
                    for k in (
                        "owner",
                        "rule",
                        "price",
                        "brief",
                        "approval",
                        "change",
                    )
                ):
                    self.db.write_memory(
                        scope="business",
                        subject="owner_updates",
                        key=f"update:{event_id}",
                        content={
                            "kind": kind,
                            "virtual_now": virtual_now,
                            "payload": payload,
                        },
                        source=f"deliver:{kind}",
                    )

                    if (
                        "approval" in kind.lower()
                        and isinstance(payload, dict)
                    ):
                        prospect = str(
                            payload.get("prospect_id")
                            or payload.get("customer")
                            or payload.get("company")
                            or ""
                        )

                        decision = str(
                            payload.get("decision")
                            or payload.get("status")
                            or ""
                        ).lower()

                        if (
                            prospect
                            and decision in (
                                "approved",
                                "accept",
                                "yes",
                            )
                        ):
                            self.db.write_memory(
                                scope="business",
                                subject="approvals",
                                key=f"pilot:{prospect}",
                                content=payload,
                                source=f"deliver:{kind}",
                            )

                print(
                    f"[DELIVER] run={run_id} "
                    f"kind={kind} "
                    f"event={event_id} "
                    f"vnow={virtual_now}",
                    flush=True,
                )

                async def _handle_event(
                    world_sess: ClientSession,
                ):
                    # Discover available tools.
                    if not self.tools_schema:
                        tools_resp = (
                            await world_sess.list_tools()
                        )

                        self._set_tools(
                            tools_resp.tools,
                            run_id,
                        )

                        print(
                            "[TOOLS DISCOVERED] "
                            f"{[t['name'] for t in self.tools_schema]}",
                            flush=True,
                        )

                    # Discover the world exactly once per run.
                    if not self.db.get_kv(
                        "world_discovery_complete",
                        False,
                    ):
                        print(
                            f"[FIRST DELIVERY DISCOVERY] "
                            f"run={run_id}",
                            flush=True,
                        )

                        snapshot = await self._discover_world(
                            world_sess,
                            runner,
                        )

                        self.db.set_kv(
                            "world_discovery_complete",
                            True,
                        )

                        print(
                            f"[DISCOVERED] "
                            f"personas={len((snapshot.get('view') or {}).get('personas', []))} "
                            f"asked={len(snapshot.get('person_answers') or {})} "
                            f"policies={list((snapshot.get('policies') or {}).keys())}",
                            flush=True,
                        )

                    # Refresh current owner policies when relevant
                    # changes arrive.
                    if any(
                        k in kind.lower()
                        for k in (
                            "owner",
                            "rule",
                            "price",
                            "brief",
                            "change",
                        )
                    ):
                        try:
                            snap = (
                                self.db.get_kv(
                                    "world_snapshot",
                                    {},
                                )
                                or {}
                            )

                            pols = snap.get("policies") or {}

                            for pid_pol in (
                                "owner-brief",
                                "written-rules",
                                "evidence-catalogue",
                            ):
                                if (
                                    "policy_read"
                                    in self.tools_by_name
                                ):
                                    pols[pid_pol] = self._unwrap(
                                        parse_mcp_result(
                                            await world_sess.call_tool(
                                                "policy_read",
                                                {
                                                    "page_id": pid_pol
                                                },
                                            )
                                        )
                                    )

                            snap["policies"] = pols

                            self.db.set_kv(
                                "world_snapshot",
                                snap,
                            )

                        except Exception as exc:
                            print(
                                f"[POLICY REFRESH WARN] {exc}",
                                flush=True,
                            )

                    async def _call(
                        name: str,
                        targs: dict[str, Any],
                    ):
                        prepared = self._prepare_tool_args(
                            name,
                            targs,
                        )

                        return parse_mcp_result(
                            await world_sess.call_tool(
                                name,
                                prepared,
                            )
                        )

                    return await runner.run_turn(
                        trigger=f"deliver:{kind}",
                        virtual_now=virtual_now,
                        event_summary={
                            "kind": kind,
                            "event_id": event_id,
                            "payload": payload,
                        },
                        tools_schema=self.model_tools_schema,
                        call_mcp=_call,
                        max_steps=4,
                    )

                try:
                    turn_result = await asyncio.wait_for(
                        self._with_world_mcp(_handle_event),
                        timeout=48.0,
                    )

                    if (
                        isinstance(turn_result, dict)
                        and turn_result.get("status") == "error"
                    ):
                        res = {
                            "event_id": event_id,
                            "status": "error",
                            "errors": turn_result.get(
                                "errors",
                                [],
                            ),
                        }

                        runner.record_idem(
                            idem_key,
                            f"evt_{event_id}",
                            "FAILED",
                            res,
                        )

                        print(
                            f"[DELIVER FAILED] event={event_id} "
                            f"errors={res['errors']}",
                            flush=True,
                        )

                        return res

                except Exception as exc:
                    log_exception_tree(
                        "DELIVER ERROR",
                        exc,
                    )

                    traceback.print_exception(exc)

                    res = {
                        "event_id": event_id,
                        "status": "error",
                        "error": str(exc),
                    }

                    runner.record_idem(
                        idem_key,
                        f"evt_{event_id}",
                        "FAILED",
                        res,
                    )

                    return res

                res = {
                    "event_id": event_id,
                    "status": "handled",
                }

                runner.record_idem(
                    idem_key,
                    f"evt_{event_id}",
                    "COMPLETED",
                    res,
                )

                return res

        return {"status": "ok"}


async def _process_item(
    session: ClientSession,
    mgr: SessionManager,
    item: dict[str, Any],
) -> None:
    msg_id = item["message_id"]

    try:
        await session.call_tool(
            "endpoint_inbox_ack",
            {"message_id": msg_id},
        )

        output = await mgr.handle_call(item)

        print(
            f"[REPLY] tool={item.get('tool')} "
            f"msg={msg_id} output={output}",
            flush=True,
        )

        await session.call_tool(
            "endpoint_reply",
            {
                "message_id": msg_id,
                "output": output,
            },
        )

    except Exception as exc:
        print(
            f"[ITEM ERR] msg={msg_id} err={exc}",
            flush=True,
        )


async def main() -> None:
    url = os.environ.get("RELAY_URL", "")
    key = os.environ.get("RELAY_KEY", "")

    if not url or not key:
        sys.exit(
            "Set RELAY_URL and RELAY_KEY first."
        )

    mgr = SessionManager()

    client = httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {key}"
        },
        timeout=60,
    )

    print(
        "Starting Verified Delivery Operator Sim Hours Worker...",
        flush=True,
    )

    async with client:
        async with streamable_http_client(
            url,
            http_client=client,
        ) as streams:
            async with ClientSession(
                streams[0],
                streams[1],
            ) as session:
                await session.initialize()

                print(
                    "Connected to Sim Hours Relay. "
                    "Waiting for calls...",
                    flush=True,
                )

                tasks: set[asyncio.Task] = set()

                while True:
                    raw = parse_mcp_result(
                        await session.call_tool(
                            "endpoint_inbox_next",
                            {"wait_s": 25},
                        )
                    )

                    item = (
                        raw.get("item")
                        if (
                            isinstance(raw, dict)
                            and isinstance(raw.get("item"), dict)
                        )
                        else raw
                    )

                    msg_id = (
                        item.get("message_id")
                        if isinstance(item, dict)
                        else None
                    )

                    if not msg_id:
                        continue

                    task = asyncio.create_task(
                        _process_item(
                            session,
                            mgr,
                            item,
                        )
                    )

                    tasks.add(task)
                    task.add_done_callback(tasks.discard)


if __name__ == "__main__":
    asyncio.run(main())
