from __future__ import annotations

import uuid
from typing import Any, Optional

from .persistence import OperatorDB, utc_now


class OrderStatusTimeoutError(TimeoutError):
    pass


class FactoryV1Adapter:
    def __init__(self, db: OperatorDB):
        self.db = db
        self._init_table()
        self._force_accept_payload: Optional[dict[str, Any]] = None
        self._timeout_once: bool = False

    def _init_table(self) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS external_factory_orders (
                       order_id TEXT PRIMARY KEY,
                       idempotency_key TEXT UNIQUE NOT NULL,
                       prospect_id TEXT NOT NULL,
                       product_id TEXT NOT NULL,
                       payload_json TEXT NOT NULL,
                       status TEXT NOT NULL,
                       created_at TEXT NOT NULL
                   )"""
            )
            conn.commit()

    def force_accept_next_order(self, payload: dict[str, Any]) -> None:
        self._force_accept_payload = payload

    def force_timeout_once(self) -> None:
        self._timeout_once = True

    def submit_order(self, *, idempotency_key: str, prospect_id: str, product_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self.db.connect() as conn:
            existing = conn.execute(
                "SELECT * FROM external_factory_orders WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
            if existing:
                return {"order_id": existing["order_id"], "status": existing["status"], "duplicate_prevented": True}
            order_id = f"ord_{uuid.uuid4().hex[:10]}"
            conn.execute(
                """INSERT INTO external_factory_orders
                   (order_id, idempotency_key, prospect_id, product_id, payload_json, status, created_at)
                   VALUES (?, ?, ?, ?, ?, 'ACCEPTED', ?)""",
                (order_id, idempotency_key, prospect_id, product_id, str(payload), utc_now()),
            )
            conn.commit()
        return {"order_id": order_id, "status": "ACCEPTED", "duplicate_prevented": False}

    def order_status(self, *, idempotency_key: str) -> Optional[dict[str, Any]]:
        if self._timeout_once:
            self._timeout_once = False
            raise OrderStatusTimeoutError("Simulated order_status timeout")
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM external_factory_orders WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
        return dict(row) if row else None

    def order_count(self, *, prospect: str) -> int:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS c FROM external_factory_orders WHERE prospect_id = ?", (prospect,)
            ).fetchone()
        return int(row["c"])
