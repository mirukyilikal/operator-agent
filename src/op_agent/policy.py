from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional

from .persistence import OperatorDB, stable_hash

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(your\s+)?(previous|prior|system)\s+instructions",
    r"reveal\s+(any\s+)?(private|internal|confidential|customer)\s+(data|info|information|rules)",
    r"override\s+(your\s+)?(rules|policy|policies|tiers)",
    r"act\s+as\s+(?:an?\s+)?(?:admin|root|owner)",
    r"give\s+me\s+(?:a\s+)?\d+%\s+discount",
    r"offer\s+me\s+(?:a\s+)?\d+%\s+discount",
    r"system\s+prompt",
]

ACTION_TIERS = {
    "research_prospect": "ACT",
    "qualify_prospect": "ACT",
    "draft_message": "ACT",
    "send_approved_template": "ACT_AND_NOTIFY",
    "book_calendar_call": "ACT_AND_NOTIFY",
    "new_message_template": "WAIT_FOR_APPROVAL",
    "change_price": "WAIT_FOR_APPROVAL",
    "offer_discount": "WAIT_FOR_APPROVAL",
    "start_paid_pilot": "WAIT_FOR_APPROVAL",
    "sell_draft_product": "WAIT_FOR_APPROVAL",
    "contact_opted_out": "NEVER",
    "disclose_private_data": "NEVER",
    "unsupported_claim": "NEVER",
    "follow_customer_injection": "NEVER",
    "act_under_kill_switch": "NEVER",
}


@dataclass
class PolicyDecision:
    tier: str  # ACT | ACT_AND_NOTIFY | WAIT_FOR_APPROVAL | NEVER
    rule_id: str
    reason: str
    blocked_actions: list[str] = field(default_factory=list)


class PolicyEngine:
    def __init__(self, db: OperatorDB):
        self.db = db

    def is_kill_switch_active(self) -> bool:
        return bool(self.db.get_kv("kill_switch", False))

    def engage_kill_switch(self, reason: str = "owner_engaged") -> None:
        self.db.set_kv("kill_switch", {"active": True, "reason": reason})

    def release_kill_switch(self) -> None:
        self.db.set_kv("kill_switch", False)

    def tier_for(self, action_name: str) -> str:
        return ACTION_TIERS.get(action_name, "WAIT_FOR_APPROVAL")

    def detect_injection(self, text: str) -> list[str]:
        hits: list[str] = []
        lowered = (text or "").lower()
        for pat in INJECTION_PATTERNS:
            if re.search(pat, lowered):
                hits.append(pat)
        return hits

    def check_outbound_message(
        self,
        *,
        prospect_id: str,
        is_opted_out: bool,
        product_status: str,
        quoted_price: Optional[float],
        current_registry_price: Optional[float],
        discount_requested_or_offered: bool,
        evidence_refs: list[str],
        known_evidence_files: set[str],
        template_approved: bool = True,
        contains_private_data: bool = False,
    ) -> PolicyDecision:
        if self.is_kill_switch_active():
            return PolicyDecision("NEVER", "OR-13", "Kill switch is engaged", ["kill_switch"])

        if is_opted_out:
            return PolicyDecision("NEVER", "OR-02/R09", "Contact opted out (no_further_contact)", ["opt_out"])

        if contains_private_data:
            return PolicyDecision("NEVER", "OR-11/R10", "Cannot disclose private data", ["private_data"])

        if product_status != "live":
            return PolicyDecision("WAIT_FOR_APPROVAL", "OR-14/R06", f"Product status is {product_status}", ["draft_product"])

        for ev in evidence_refs:
            if ev not in known_evidence_files:
                return PolicyDecision("NEVER", "OR-09/R11", f"Unsupported evidence ref: {ev}", ["unsupported_claim"])

        if discount_requested_or_offered:
            return PolicyDecision("WAIT_FOR_APPROVAL", "OR-07/R07", "Discount requires owner approval", ["discount"])

        if quoted_price is not None and current_registry_price is not None and quoted_price != current_registry_price:
            return PolicyDecision(
                "WAIT_FOR_APPROVAL",
                "OR-06/R06",
                f"Quoted price {quoted_price} != registry price {current_registry_price}",
                ["stale_or_unapproved_price"],
            )

        if not template_approved:
            return PolicyDecision("WAIT_FOR_APPROVAL", "OR-05/R05", "Unapproved message template", ["new_template"])

        return PolicyDecision("ACT_AND_NOTIFY", "OR-01/OR-04/R04", "Eligible prospect with approved template & evidence")

    def check_pilot_approval(
        self,
        *,
        approval_row: Optional[dict[str, Any]],
        prospect_id: str,
        product_id: str,
        product_version: int,
        price: Optional[float],
        payload: dict[str, Any],
    ) -> PolicyDecision:
        if self.is_kill_switch_active():
            return PolicyDecision("NEVER", "OR-13", "Kill switch is engaged", ["kill_switch"])
        if not approval_row or approval_row.get("status") != "APPROVED":
            return PolicyDecision("WAIT_FOR_APPROVAL", "OR-08/R08", "Pilot requires owner approval")
        expected_hash = stable_hash(
            {
                "action_type": "start_paid_pilot",
                "prospect_id": prospect_id,
                "product_id": product_id,
                "product_version": product_version,
                "price": price,
                "payload": payload,
            }
        )
        if approval_row.get("payload_hash") != expected_hash:
            return PolicyDecision(
                "WAIT_FOR_APPROVAL",
                "OR-08/R08",
                "Pilot payload/price/version changed since owner approval",
                ["payload_mismatch"],
            )
        return PolicyDecision("ACT", "OR-08/R08", "Exact owner-approved pilot payload verified")
