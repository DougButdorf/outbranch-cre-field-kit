"""What a SAM.gov notice actually asks for, so that only a request for bids is called one.

"Active" on SAM.gov means the notice is posted, not that anyone can bid. Many active notices are
market research, plans or news. They are kept, because they come earlier than a bid, and named
for what they are.
"""

from __future__ import annotations

import re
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


# A date, then optionally a time, then optionally an offset. Anything else is not a deadline we can read.
DEADLINE = re.compile(r"(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2}(?::\d{2})?)(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?)?")


def deadline_state(deadline: Any, now: str) -> str:
    """Whether a published deadline is still ahead.

    "open" and "passed" are certain. "unclear" is the last day without a time and offset.
    "none" is no deadline. "unreadable" is text that is not a real date or time, even when it
    starts with a real date: it is never taken as open. It counts as passed if that date is past.
    """
    raw = clean_text(deadline) or ""
    if not raw:
        return "none"
    today, found = now[:10], DEADLINE.fullmatch(raw)
    try:
        if not found:
            raise ValueError(raw)
        day, clock, offset = found.groups()
        if offset:
            offset = "+00:00" if offset == "Z" else offset if ":" in offset else f"{offset[:3]}:{offset[3:]}"
        moment = datetime.fromisoformat(f"{day}T{clock}{offset or ''}" if clock else day)
    except ValueError:
        start = clean_date(raw)
        return "passed" if start and start < today else "unreadable"
    if moment.tzinfo is not None:
        at = datetime.fromisoformat(now.replace("Z", "+00:00"))
        return "passed" if moment < (at if at.tzinfo else at.replace(tzinfo=timezone.utc)) else "open"
    return "passed" if day < today else "unclear" if day == today else "open"


def describe_notice(current_type: str | None, deadline: Any, now: str) -> dict[str, str]:
    """The signal type and wording for a notice. An open bid needs a request for bids and time left to answer it.

    Pass the type the notice has now. The type it was first posted as says nothing about today.
    """
    notice_type = clean_text(current_type)
    kind = (notice_type or "").lower()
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
            "unreadable": "its response deadline can't be read as a real date and time",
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
        f"The notice type is recorded as {notice_type}." if notice_type else "The record gives no current notice type.",
        "Open the notice and see what it asks for before acting on it.",
    ))
    return {"signal_type": ADVANCE, "demand": demand, "basis": basis, "next_step": step}
