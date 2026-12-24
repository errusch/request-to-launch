import json
import shutil
import socket
import threading
from http.client import HTTPConnection
from pathlib import Path

import pytest

from request_to_launch import models as m
from request_to_launch import server
from request_to_launch.seams import Drawn, Seams
from request_to_launch.store import DealFolder
from tests.small_launch import LAUNCH
from tests.test_view import DEAL, FINDINGS, line, row

PRICES = Path(__file__).parent / "fixtures" / "price_pages.pdf"


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "deal.json").write_text(json.dumps(DEAL.to_json()))
    folder = DealFolder(tmp_path)
    folder.save_findings(FINDINGS)
    (tmp_path / "pages").mkdir()
    (tmp_path / "pages" / "contract-761.webp").write_bytes(b"picture")
    return folder


@pytest.fixture
def call(folder):
    running = server.make(folder, reviewer="Eric", port=0)
    threading.Thread(target=running.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    port = running.server_address[1]

    def send(method, path, body=None, **headers):
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        base = {"Host": f"127.0.0.1:{port}", "X-Launch": "1", "Content-Type": "application/json"}
        connection.request(method, path, json.dumps(body) if body is not None else None, {**base, **headers})
        reply = connection.getresponse()
        return reply.status, reply.read()

    yield send
    running.shutdown()


def test_the_page_and_its_data_are_served(call):
    status, body = call("GET", "/")
    assert status == 200 and b"<html" in body
    status, body = call("GET", "/api/deal")
    assert status == 200 and json.loads(body)["deal"]["id"] == "cooper-city"


def test_the_status_page_needs_a_launch_record(call, folder):
    assert json.loads(call("GET", "/api/deal")[1])["record"] is None
    status, body = call("GET", "/api/launch")
    assert status == 404 and json.loads(body)["error"].startswith("history.json is missing")
    for name, record in (("deal", LAUNCH.deal), ("findings", LAUNCH.findings), ("history", LAUNCH.history)):
        (folder.path / f"{name}.json").write_text(json.dumps(record.to_json()))
    assert call("GET", "/status.html")[0] == 200
    assert json.loads(call("GET", "/api/launch")[1])["weeks"][0]["ends"] == LAUNCH.history.weeks[0].ends
    assert json.loads(call("GET", "/api/deal")[1])["record"]["live"] == "September 30, 2025"


def test_the_decisions_of_a_finished_launch_open_with_their_results(call, folder):
    for name, record in (("deal", LAUNCH.deal), ("findings", LAUNCH.findings), ("history", LAUNCH.history)):
        (folder.path / f"{name}.json").write_text(json.dumps(record.to_json()))
    folder.save_decisions(LAUNCH.decisions())
    shown = json.loads(call("GET", "/api/deal")[1])
    assert [row["passed"] is not None for row in shown["rows"]] == [True, True, True]
    assert shown["counts"]["requirements_decided"] == 3


def test_a_page_that_asks_for_everything_at_once_gets_it_all(folder):
    """A browser opens many connections in one go. They wait in line instead of being cut off."""
    waiting = server.make(folder, reviewer="Eric", port=0)
    lines = []
    try:
        for _ in range(40):  # nobody answers yet, so all of them have to wait in line
            lines = [*lines, socket.create_connection(waiting.server_address[:2], timeout=1)]
        for one in lines:
            one.sendall(b"GET /style.css HTTP/1.0\r\nHost: localhost\r\n\r\n")
        for _ in lines:
            waiting.handle_request()
        assert {one.recv(15) for one in lines} == {b"HTTP/1.0 200 OK"}
    finally:
        for one in lines:
            one.close()
        waiting.server_close()


def test_a_browser_that_moves_on_is_no_error(folder, capsys):
    """Leaving a page before its pictures have arrived must not fill the terminal with error text."""
    running = server.make(folder, reviewer="Eric", port=0)
    for problem in (BrokenPipeError(), ConnectionResetError(), ValueError("a real mistake")):
        try:
            raise problem
        except Exception:
            running.handle_error(None, ("127.0.0.1", 1))
    running.server_close()
    said = capsys.readouterr().err
    assert "a real mistake" in said and "BrokenPipeError" not in said and "ConnectionResetError" not in said


def test_a_decision_is_saved_and_the_new_page_comes_back(call, folder):
    status, body = call("POST", "/api/decide", {"id": "R02", "action": "approve"})
    assert status == 200
    assert json.loads(body)["counts"]["requirements_decided"] == 1
    saved = folder.decisions().items["R02"]
    assert (saved.action, saved.by) == ("approve", "Eric")


def test_several_clean_rows_can_be_approved_at_once(call, folder):
    status, _ = call("POST", "/api/decide", {"ids": ["R01", "R02"], "action": "approve"})
    assert status == 200
    assert set(folder.decisions().items) == {"R01", "R02"}


def test_undo_takes_the_decision_back_but_keeps_the_record(call, folder):
    call("POST", "/api/decide", {"id": "R02", "action": "approve"})
    status, _ = call("POST", "/api/undo", {"id": "R02"})
    assert status == 200
    assert folder.decisions().items == {}
    assert [line.action for line in folder.decisions().log] == ["approve", "undo"]


def test_several_decisions_can_be_taken_back_at_once(call, folder):
    call("POST", "/api/decide", {"ids": ["R01", "R02"], "action": "approve"})
    assert call("POST", "/api/undo", {"ids": ["R01", "R02"]})[0] == 200
    assert folder.decisions().items == {}
    assert call("POST", "/api/undo", {"ids": ["R01"]})[0] == 400


@pytest.mark.parametrize("body", [
    {"id": "R99", "action": "approve"},
    {"id": "R02", "action": "maybe"},
    {"id": "R02", "action": "ask"},
    {"id": "P01", "action": "settled"},
    {"id": "R02", "action": "change", "changes": {"due": {"kind": "planned", "date": "soon"}}},
    {"id": "R02", "action": "change", "changes": {"owner": "nobody"}},
    {"id": "R02", "action": "change", "changes": {"ready_by": "someday"}},
])
def test_choices_that_make_no_sense_are_refused_in_plain_words(call, folder, body):
    status, reply = call("POST", "/api/decide", body)
    assert status == 400
    assert json.loads(reply)["error"]
    assert folder.decisions() == m.Decisions()


@pytest.fixture
def checklist(folder):
    lines = tuple(line(f"R05.{n}", "kept") for n in (1, 2, 3))
    folder.save_findings(m.replace(FINDINGS, requirements=(row("R05", trail="kept", problems=(), lines=lines), row())))
    return folder


def leave_out(ids, **more):
    return {"id": "R05", "action": "change", "changes": {"without": ids}, **more}


def test_single_lines_can_be_left_out_with_a_reason(call, checklist):
    status, body = call("POST", "/api/decide", leave_out(["R05.2"], note="The city withdrew it"))
    assert status == 200
    shown = next(r for r in json.loads(body)["rows"] if r["id"] == "R05")
    assert [x["left_out"] for x in shown["lines"]] == [False, True, False]
    assert checklist.decisions().items["R05"].note == "The city withdrew it"


@pytest.mark.parametrize(("body", "said"), [
    (leave_out(["R05.2"]), "reason"),
    (leave_out(["R05.9"], note="n"), "R05.9"),
    (leave_out(["R05.1", "R05.2", "R05.3"], note="n"), "whole requirement"),
    (leave_out("R05.1", note="n"), "list"),
    ({"id": "R01", "action": "change", "changes": {"without": ["R01"]}, "note": "n"}, "whole requirement"),
])
def test_leaving_lines_out_is_refused_when_it_makes_no_sense(call, checklist, body, said):
    status, reply = call("POST", "/api/decide", body)
    assert status == 400
    assert said in json.loads(reply)["error"]
    assert checklist.decisions().items == {}


def test_an_answer_needs_its_text(call):
    assert call("POST", "/api/decide", {"id": "P01", "action": "answered"})[0] == 400
    answer = {"text": "Included.", "by_role": "Vendor", "date": "2027-01-05", "where": "email", "changes_contract": False}
    assert call("POST", "/api/decide", {"id": "P01", "action": "answered", "answer": answer})[0] == 200
    signed = {**answer, "changes_contract": True, "signed_on": "2027-01-20"}
    assert call("POST", "/api/decide", {"id": "P01", "action": "answered", "answer": signed})[0] == 200
    soon = {**signed, "signed_on": "soon"}
    assert call("POST", "/api/decide", {"id": "P01", "action": "answered", "answer": soon})[0] == 400


def test_plan_dates_are_saved_and_can_be_cleared(call, folder):
    assert call("POST", "/api/event", {"event": "work_start", "date": "2027-01-25"})[0] == 200
    assert folder.decisions().events == {"work_start": "2027-01-25"}
    assert call("POST", "/api/event", {"event": "work_start", "date": None})[0] == 200
    assert folder.decisions().events == {}
    assert call("POST", "/api/event", {"event": "work_start", "date": "2027-02-31"})[0] == 400


def test_page_pictures_are_served_and_nothing_else_is(call, folder):
    folder.save_drawn(Drawn(pages={"contract-761": Seams()}))
    assert call("GET", "/pages/contract-761.webp") == (200, b"picture")
    for path in ("/pages/contract-999.webp", "/pages/..%2Fdeal.json", "/../deal.json", "/deal.json", "/pages/seams.json"):
        assert call("GET", path)[0] == 404


def test_any_other_page_is_drawn_when_it_is_opened(call, folder):
    (folder.path / "pdf").mkdir()
    shutil.copy(PRICES, folder.path / "pdf" / "contract.pdf")  # its first page counts as 712 here
    status, body = call("GET", "/pages/contract-714.webp")
    assert (status, body[:4]) == (200, b"RIFF")
    status, body = call("GET", "/words/contract-714")
    assert status == 200 and "Year 2 Total" in json.loads(body)["text"]
    for path in ("/pages/contract-715.webp", "/pages/proposal-1.webp", "/words/contract-715", "/words/deal"):
        assert call("GET", path)[0] == 404


def test_pages_of_a_background_paper_can_be_opened_too(folder, call):
    report = m.Document("background", "City staff report", "report.pdf", 708)
    (folder.path / "deal.json").write_text(json.dumps(m.replace(DEAL, documents=(*DEAL.documents, report)).to_json()))
    shutil.copy(PRICES, folder.path / "report.pdf")
    assert call("GET", "/pages/background-708.webp")[1][:4] == b"RIFF"
    assert "Year 2 Total" in json.loads(call("GET", "/words/background-710")[1])["text"]
    assert call("GET", "/pages/background-711.webp")[0] == 404


def test_the_page_can_say_how_to_send_the_plan(call, folder):
    assert json.loads(call("GET", "/api/deal")[1])["send"] == f"launch send {folder.path}"


def test_a_folder_with_a_space_in_its_name_is_quoted(folder, tmp_path):
    spaced = tmp_path / "City of Cooper"
    spaced.mkdir()
    for name in ("deal.json", "findings.json"):
        shutil.copy(folder.path / name, spaced / name)
    assert shown(spaced)["send"] == f"launch send '{spaced}'"


def shown(path):
    """What the page is told about a deal folder."""
    running = server.make(DealFolder(path), reviewer="Eric", port=0)
    threading.Thread(target=running.handle_request, daemon=True).start()
    connection = HTTPConnection("127.0.0.1", running.server_address[1], timeout=5)
    connection.request("GET", "/api/deal")
    body = connection.getresponse().read()
    running.server_close()
    return json.loads(body)


def test_a_page_that_is_behind_cannot_replace_newer_decisions(call, folder):
    seen = json.loads(call("GET", "/api/deal")[1])["saves"]
    status, body = call("POST", "/api/decide", {"id": "R02", "action": "approve", "saves": seen})
    now = json.loads(body)["saves"]
    assert (status, now) == (200, seen + 1)
    for path, late in (("/api/decide", {"id": "R02", "action": "leave_out", "note": "n"}), ("/api/undo", {"id": "R02"}),
                       ("/api/event", {"event": "kickoff", "date": "2027-02-01"})):
        status, body = call("POST", path, {**late, "saves": seen})
        assert (status, json.loads(body)["behind"]) == (409, True)
        assert "another window" in json.loads(body)["error"]
    assert folder.decisions().items["R02"].action == "approve"
    assert call("POST", "/api/undo", {"id": "R02", "saves": now})[0] == 200


@pytest.mark.parametrize(("changes", "said"), [
    ({"due": {"kind": "from_event", "event": "kickoff", "days": 3012027}}, "too many days"),
    ({"due": {"kind": "from_event", "event": "kickoff", "days": "03/01/2027"}}, "whole number"),
    ({"evidence": None}, "proof"),
    ({"test": " "}, "test cannot be empty"),
    ({"text": None}, "requirement cannot be empty"),
    ({"start": "soon"}, "not a date"),
])
def test_bad_values_are_refused_before_anything_is_saved(call, folder, changes, said):
    call("POST", "/api/event", {"event": "kickoff", "date": "2027-02-01"})
    status, body = call("POST", "/api/decide", {"id": "R02", "action": "change", "changes": changes})
    assert (status, said in json.loads(body)["error"]) == (400, True)
    assert folder.decisions().items == {}


def test_the_day_work_starts_can_be_set_and_taken_back(call):
    def starts(day):
        status, body = call("POST", "/api/decide", {"id": "R02", "action": "change", "changes": {"start": day}})
        return status, next(r for r in json.loads(body)["rows"] if r["id"] == "R02")["starts"]

    assert [starts("2027-03-15"), starts(None)] == [(200, "Mar 15, 2027."), (200, None)]


def test_a_bad_value_that_was_saved_earlier_does_not_lock_the_page(call, folder):
    due = {"kind": "from_event", "event": "kickoff", "days": 3012027}
    changes = {"due": due, "evidence": None, "owner": "customer"}
    old = m.Decision("change", "Eric", "2026-12-23T09:00:00-06:00", changes=changes)
    folder.save_decisions(m.Decisions(events={"kickoff": "2027-02-01"}).with_item("R02", old))
    status, body = call("GET", "/api/deal")
    seen = json.loads(body)
    assert (status, seen["unusable"]) == (200, {"R02": ["due", "evidence"]})
    shown_row = next(r for r in seen["rows"] if r["id"] == "R02")
    assert (shown_row["owner"], bool(shown_row["evidence"])) == ("customer", True)
    assert call("POST", "/api/decide", {"id": "R01", "action": "approve"})[0] == 200
    assert folder.decisions().items["R02"] == old, "the saved words stay until somebody decides again"


def test_a_decision_that_is_put_back_keeps_its_day(call, folder):
    body = {"id": "P01", "action": "ask", "made_at": "2026-12-01T09:00:00-06:00"}
    assert call("POST", "/api/decide", body)[0] == 200
    assert folder.decisions().items["P01"].at == "2026-12-01T09:00:00-06:00"
    assert folder.decisions().log[-1].at > "2026-12-01T09:00:00-06:00"
    assert call("POST", "/api/decide", {**body, "made_at": "soon"})[0] == 400


def test_the_day_of_an_answer_has_to_be_a_day(call):
    answer = {"text": "Included.", "by_role": "Vendor", "date": "20271-01-05", "where": "email"}
    assert call("POST", "/api/decide", {"id": "P01", "action": "answered", "answer": answer})[0] == 400


def test_other_websites_cannot_make_decisions(call, folder):
    assert call("POST", "/api/decide", {"id": "R02", "action": "approve"}, **{"X-Launch": ""})[0] == 403
    assert call("POST", "/api/decide", {"id": "R02", "action": "approve"}, Host="evil.example")[0] == 403
    assert call("GET", "/api/deal", Host="evil.example")[0] == 403
    assert folder.decisions().items == {}
