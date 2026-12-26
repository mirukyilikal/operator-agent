from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
import yaml

from .persistence import OperatorDB


def approx_tokens(text: str) -> int:
    return max(1, len(text) // 4)


class ProductRegistry:
    """Single source of truth for products, versions, prices, and evidence."""

    def __init__(self, yaml_path: str | Path, db: OperatorDB):
        self.yaml_path = Path(yaml_path)
        self.db = db
        self._load_initial()

    def _load_initial(self) -> None:
        existing = self.db.get_kv("product_registry_state")
        if existing is not None:
            return
        with open(self.yaml_path, encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        state: dict[str, dict[str, Any]] = {}
        for p in raw.get("products", []):
            pid = p["id"]
            ver = int(float(p.get("version", 1)))
            amount = (p.get("price") or {}).get("amount")
            state[pid] = {
                "current_version": ver,
                "versions": {str(ver): amount},
                "record": p,
            }
        self.db.set_kv("product_registry_state", state)

    def _state(self) -> dict[str, Any]:
        return self.db.get_kv("product_registry_state", {})

    def set_price(self, product_id: str, *, version: int, amount: Optional[float]) -> None:
        state = self._state()
        prod = state[product_id]
        prod["versions"][str(version)] = amount
        prod["current_version"] = version
        prod["record"].setdefault("price", {})["amount"] = amount
        prod["record"]["version"] = version
        self.db.set_kv("product_registry_state", state)

    def get_price(self, product_id: str, *, version: Optional[int] = None) -> Optional[float]:
        state = self._state()
        prod = state[product_id]
        ver = str(version if version is not None else prod["current_version"])
        return prod["versions"].get(ver)

    def current_version(self, product_id: str) -> int:
        return int(self._state()[product_id]["current_version"])

    def get_product(self, product_id: str) -> dict[str, Any]:
        return dict(self._state()[product_id]["record"])

    def evidence_files(self, product_id: str) -> set[str]:
        rec = self.get_product(product_id)
        return {e["file"] for e in rec.get("evidence", []) if "file" in e}

    def evidence_for_claim(self, product_id: str, claim_id: str) -> Optional[str]:
        rec = self.get_product(product_id)
        for e in rec.get("evidence", []):
            if e.get("claim") == claim_id:
                return e.get("file")
        return None


@dataclass
class AgentContext:
    agent_id: str
    prospect_id: Optional[str]
    product_id: str
    registry_version: int
    quoted_price_snapshot: Optional[float]
    commitments: list[str] = field(default_factory=list)
    history: list[str] = field(default_factory=list)
    summary: str = ""
    context_refs: list[str] = field(default_factory=list)
    token_budget: int = 4000
    token_count: int = 0


class ContextAssembler:
    BUDGETS = {"A001": 2000, "A002": 3000, "A003": 5000, "A004": 1000, "A005": 4000, "A006": 4000}

    def __init__(self, db: OperatorDB, product_registry: ProductRegistry):
        self.db = db
        self.products = product_registry

    def build(
        self,
        agent_id: str,
        *,
        prospect: Optional[str] = None,
        product: str = "P001",
        registry_version: Optional[int] = None,
    ) -> AgentContext:
        ver = registry_version if registry_version is not None else self.products.current_version(product)
        price = self.products.get_price(product, version=ver)
        commitments, history = [], []
        refs = [f"product:{product}:v{ver}", "rules:RULES.md"]

        if prospect:
            mem_commitments = self.db.get_current_memory(scope="prospect", subject=prospect, key="commitment")
            commitments = [str(m["content"]) for m in mem_commitments]
            mem_notes = self.db.get_current_memory(scope="prospect", subject=prospect, key="note")
            history = [str(m["content"]) for m in mem_notes]
            refs.append(f"prospect_memory:{prospect}")

        ctx = AgentContext(
            agent_id=agent_id,
            prospect_id=prospect,
            product_id=product,
            registry_version=ver,
            quoted_price_snapshot=price,
            commitments=commitments,
            history=history,
            context_refs=refs,
            token_budget=self.BUDGETS.get(agent_id, 3000),
        )
        return self.compact_if_needed(ctx)

    def compact_if_needed(self, ctx: AgentContext) -> AgentContext:
        joined = "\n".join(ctx.history) + "\n" + "\n".join(ctx.commitments)
        ctx.token_count = approx_tokens(joined)
        if ctx.token_count > ctx.token_budget and len(ctx.history) > 4:
            older = ctx.history[:-4]
            ctx.summary = f"Summary of {len(older)} earlier turns (compacted under {ctx.token_budget} tok)."
            ctx.history = ctx.history[-4:]
            new_joined = ctx.summary + "\n" + "\n".join(ctx.history) + "\n" + "\n".join(ctx.commitments)
            ctx.token_count = approx_tokens(new_joined)
        return ctx

    def is_stale(self, ctx: AgentContext) -> bool:
        return ctx.registry_version != self.products.current_version(ctx.product_id)
