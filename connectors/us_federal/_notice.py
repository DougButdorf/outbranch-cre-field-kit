"""What a SAM.gov notice actually asks for, so that only a request for bids is called one.

"Active" on SAM.gov means the notice is posted, not that anyone can bid. Many active notices are
market research, plans or news. They are kept, because they come earlier than a bid, and named
for what they are.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from connectors._common import clean_date, clean_text

OPEN_BID = "federal_open_bid"
BID_UNCONFIRMED = "federal_bid_notice_unconfirmed"
ADVANCE = "federal_advance_notice"

BID_TYPES = {"solicitation", "combined synopsis/solicitation"}
ADVANCE_TYPES = {
    "sources sought": (
        "A federal agency is researching which companies could do this work. It is not asking for bids.",
        "Sources sought is market research. A bid may follow, change or never come.",
        "Read the notice and decide whether to answer the research request. Answering is not a bid. Watch SAM.gov for a solicitation.",
    ),
    "presolicitation": (
        "A federal agency plans to ask for bids on this work. It is not asking for them yet.",
        "A presolicitation announces a plan. The date shown may be for expressing interest, not for bids.",
        "Read the notice for the planned bid date and who may bid. Watch SAM.gov for the solicitation.",
    ),
    "special notice": (
        "A federal agency has posted news about this kind of work. It is not a request for bids.",
        "A special notice can be an event, a plan or an update. Only its text says which.",
        "Read the notice to see what it announces. Watch SAM.gov for a solicitation.",
    ),
}


def deadline_state(deadline: Any, now: str) -> str:
    """"open" or "passed" when that is certain, "unclear" on the last day without a full time, "none" without a date."""
    raw = clean_text(deadline) or ""
    # Python before 3.11 cannot read a "Z" ending.
    try:
        moment = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw)
    except ValueError:
        moment = None
    if moment is not None and moment.tzinfo is not None:
        at = datetime.fromisoformat(now.replace("Z", "+00:00"))
        return "passed" if moment < (at if at.tzinfo else at.replace(tzinfo=timezone.utc)) else "open"
    day = clean_date(raw)
    if day is None:
        return "none"
    return "passed" if day < now[:10] else "unclear" if day == now[:10] else "open"


def describe_notice(notice_type: str | None, deadline: Any, now: str) -> dict[str, str]:
    """The signal type and wording for a notice. An open bid needs a request for bids and time left to answer it."""
    kind = (notice_type or "").strip().lower()
    state = deadline_state(deadline, now)
    if kind in BID_TYPES:
        if state == "open":
            return {
                "signal_type": OPEN_BID,
                "demand": "A federal agency is asking for bids on this work now.",
                "basis": f"The notice is a {notice_type}, which asks for bids, and its response deadline had not passed when this was checked. Most need the bidder to be registered in SAM.gov.",
                "next_step": "Open the notice, read the work statement, attachments and set-aside, and confirm the deadline and who may bid before preparing a bid.",
            }
        gap = {
            "none": "it gives no response deadline",
            "unclear": "its deadline is today and gives no full time",
            "passed": "its response deadline has passed",
        }[state]
        return {
            "signal_type": BID_UNCONFIRMED,
            "demand": "A federal agency posted a request for bids, but this record doesn't confirm that bids are still being taken.",
            "basis": f"The notice is a {notice_type}, which asks for bids, but {gap}.",
            "next_step": "Open the notice and confirm that it is still taking bids, until when, and who may bid. Don't treat it as open until then.",
        }
    demand, basis, step = ADVANCE_TYPES.get(kind, (
        "A federal agency posted a notice about this kind of work. The kit doesn't recognize the notice type, so it can't say whether bids are wanted.",
        f"The notice type is recorded as {notice_type or 'nothing'}.",
        "Open the notice and see what it asks for before acting on it.",
    ))
    return {"signal_type": ADVANCE, "demand": demand, "basis": basis, "next_step": step}
