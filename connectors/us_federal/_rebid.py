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
# Why full competition was not used. A code outside these lists is shown and called unknown.
LAW = {"OTH"}
OTHER_REASON = {"UNQ", "FOC", "UR", "PDR", "UT", "STD", "ONE", "URG", "MES", "IA", "RES", "NS", "PI", "MPT", "SP2", "BND"}
# How an order under a larger contract was offered to the companies on that contract.
ORDER_COMPETED = {"FAIR", "CSA"}
ORDER_LAW = {"OSA"}
ORDER_LIMITED = {"URG", "ONE", "FOO", "MG", "SS"}
SET_ASIDES = {
    "SBA", "SBP", "8A", "8AN", "8AC", "HZC", "HZS", "SDVOSBC", "SDVOSBS", "VSA", "VSS", "WOSB", "WOSBSS",
    "EDWOSB", "EDWOSBSS", "BI", "IEE", "ISBEE", "HMP", "HMT",
}

HEADLINE = {
    "restricted_by_law": "A federal contract is ending, but a law let the agency award it without open competition last time.",
    "not_competed": "A federal contract is ending, but it was awarded without competition last time.",
    "option_time_left": "A federal contract has a current end date, but the agency can extend it without a new competition.",
    "one_time_work": "A federal project is due to finish. It looks like one-time work, so there may be nothing to rebid.",
    "unknown": "A federal contract is ending, and its record does not make clear how it was awarded.",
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
    if aside_text and aside != "NONE":
        facts.append(f"Set-aside, as recorded: {aside_text}")
    if parent:
        facts.append(f"Order under contract: {clean_text(parent.get('piid')) or 'number not stated'}")

    reasons: list[tuple[str, str]] = []
    unfamiliar = [
        f"{name} {text}"
        for name, code, text, known in (
            ("award", extent, extent_text, COMPETED | NOT_COMPETED),
            ("reason", why, why_text, LAW | OTHER_REASON),
            ("order", order, order_text, ORDER_COMPETED | ORDER_LAW | ORDER_LIMITED),
            ("set-aside", aside, aside_text, SET_ASIDES | {"NONE"}),
        )
        if text and code not in known
    ]
    # A reason for skipping competition on an award marked as competed is a contradiction, not a finding.
    conflict = extent in COMPETED and why in LAW | OTHER_REASON
    by_law = (why in LAW and not conflict) or order in ORDER_LAW
    skipped = extent in NOT_COMPETED or (why in OTHER_REASON and not conflict) or order in ORDER_LIMITED
    if by_law:
        reasons.append(("restricted_by_law", "The record cites a law that allowed this award without open competition. The next award may or may not be restricted the same way."))
    elif skipped:
        reasons.append(("not_competed", "The record says this award was not competed. The next one may be handled differently."))
    if end and latest and latest > end:
        facts.append(f"Could be extended to: {latest}")
        reasons.append(("option_time_left", f"The agency has option time it has not used, up to {latest}. It may keep the same company until then."))
    # PSC Y is construction and Z2 is repair or alteration of buildings and roads.
    if psc.startswith(("Y", "Z2")):
        reasons.append(("one_time_work", "The product code is for construction or repair, which is usually one job. The end date may only mean the job is finishing."))
    if parent:
        reasons.append(("order_under_contract", "This is an order under a larger contract. Later orders may go only to companies already on that contract, and any option time there is not shown here."))
    if aside in SET_ASIDES:
        reasons.append(("set_aside", "The last award was limited, in whole or in part, to the kind of business named in the set-aside. The next one may differ."))
    if unfamiliar:
        reasons.append(("unknown", f"The kit doesn't know what this means and draws nothing from it: {'; '.join(unfamiliar)}."))
    elif conflict:
        reasons.append(("unknown", "The record marks the award as competed and also gives a reason for not competing it, so the kit can't tell which is right."))
    elif not by_law and not skipped:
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
