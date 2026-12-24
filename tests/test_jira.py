import json

import httpx
import pytest

from request_to_launch import jira as j

TOKEN = "not-a-real-token"


def site(*replies, **options):
    """A Jira that gives the listed replies in order and records what it was asked."""
    calls, waits, left = [], [], list(replies)

    def handle(request):
        calls.append(request)
        reply = left.pop(0)
        if isinstance(reply, Exception):
            raise reply
        status, body, *headers = reply
        return httpx.Response(status, json=body, headers=headers[0] if headers else {})

    client = j.connect("example.atlassian.net", "me@example.com", TOKEN, transport=httpx.MockTransport(handle),
                       sleep=waits.append, **options)
    return client, calls, waits


def sent(request):
    return json.loads(request.content)


def row(number, label="rtl-a-r01", category="new"):
    return {"id": str(10050 + number), "key": f"LAUNCH-{number}", "fields": {
        "summary": "S", "labels": [label], "duedate": "2027-01-15", "parent": {"key": "LAUNCH-1"},
        "status": {"name": "To Do", "statusCategory": {"key": category}}}}


def test_the_token_never_shows():
    client, calls, _ = site((200, {"accountId": "abc"}))
    assert client.me() == "abc"
    assert TOKEN not in repr(client)
    assert calls[0].headers["Authorization"].startswith("Basic ")


def test_a_token_with_scopes_uses_the_other_address_but_links_use_the_site():
    client, calls, _ = site((200, {"accountId": "abc"}), cloud_id="cloud-1")
    client.me()
    assert str(calls[0].url) == "https://api.atlassian.com/ex/jira/cloud-1/rest/api/3/myself"
    assert client.browse("LAUNCH-1") == "https://example.atlassian.net/browse/LAUNCH-1"


@pytest.mark.parametrize("status, words", [
    (401, "did not accept the email and token"), (403, "not allowed"), (404, "cannot find"), (500, "error 500")])
def test_refusals_are_plain_sentences(status, words):
    client, _, _ = site((status, {}))
    with pytest.raises(j.JiraError, match=words) as caught:
        client.me()
    assert TOKEN not in str(caught.value)
    assert caught.value.status == status


def test_a_refused_token_names_the_scopes_it_needs_and_the_command_that_takes_a_new_one():
    client, _, _ = site((401, {"message": "Unauthorized; scope does not match"}))
    with pytest.raises(j.JiraError) as caught:
        client.me()
    assert str(caught.value) == (
        "Jira did not accept the email and token. Check the email, and that the token has not expired. "
        "If the token has scopes, it needs read:jira-user, read:jira-work and write:jira-work, "
        "plus manage:jira-configuration for --make-space. "
        "Make a new one at https://id.atlassian.com/manage-profile/security/api-tokens "
        "and run: launch connect jira --again")


def test_a_bad_request_shows_what_jira_said():
    client, _, _ = site((400, {"errorMessages": ["No"], "errors": {"duedate": "Bad date"}}))
    with pytest.raises(j.JiraError, match="No; duedate: Bad date"):
        client.create({})


def test_a_refusal_without_json_still_gives_a_sentence():
    page = httpx.MockTransport(lambda request: httpx.Response(400, text="<html>"))
    client = j.connect("example.atlassian.net", "e", TOKEN, transport=page)
    with pytest.raises(j.JiraError, match="error 400"):
        client.me()


def test_reads_wait_as_long_as_jira_asks():
    client, calls, waits = site(
        (429, {}, {"Retry-After": "7"}), (503, {}), httpx.ReadTimeout("slow"), (200, {"accountId": "a"}))
    assert client.me() == "a"
    assert len(calls) == 4
    assert 7 <= waits[0] < 8


def test_reads_give_up_after_a_few_tries():
    client, calls, _ = site(*[(429, {})] * j.TRIES)
    with pytest.raises(j.JiraError, match="pause") as caught:
        client.me()
    assert len(calls) == j.TRIES
    assert not caught.value.unsure


@pytest.mark.parametrize("reply", [(503, {}), (429, {}), httpx.ReadTimeout("slow")])
def test_a_create_is_never_repeated(reply):
    client, calls, _ = site(reply)
    with pytest.raises(j.JiraError) as caught:
        client.create({"summary": "x"})
    assert len(calls) == 1
    assert caught.value.unsure


def test_a_space_that_is_not_there():
    client, _, _ = site((404, {}))
    assert client.space("LAUNCH") is None


def test_making_a_space_checks_the_result():
    made = {"id": "1", "key": "LAUNCH", "simplified": True}
    client, calls, _ = site((200, {"accountId": "abc"}), (201, {"id": 1}), (200, made))
    assert client.make_space("LAUNCH", "Launch plans") == made
    assert sent(calls[1])["leadAccountId"] == "abc"
    client, _, _ = site((200, {"accountId": "abc"}), (201, {"id": 1}), (200, {**made, "simplified": False}))
    with pytest.raises(j.JiraError, match="not team-managed"):
        client.make_space("LAUNCH", "Launch plans")


def test_work_types_are_read_page_by_page():
    client, calls, _ = site((200, {"issueTypes": [{"id": "1", "name": "Epic"}], "total": 2}),
                            (200, {"issueTypes": [{"id": "2", "name": "Task"}], "total": 2}))
    assert client.work_types("LAUNCH") == {"Epic": "1", "Task": "2"}
    assert calls[1].url.params["startAt"] == "1"


def test_missing_and_extra_fields():
    rows = [{"fieldId": "summary", "required": True}, {"fieldId": "reporter", "required": True},
            {"fieldId": "team", "required": True}, {"fieldId": "priority", "required": True, "hasDefaultValue": True}]
    client, _, _ = site((200, {"fields": rows, "total": 4}))
    assert client.missing_fields("LAUNCH", "2", ["summary", "duedate"]) == (["duedate"], ["team"])


def test_find_follows_pages_and_passes_known_ids():
    client, calls, _ = site((200, {"issues": [row(2)], "nextPageToken": "t"}),
                            (200, {"issues": [row(3, "rtl-a-r02", "done")], "isLast": True}))
    found = client.find("LAUNCH", ["rtl-a-r01", "rtl-a-r02"], ["10052", "", "10053"])
    assert {name: issue.key for name, issue in found.items()} == {"rtl-a-r01": "LAUNCH-2", "rtl-a-r02": "LAUNCH-3"}
    assert (found["rtl-a-r01"].done, found["rtl-a-r02"].done) == (False, True)
    assert sent(calls[1])["reconcileIssues"] == [10052, 10053]
    assert sent(calls[1])["nextPageToken"] == "t"
    assert 'labels in ("rtl-a-r01", "rtl-a-r02")' in sent(calls[0])["jql"]


def test_an_item_that_is_being_worked_on_has_started():
    client, _, _ = site((200, {"issues": [row(2, category="indeterminate"), row(3)], "isLast": True}))
    assert [(i.started, i.done) for i in client.issues_under("LAUNCH-1")] == [(True, False), (False, False)]


def test_find_asks_for_fifty_labels_at_a_time():
    client, calls, _ = site((200, {"issues": []}), (200, {"issues": []}))
    assert client.find("LAUNCH", [f"rtl-{n}" for n in range(51)], []) == {}
    assert len(calls) == 2
    assert "reconcileIssues" not in sent(calls[0])


def test_the_oldest_item_wins_when_a_label_is_there_twice():
    client, _, _ = site((200, {"issues": [row(2), row(9)], "isLast": True}))
    assert client.find("LAUNCH", ["rtl-a-r01"], [])["rtl-a-r01"].key == "LAUNCH-2"


def test_items_under_an_epic():
    client, calls, _ = site((200, {"issues": [row(2)], "isLast": True}))
    assert client.issues_under("LAUNCH-1") == [
        j.Issue("10052", "LAUNCH-2", "S", "To Do", False, "2027-01-15", ("rtl-a-r01",), "LAUNCH-1")]
    assert sent(calls[0])["jql"].startswith("parent = LAUNCH-1")


def test_bulk_create_reads_the_errors_of_a_partial_success():
    error = {"status": 400, "failedElementNumber": 1, "elementErrors": {"errorMessages": [], "errors": {"duedate": "Bad"}}}
    client, _, _ = site((201, {"issues": [{"id": "1", "key": "LAUNCH-2"}], "errors": [error]}))
    assert client.create_many([{}, {}]) == ([j.Created("1", "LAUNCH-2")], ["duedate: Bad"])


def test_bulk_create_when_everything_fails():
    client, _, _ = site((400, {"issues": [], "errors": [{"failedElementNumber": 0, "elementErrors": {}}]}))
    assert client.create_many([{}]) == ([], ["Jira gave no reason"])
    client, _, _ = site((400, {"errorMessages": ["Broken request"]}))
    with pytest.raises(j.JiraError, match="Broken request"):
        client.create_many([{}])


def test_bulk_create_sends_fifty_at_a_time():
    client, calls, _ = site((201, {"issues": []}), (201, {"issues": []}))
    client.create_many([{}] * 51)
    assert [len(sent(call)["issueUpdates"]) for call in calls] == [50, 1]


def test_create_and_update():
    client, calls, _ = site((201, {"id": "10050", "key": "LAUNCH-1"}), (409, {}), (204, None))
    assert client.create({"summary": "x"}) == j.Created("10050", "LAUNCH-1")
    client.update("LAUNCH-1", {"summary": "y"})
    assert (calls[2].method, sent(calls[2])) == ("PUT", {"fields": {"summary": "y"}})


def test_a_comment_is_added_rewritten_or_written_again():
    body = j.document([j.paragraph("hi")])
    client, _, _ = site((201, {"id": "7"}))
    assert client.comment("LAUNCH-1", body) == "7"
    client, calls, _ = site((200, {"id": "7"}))
    assert client.comment("LAUNCH-1", body, "7") == "7"
    assert calls[0].url.params["notifyUsers"] == "false"
    client, calls, _ = site((404, {}), (201, {"id": "8"}))
    assert client.comment("LAUNCH-1", body, "7") == "8"
    assert [call.method for call in calls] == ["PUT", "POST"]


@pytest.mark.parametrize("names, used", [(["Relates", "Blocks"], "Blocks"), (["Relates"], "Relates")])
def test_a_question_blocks_its_requirement(names, used):
    client, calls, _ = site((200, {"issueLinkTypes": [{"name": name} for name in names]}), (201, None))
    assert client.link_blocks("LAUNCH-5", "LAUNCH-2") is True
    assert sent(calls[1]) == {
        "type": {"name": used}, "inwardIssue": {"key": "LAUNCH-5"}, "outwardIssue": {"key": "LAUNCH-2"}}


def test_no_link_when_the_site_has_no_link_type():
    client, _, _ = site((404, {}))
    assert client.link_blocks("LAUNCH-5", "LAUNCH-2") is False


def test_done_statuses_go_by_category_not_by_name():
    client, _, _ = site((200, [{"statuses": [{"id": "1", "name": "Done", "statusCategory": {"key": "new"}},
                                             {"id": "3", "name": "Shipped", "statusCategory": {"key": "done"}}]}]))
    assert client.done_statuses("LAUNCH") == {"3"}


def move(created, before, after, name="Eric"):
    return {"author": {"displayName": name}, "created": created,
            "items": [{"fieldId": "status", "from": before, "to": after}]}


def test_who_marked_an_item_done():
    first = {"issueChangeLogs": [
        {"issueId": "10", "changeHistories": [move(1800000000, "1", "3", "Early")]},
        {"issueId": "11", "changeHistories": [move("2027-01-15T10:00:00.000+0000", "1", "3"),
                                              move("2027-01-16T10:00:00.000+0000", "3", "1")]}], "nextPageToken": "n"}
    second = {"issueChangeLogs": [{"issueId": "10", "changeHistories": [
        move(1800000100, "3", "1"), move(1800000200000, "1", "3", "Late"), move(1800000300, "3", "4", "Other")]}]}
    client, calls, _ = site((200, first), (200, second))
    assert client.done_by(["10", "11"], {"3", "4"}) == {"10": ("Late", "2027-01-15T08:03:20+00:00")}
    assert sent(calls[1])["nextPageToken"] == "n"


def test_no_items_means_no_call():
    client, calls, _ = site()
    assert client.done_by([], {"3"}) == {}
    assert calls == []


def test_rich_text_skips_what_is_empty():
    built = j.document([
        j.paragraph(j.bold("Keep: "), "the\n email", ""), j.paragraph("", j.bold("")), j.quote(""), j.bullets([[""], [" "]]),
        j.quote("exact words"), j.bullets([["one"], [""]]), j.paragraph(j.link("Page 7", "https://example.com#page=7"))])
    assert built == {"type": "doc", "version": 1, "content": [
        {"type": "paragraph", "content": [
            {"type": "text", "text": "Keep: ", "marks": [{"type": "strong"}]}, {"type": "text", "text": "the email"}]},
        {"type": "blockquote", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "exact words"}]}]},
        {"type": "bulletList", "content": [
            {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "one"}]}]}]},
        {"type": "paragraph", "content": [{"type": "text", "text": "Page 7", "marks": [
            {"type": "link", "attrs": {"href": "https://example.com#page=7"}}]}]}]}


@pytest.mark.parametrize("pasted", [
    "example.atlassian.net", " https://example.atlassian.net/ ", "https://Example.atlassian.net/jira/software/projects",
])
def test_a_pasted_web_address_works_as_the_site(pasted):
    assert j.connect(pasted, "me", "x").site == "example.atlassian.net"


@pytest.mark.parametrize("pasted", [
    "", "example.com", "http://example.atlassian.net", "atlassian.net", "me@example.atlassian.net",
    "example.atlassian.net.other.org", "other.org?example.atlassian.net", "other.org#example.atlassian.net",
])
def test_another_address_never_gets_the_token(pasted):
    with pytest.raises(j.JiraError, match="name.atlassian.net"):
        j.connect(pasted, "me", "x")


def test_the_cloud_id_is_asked_for_without_the_token():
    calls = []

    def reply(request):
        calls.append(request)
        return httpx.Response(200, json={"cloudId": "1a2b"})

    client = j.connect("example.atlassian.net", "me", "x", cloud_id="old", transport=httpx.MockTransport(reply))
    assert client.cloud_id() == "1a2b"
    assert str(calls[0].url) == "https://example.atlassian.net/_edge/tenant_info"
    assert "authorization" not in calls[0].headers


def test_a_site_that_does_not_exist_is_a_plain_sentence():
    client = j.connect("example.atlassian.net", "me", "x",
                          transport=httpx.MockTransport(lambda request: httpx.Response(404, text="Not here")))
    with pytest.raises(j.JiraError, match="There is no Jira site at example.atlassian.net"):
        client.cloud_id()
