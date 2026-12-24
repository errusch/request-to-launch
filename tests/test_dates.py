from datetime import date, timedelta

import pytest

from request_to_launch import dates
from request_to_launch.models import Due, Source

EVENTS = {"contract_start": "2027-01-04", "work_start": "2027-01-18"}


def test_a_stated_date_is_used_as_is():
    found = dates.resolve(Due(kind="stated", date="2027-03-01"), {})
    assert (found.date, found.origin) == (date(2027, 3, 1), "stated")


@pytest.mark.parametrize(("doc", "said"), [
    ("contract", "Written in the contract"), ("proposal", "Written in the vendor's proposal"),
    ("request", "Written in the customer's request"), (None, "Written in the documents"),
])
def test_a_stated_date_names_the_paper_it_is_in(doc, said):
    source = Source(doc, 12, "by March 1, 2027") if doc else None
    assert dates.resolve(Due(kind="stated", date="2027-03-01", source=source), {}).reason == said


def test_ten_days_before_work_starts():
    found = dates.resolve(Due(kind="from_event", event="work_start", days=-10), EVENTS)
    assert found.date == date(2027, 1, 8)
    assert "10 days before work starts" in found.reason


@pytest.mark.parametrize("event", dates.PLAN_ORDER)
def test_a_date_counted_from_our_own_plan_date_says_so(event):
    found = dates.resolve(Due(kind="from_event", event=event, days=-10), {event: "2027-01-18"})
    assert (found.date, found.origin) == (date(2027, 1, 8), "planned")
    assert found.reason == f"10 days before {dates.EVENT_WORDS[event]}. Counted from our plan date"


@pytest.mark.parametrize("event", ["contract_start", "final_acceptance"])
def test_a_date_counted_from_an_event_the_contract_dates_stays_calculated(event):
    found = dates.resolve(Due(kind="from_event", event=event, days=5), {event: "2027-01-04"})
    assert (found.date, found.origin) == (date(2027, 1, 9), "calculated")
    assert found.reason == f"5 days after {dates.EVENT_WORDS[event]}"


def test_business_days_skip_weekends():
    due = Due(kind="from_event", event="contract_start", days=5, business_days=True)
    assert dates.resolve(due, EVENTS).date == date(2027, 1, 11)


def test_business_days_before_an_event():
    due = Due(kind="from_event", event="work_start", days=-1, business_days=True)
    assert dates.resolve(due, EVENTS).date == date(2027, 1, 15)


# The days off that the US Office of Personnel Management lists for these years. Weekend holidays move to a weekday.
FEDERAL = {
    2026: ("01-01", "01-19", "02-16", "05-25", "06-19", "07-03", "09-07", "10-12", "11-11", "11-26", "12-25"),
    2027: ("01-01", "01-18", "02-15", "05-31", "06-18", "07-05", "09-06", "10-11", "11-11", "11-25", "12-24", "12-31"),
}


@pytest.mark.parametrize("year", FEDERAL)
def test_a_federal_holiday_is_no_business_day(year):
    days = [date(year, 1, 1) + timedelta(days=n) for n in range(365)]
    off = [day for day in days if day.weekday() < 5 and not dates.is_business_day(day)]
    assert off == [date.fromisoformat(f"{year}-{day}") for day in FEDERAL[year]]


def test_the_days_left_leave_out_christmas():
    assert dates.business_days_between(date(2026, 12, 23), date(2026, 12, 30)) == 4


def test_no_date_until_the_event_has_one():
    found = dates.resolve(Due(kind="from_event", event="go_live", days=30), EVENTS)
    assert found.date is None
    assert found.origin == "waiting"
    assert "go-live" in found.reason


def test_an_event_without_a_day_count_falls_on_the_event():
    assert dates.resolve(Due(kind="from_event", event="work_start"), EVENTS).date == date(2027, 1, 18)


def test_a_date_typed_during_review_says_whose_date_it_is():
    found = dates.resolve(Due(kind="planned", date="2027-02-01"), EVENTS)
    assert (found.origin, found.reason) == ("planned", "Our plan date, set on the approval page")


def test_nothing_is_invented_when_no_date_is_given():
    found = dates.resolve(Due(kind="none"), EVENTS)
    assert (found.date, found.origin) == (None, "none")


OUR_PLAN = {"work_start": "2027-01-18", "testing": "2027-02-15"}


def test_without_a_date_in_the_papers_the_stage_gives_one_and_says_it_is_ours():
    found = dates.resolve(Due(kind="none"), OUR_PLAN, "testing")
    assert (found.date, found.origin) == (date(2027, 2, 15), "planned")
    assert found.reason == "Our plan, before testing starts. The documents give no date"


def test_an_event_that_has_no_date_also_falls_back_to_the_stage():
    found = dates.resolve(Due(kind="from_event", event="other", days=15, source=PAGE), OUR_PLAN, "work_start")
    assert (found.date, found.origin) == (date(2027, 1, 18), "planned")
    assert found.reason == "Our plan, before work starts. The documents tie it to an event with no date"


PAGE = Source("proposal", 790, "Prior to deployment, our engineers will sit with the departments")
WHOLE_PLAN = {"work_start": "2027-01-18", "testing": "2027-03-01", "go_live": "2027-04-05"}


@pytest.mark.parametrize(("event", "days", "business", "ready_by", "day", "reason"), [
    ("go_live", 0, False, "testing", "2027-03-01",
     "Our plan, before testing starts. The documents allow time until go-live"),
    ("go_live", None, False, "testing", "2027-03-01",
     "Our plan, before testing starts. The documents allow time until go-live"),
    ("go_live", -10, False, "testing", "2027-03-01",
     "Our plan, before testing starts. The documents allow time until 10 days before go-live"),
    ("testing", -1, True, "work_start", "2027-01-18",
     "Our plan, before work starts. The documents allow time until 1 business day before testing starts"),
    ("work_start", -10, False, "testing", "2027-01-08", "10 days before work starts. Counted from our plan date"),
    ("go_live", 0, False, "go_live", "2027-04-05", "The day of go-live. Counted from our plan date"),
    ("go_live", 5, False, "testing", "2027-04-10", "5 days after go-live. Counted from our plan date"),
])
def test_before_an_event_is_only_a_limit_so_the_earlier_date_counts(event, days, business, ready_by, day, reason):
    due = Due(kind="from_event", event=event, days=days, business_days=business, source=PAGE)
    found = dates.resolve(due, WHOLE_PLAN, ready_by)
    assert (found.date.isoformat(), found.origin, found.reason) == (day, "planned", reason)


def test_a_limit_the_contract_dates_stays_when_it_comes_first_or_the_stage_has_no_date():
    due = Due(kind="from_event", event="contract_start", days=0, source=PAGE)
    calculated = (date(2027, 1, 4), "calculated", "The day the contract starts")
    for events in (EVENTS, {"contract_start": "2027-01-04"}):
        found = dates.resolve(due, events, "work_start")
        assert (found.date, found.origin, found.reason) == calculated


def test_a_rule_set_during_review_counts_as_it_is():
    found = dates.resolve(Due(kind="from_event", event="go_live", days=0), WHOLE_PLAN, "testing")
    assert (found.date, found.reason) == (date(2027, 4, 5), "The day of go-live. Counted from our plan date")


def test_a_rule_set_during_review_waits_for_its_own_plan_date():
    found = dates.resolve(Due(kind="from_event", event="testing", days=30), {"go_live": "2027-04-05"}, "go_live")
    assert (found.date, found.origin) == (None, "waiting")
    assert found.reason == "30 days after testing starts. That date is not set yet"


def test_a_stage_without_a_date_gives_nothing():
    assert dates.resolve(Due(kind="none"), {}, "testing").date is None


@pytest.mark.parametrize("bad", ["2027-13-40", "soon"])
def test_a_bad_date_is_refused(bad):
    with pytest.raises(dates.DateError, match=bad):
        dates.resolve(Due(kind="stated", date=bad), {})


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [("2027-01-04", "2027-01-08", 4), ("2027-01-08", "2027-01-11", 1), ("2027-01-11", "2027-01-08", -1),
     ("2027-01-09", "2027-01-10", 0), ("2027-01-04", "2027-01-04", 0)],
)
def test_business_days_between(start, end, expected):
    assert dates.business_days_between(date.fromisoformat(start), date.fromisoformat(end)) == expected
