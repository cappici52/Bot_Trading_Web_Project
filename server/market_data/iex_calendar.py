from datetime import UTC, datetime, time
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
# Published IEX Equities schedule. Unknown years are deliberately fail-closed.
HOLIDAYS = {
    2026: frozenset("01-01 01-19 02-16 04-03 05-25 06-19 07-03 09-07 11-26 12-25".split()),
    2027: frozenset("01-01 01-18 02-15 03-26 05-31 06-18 07-05 09-06 11-25 12-24".split()),
    2028: frozenset("01-17 02-21 04-14 05-29 06-19 07-04 09-04 11-23 12-25".split()),
}
EARLY = {2026: {"11-27", "12-24"}, 2027: {"11-26"}, 2028: {"07-03", "11-24"}}


def equities_window(at):
    local = datetime.fromtimestamp(at / 1_000, UTC).astimezone(EASTERN)
    if local.year not in HOLIDAYS:
        return "UNKNOWN", None, None
    key = local.strftime("%m-%d")
    if local.weekday() >= 5 or key in HOLIDAYS[local.year]:
        return "CLOSED", None, None
    start = datetime.combine(local.date(), time(9, 30), EASTERN)
    end = datetime.combine(local.date(), time(13 if key in EARLY[local.year] else 16), EASTERN)
    opening, closing = int(start.timestamp() * 1_000), int(end.timestamp() * 1_000)
    return ("OPEN" if opening <= at < closing else "CLOSED"), opening, closing


def equities_session(_symbol, at):
    return equities_window(at)[0]
