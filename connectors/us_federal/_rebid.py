"""What an ending federal contract's own record says about whether it might be rebid.

The record describes the last award, never the next one. Each reason is kept and shown, because
they mean different things: a law that limited who could be asked, option time the agency has
not used, an order that only certain companies could compete for, one-time work, or a record
that does not say. None of them makes a contract an open bid. Only a current notice does.
"""

from __future__ import annotations

from typing import Any

from connectors._common import clean_date, clean_text

COMPETED = {"A", "D", "F", "CDO"}
NOT_COMPETED = {"B", "C", "E", "G", "NDO"}
# How an order under a larger contract was offered to the companies on that contract.
ORDER_COMPETED = {"FAIR", "CSA"}
NO_SET_ASIDE = {"NONE", "NO SET ASIDE USED."}

HEADLINE = {
    "restricted_by_law": "A federal contract is ending, but a law let the agency award it without open competition last time.",
    "not_competed": "A federal contract is ending, but it was awarded without competition last time.",
    "option_time_left": "A federal contract has a current end date, but the agency can extend it without a new competition.",
    "one_time_work": "A federal project is due to finish. It looks like one-time work, so there may be nothing to rebid.",
    "unknown": "A federal contract is ending, and the record does not say how it was awarded.",
    "competed_before": "A federal contract that was competed last time is ending, so it may be competed again.",
}


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def rebid_check(award: dict[str, Any]) -> dict[str, Any]:
    """Return the facts to show, the reasons found, and wording that claims no more than they do."""
    tx = _dict(award.get("latest_transaction_contract_data"))
    period = _dict(award.get("period_of_performance"))
    parent = _dict(award.get("parent_award"))

    def field(name: str) -> tuple[str, str]:
        code = (clean_text(tx.get(name)) or "").upper()
        return code, (clean_text(tx.get(f"{name}_description")) or code)

    extent, extent_text = field("extent_competed")
    why, why_text = field("other_than_full_and_open")
    order, order_text = field("fair_opportunity_limited")
    aside, aside_text = field("type_set_aside")
    psc = (clean_text(tx.get("product_or_service_code")) or "").upper()
    end, latest = clean_date(period.get("end_date")), clean_date(period.get("potential_end_date"))

    facts = [f"How it was awarded, as recorded: {extent_text}" if extent_text else "How it was awarded: not stated in this record"]
    if why_text:
        facts.append(f"Reason given for not using full competition: {why_text}")
    if order_text:
        facts.append(f"How the order was offered to companies already on the contract: {order_text}")
    has_aside = bool(aside_text) and aside not in NO_SET_ASIDE and aside_text.upper() not in NO_SET_ASIDE
    if has_aside:
        facts.append(f"Set-aside, as recorded: {aside_text}")
    if parent:
        facts.append(f"Order under contract: {clean_text(parent.get('piid')) or 'number not stated'}")

    reasons: list[tuple[str, str]] = []
    by_law = any("STATUT" in text.upper() for text in (why_text, order_text))
    if by_law:
        reasons.append(("restricted_by_law", "The record cites a law that allowed this award without open competition. The next award may or may not be restricted the same way."))
    elif extent in NOT_COMPETED or why or (order and order not in ORDER_COMPETED):
        reasons.append(("not_competed", "The record says this award was not competed. The next one may be handled differently."))
    if end and latest and latest > end:
        facts.append(f"Could be extended to: {latest}")
        reasons.append(("option_time_left", f"The agency has option time it has not used, up to {latest}. It may keep the same company until then."))
    # PSC Y is construction and Z2 is repair or alteration of buildings and roads.
    if psc.startswith(("Y", "Z2")):
        reasons.append(("one_time_work", "The product code is for construction or repair, which is usually one job. The end date may only mean the job is finishing."))
    if parent:
        reasons.append(("order_under_contract", "This is an order under a larger contract. Later orders may go only to companies already on that contract, and any option time there is not shown here."))
    if has_aside:
        reasons.append(("set_aside", "The last award was limited to the kind of business named in the set-aside. Check that the bidder qualifies."))
    if not reasons or not {"restricted_by_law", "not_competed"} & {code for code, _ in reasons}:
        if extent in COMPETED:
            reasons.append(("competed_before", "It was competed last time. That does not say when, or whether, it will be competed again."))
        else:
            reasons.append(("unknown", "The record does not say whether this award was competed."))

    codes = [code for code, _ in reasons]
    main = next(code for code in HEADLINE if code in codes)
    return {
        "observed": facts,
        "codes": codes,
        "demand": f"{HEADLINE[main]} This is not an open bid.",
        "basis": f"Rebid check: {', '.join(codes)}. " + " ".join(text for _, text in reasons) + " The record describes the last award, not the next one.",
        "next_step": (
            "Search SAM.gov for a current notice for this work. Without one, there is nothing to bid on. "
            + ("Ask the contracting office whether it will use the option time. " if "option_time_left" in codes else "Ask the contracting office what it plans when this contract ends. ")
            + "The current holder may need a subcontractor."
        ),
    }
