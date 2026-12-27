"""What a SAM.gov notice actually asks for, so that only a request for bids is called one.

"Active" on SAM.gov means the notice is posted, not that anyone can bid. Many active notices are
market research, plans or news. They are kept, because they come earlier than a bid, and named
for what they are.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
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
DEADLINE = re.compile(
    r"(?P<day>\d{4}-\d{2}-\d{2})"
    r"(?:[T ](?P<hour>[01]\d|2[0-3]):(?P<minute>[0-5]\d)(?::(?P<second>[0-5]\d)(?:\.(?P<fraction>\d+))?)?"
    r"(?P<offset>Z|[+-](?:0\d|1[0-4]):?[0-5]\d)?)?",
    re.ASCII,
)
# The earliest and latest clocks on Earth. A time with no offset could be on either.
EARLIEST, LATEST = timezone(timedelta(hours=14)), timezone(timedelta(hours=-12))


def _bounds(raw: str) -> tuple[datetime, datetime]:
    """The earliest and latest moment a published deadline could mean. Raises ValueError when it isn't a real one."""
    found = DEADLINE.fullmatch(raw)
    if not found:
        raise ValueError(raw)
    day = datetime.strptime(found["day"], "%Y-%m-%d")
    if found["hour"] is None:
        # Any time that day, on any clock.
        return day.replace(tzinfo=EARLIEST), (day + timedelta(days=1)).replace(tzinfo=LATEST)
    moment = day.replace(
        hour=int(found["hour"]), minute=int(found["minute"]), second=int(found["second"] or 0),
        microsecond=int((found["fraction"] or "")[:6].ljust(6, "0")),
    )
    offset = found["offset"]
    if offset is None:
        return moment.replace(tzinfo=EARLIEST), moment.replace(tzinfo=LATEST)
    ahead = timedelta() if offset == "Z" else timedelta(hours=int(offset[1:3]), minutes=int(offset[-2:]))
    zone = timezone(-ahead if offset[0] == "-" else ahead)
    if not timedelta(hours=-12) <= zone.utcoffset(None) <= timedelta(hours=14):
        raise ValueError(raw)
    return moment.replace(tzinfo=zone), moment.replace(tzinfo=zone)


def deadline_state(deadline: Any, now: str) -> str:
    """Whether a published deadline is still ahead of `now`.

    "open" and "passed" are certain: a deadline equal to `now` has passed. "unclear" has no full time
    and offset, and is too close to tell. "none" is no deadline. "unreadable" is text that is not a
    real date or time, even when it starts with a real date: it is never taken as open. It counts as
    passed if that date is past.
    """
    raw = clean_text(deadline) or ""
    if not raw:
        return "none"
    at = datetime.fromisoformat(now.replace("Z", "+00:00"))
    at = (at if at.tzinfo else at.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    try:
        first, last = (moment.astimezone(timezone.utc) for moment in _bounds(raw))
    except (ValueError, OverflowError):
        start = clean_date(raw)
        return "passed" if start and start < now[:10] else "unreadable"
    return "open" if first > at else "passed" if last <= at else "unclear"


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
            "unclear": "its deadline is too close to confirm without a time and offset",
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
