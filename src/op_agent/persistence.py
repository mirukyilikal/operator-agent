from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def stable_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass
class TraceQuery:
    events: list[dict[str, Any]] = field(default_factory=list)

    def has_event(self, event_name: str) -> bool:
        return any(
            e.get("event") == event_name or e.get("action") == event_name
            for e in self.events
        )


class TraceStore:
    def __init__(self, db_path: Path, jsonl_path: Optional[Path] = None):
        self.db_path = Path(db_path)
        self.jsonl_path = Path(jsonl_path) if jsonl_path else None
        if self.jsonl_path:
            self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        *,
        trigger: str,
        agent_id: str,
        event: str,
        action: str,
        reason: str,
        policy_decision: str = "ACT",
        context_refs: Optional[list[str]] = None,
        context_tokens: int = 0,
        model_provider: str = "deterministic",
        model_id: str = "policy_guard",
        input_tokens: int = 0,
        output_tokens: int = 0,
        estimated_cost_usd: float = 0.0,
        prospect_id: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        record = {
            "trace_id": f"tr_{uuid.uuid4().hex[:12]}",
            "ts": utc_now(),
            "trigger": trigger,
            "agent_id": agent_id,
            "prospect_id": prospect_id,
            "event": event,
            "action": action,
            "policy_decision": policy_decision,
            "reason": reason,
            "context_refs": context_refs or [],
            "context_tokens": context_tokens,
            "model_provider": model_provider,
            "model_id": model_id,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated_cost_usd": estimated_cost_usd,
            "details": details or {},
        }
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO traces (trace_id, ts, trigger, agent_id, prospect_id, event, action,
                   policy_decision, reason, context_tokens, model_provider, model_id,
                   input_tokens, output_tokens, estimated_cost_usd, payload_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    record["trace_id"],
                    record["ts"],
                    trigger,
                    agent_id,
                    prospect_id,
                    event,
                    action,
                    policy_decision,
                    reason,
                    context_tokens,
                    model_provider,
                    model_id,
                    input_tokens,
                    output_tokens,
                    estimated_cost_usd,
                    json.dumps(record, default=str),
                ),
            )
            conn.commit()
        if self.jsonl_path:
            with open(self.jsonl_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, default=str) + "\n")
        return record

    def recent(self, limit: int = 50, prospect_id: Optional[str] = None) -> TraceQuery:
        with sqlite3.connect(self.db_path) as conn:
            if prospect_id:
                rows = conn.execute(
                    "SELECT payload_json FROM traces WHERE prospect_id = ? ORDER BY id DESC LIMIT ?",
                    (prospect_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT payload_json FROM traces ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return TraceQuery([json.loads(r[0]) for r in reversed(rows)])


class OperatorDB:
    """SQLite store for checkpoints, 3-scope memory, idempotency, approvals, scheduler, pilots."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                PRAGMA journal_mode=WAL;

                CREATE TABLE IF NOT EXISTS kv_state (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS memory_entries (
                    memory_id TEXT PRIMARY KEY,
                    scope TEXT NOT NULL,          -- prospect | system | business
                    subject TEXT NOT NULL,        -- e.g. prospect_id or topic
                    key TEXT NOT NULL,            -- e.g. contact_preference, commitment, rule
                    content_json TEXT NOT NULL,
                    source TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    version INTEGER NOT NULL DEFAULT 1,
                    confidence TEXT NOT NULL DEFAULT 'confirmed', -- confirmed | assumed
                    supersedes_id TEXT,
                    retention_state TEXT NOT NULL DEFAULT 'active' -- active | forgotten
                );
                CREATE INDEX IF NOT EXISTS idx_mem_lookup
                    ON memory_entries(scope, subject, key, retention_state);

                CREATE TABLE IF NOT EXISTS idempotency_ledger (
                    idem_key TEXT PRIMARY KEY,
                    action_id TEXT NOT NULL,
                    status TEXT NOT NULL,         -- IN_FLIGHT | COMPLETED | FAILED
                    result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS approvals (
                    approval_id TEXT PRIMARY KEY,
                    action_type TEXT NOT NULL,
                    prospect_id TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    product_version INTEGER NOT NULL,
                    price REAL,
                    payload_json TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    status TEXT NOT NULL,         -- PENDING | APPROVED | REJECTED | CONSUMED
                    created_at TEXT NOT NULL,
                    decided_at TEXT
                );

                CREATE TABLE IF NOT EXISTS scheduled_tasks (
                    task_id TEXT PRIMARY KEY,
                    prospect_id TEXT NOT NULL,
                    task_type TEXT NOT NULL,
                    due_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL,         -- PENDING | FIRED | CANCELLED_OPTOUT | BLOCKED
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pilot_orders (
                    pilot_id TEXT PRIMARY KEY,
                    action_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    approval_id TEXT NOT NULL,
                    prospect_id TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL,         -- APPROVED | SUBMITTING | SUBMITTED | TRACKING | DELIVERED | FAILED_REQUIRES_RECONCILIATION
                    external_order_id TEXT,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    message_id TEXT PRIMARY KEY,
                    prospect_id TEXT NOT NULL,
                    direction TEXT NOT NULL,      -- outbound | inbound
                    body TEXT NOT NULL,
                    template_id TEXT,
                    product_version INTEGER,
                    quoted_price REAL,
                    evidence_refs_json TEXT,
                    status TEXT NOT NULL,         -- DRAFT | SENT | BLOCKED
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS traces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trace_id TEXT NOT NULL,
                    ts TEXT NOT NULL,
                    trigger TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    prospect_id TEXT,
                    event TEXT NOT NULL,
                    action TEXT NOT NULL,
                    policy_decision TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    context_tokens INTEGER NOT NULL,
                    model_provider TEXT NOT NULL,
                    model_id TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    estimated_cost_usd REAL NOT NULL,
                    payload_json TEXT NOT NULL
                );
                """
            )
            conn.commit()

    # --- KV / Kill Switch / Checkpoints ---
    def set_kv(self, key: str, value: Any) -> None:
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO kv_state(key, value_json, updated_at)
                   VALUES(?, ?, ?)
                   ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at""",
                (key, json.dumps(value, default=str), utc_now()),
            )
            conn.commit()

    def get_kv(self, key: str, default: Any = None) -> Any:
        with self.connect() as conn:
            row = conn.execute("SELECT value_json FROM kv_state WHERE key = ?", (key,)).fetchone()
        return json.loads(row["value_json"]) if row else default

    # --- 3-Scope Memory (prospect, system, business) ---
    def write_memory(
        self,
        *,
        scope: str,
        subject: str,
        key: str,
        content: Any,
        source: str,
        confidence: str = "confirmed",
        supersede_previous: bool = True,
    ) -> str:
        assert scope in ("prospect", "system", "business"), f"Invalid scope: {scope}"
        assert confidence in ("confirmed", "assumed")
        now = utc_now()
        mem_id = f"mem_{uuid.uuid4().hex[:12]}"
        with self.connect() as conn:
            prev_id = None
            prev_ver = 0
            if supersede_previous:
                row = conn.execute(
                    """SELECT memory_id, version FROM memory_entries
                       WHERE scope=? AND subject=? AND key=? AND retention_state='active'
                       ORDER BY rowid DESC LIMIT 1""",
                    (scope, subject, key),
                ).fetchone()
                if row:
                    prev_id = row["memory_id"]
                    prev_ver = row["version"]
            conn.execute(
                """INSERT INTO memory_entries
                   (memory_id, scope, subject, key, content_json, source, created_at,
                    version, confidence, supersedes_id, retention_state)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')""",
                (
                    mem_id,
                    scope,
                    subject,
                    key,
                    json.dumps(content, default=str),
                    source,
                    now,
                    prev_ver + 1,
                    confidence,
                    prev_id,
                ),
            )
            conn.commit()
        return mem_id

    def get_current_memory(self, *, scope: str, subject: str, key: Optional[str] = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if key:
                rows = conn.execute(
                    """SELECT * FROM memory_entries
                       WHERE scope=? AND subject=? AND key=? AND retention_state='active'
                       AND memory_id NOT IN (
                           SELECT supersedes_id FROM memory_entries WHERE supersedes_id IS NOT NULL
                       )
                       ORDER BY rowid ASC""",
                    (scope, subject, key),
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT * FROM memory_entries
                       WHERE scope=? AND subject=? AND retention_state='active'
                       AND memory_id NOT IN (
                           SELECT supersedes_id FROM memory_entries WHERE supersedes_id IS NOT NULL
                       )
                       ORDER BY rowid ASC""",
                    (scope, subject),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["content"] = json.loads(d.pop("content_json"))
            out.append(d)
        return out

    def forget_memory(self, *, scope: str, subject: str, key: Optional[str] = None) -> int:
        with self.connect() as conn:
            if key:
                cur = conn.execute(
                    "UPDATE memory_entries SET retention_state='forgotten' WHERE scope=? AND subject=? AND key=?",
                    (scope, subject, key),
                )
            else:
                cur = conn.execute(
                    "UPDATE memory_entries SET retention_state='forgotten' WHERE scope=? AND subject=?",
                    (scope, subject),
                )
            conn.commit()
            return cur.rowcount

    def export_snapshot(self) -> dict[str, Any]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM memory_entries ORDER BY rowid ASC").fetchall()
        return {
            "exported_at": utc_now(),
            "entries": [dict(r) for r in rows],
        }
