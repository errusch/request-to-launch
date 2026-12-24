// What the page does with words and decisions: typed words stay and nothing is approved by accident.
import assert from "node:assert/strict";
import { test } from "node:test";

import { frames, focused, inSight, go, longest, ANSWER, stopSaving } from "./behavior-tools.mjs";
import { choice, open, post, press, questionsOf, reload, saved, shot, text, told, until, view } from "./deal.mjs";

// 1. Typed words stay

test("typed words stay through a new width, a plan date, another line and a visit elsewhere", async (t) => {
  const all = await view();
  const row = longest(all);
  const page = await open(t, { at: row.id });
  await press(page, "c");
  await page.fill('[name="test"]', "Passes when the city clerk has checked every name.");
  await page.fill('[name="accepted_by"]', "City clerk");
  const kept = async (when) => assert.deepEqual([await page.inputValue('[name="test"]'), await page.inputValue('[name="accepted_by"]')],
    ["Passes when the city clerk has checked every name.", "City clerk"], when);
  await page.setViewportSize({ width: 640, height: 900 });
  await frames(page);
  await kept("a narrow window");
  await page.setViewportSize({ width: 1440, height: 900 });
  await frames(page);
  await kept("a wide window");
  await page.getByRole("button", { name: "Plan dates" }).first().click();
  await page.fill('#small [name="kickoff"]', "2027-02-01");
  await until(({ events }) => events.kickoff === "2027-02-01");
  await page.keyboard.press("Escape");
  await kept("a plan date");
  await page.getByRole("button", { name: /^Next line/ }).click();
  await kept("the next line");
  await go(page, questionsOf(all)[0].id);
  await go(page, row.id);
  await kept("a visit to a question");
  await choice(page, "Save and approve").click();
  await shot(page, "saved");
  await told(page, "Approved with changes.");
  assert.deepEqual([saved().items[row.id].changes.test, saved().items[row.id].changes.accepted_by], ["Passes when the city clerk has checked every name.", "City clerk"]);
});

test("Cancel and Escape keep typed words for the next time, and Start over clears them", async (t) => {
  const page = await open(t);
  await press(page, "r");
  await page.fill('[name="text"]', "Half an ans");
  await page.keyboard.press("Escape");
  assert.equal(await page.locator("#dock form").count(), 0);
  assert.match(await text(page, "#dock .note"), /What you typed is kept/);
  await press(page, "r");
  assert.equal(await page.inputValue('[name="text"]'), "Half an ans");
  await choice(page, "Cancel").click();
  await choice(page, "Keep writing").click();
  assert.equal(await page.inputValue('[name="text"]'), "Half an ans");
  await choice(page, "Start over").click();
  assert.equal(await page.inputValue('[name="text"]'), "");
  await page.keyboard.press("Escape");
  assert.doesNotMatch(await text(page, "#dock .note"), /What you typed is kept/);
});

// 2. Nothing is approved by accident

test("a second A, Enter, a held key or a double click never approves", async (t) => {
  const row = longest(await view());
  for (const [width, height] of [[1440, 900], [720, 450], [375, 812]]) {
    const page = await open(t, { width, height, at: row.id });
    await press(page, "a");
    assert.equal(await inSight(page, "#dock .note"), true, `the warning is on the screen at ${width}`);
    assert.match(await focused(page), /have not been shown yet/);
    for (const key of ["a", "Enter", "a", "Space"]) await press(page, key);
    await page.waitForTimeout(150);
    assert.deepEqual(saved().items, {}, `nothing is approved at ${width}`);
    await choice(page, "Not yet").click();
    assert.equal(await choice(page, "Approve anyway").count(), 0);
    await choice(page, /^Approve/).focus();
    await page.keyboard.down("Enter");
    for (let i = 0; i < 4; i += 1) { await page.keyboard.down("Enter"); await frames(page); }
    await page.keyboard.up("Enter");
    assert.deepEqual(saved().items, {}, `a held Enter approves nothing at ${width}`);
    await page.keyboard.press("Escape");
    assert.equal(await choice(page, "Approve anyway").count(), 0, "Escape means no");
    await press(page, "a");
    await choice(page, "Approve anyway").click();
    await told(page, "Approved.");
  }
});

test("a double click on Change only opens the form", async (t) => {
  const page = await open(t, { width: 1100, height: 1000, at: longest(await view()).id });
  const box = await choice(page, /^Change/).boundingBox();
  await page.mouse.dblclick(box.x + box.width / 4, box.y + box.height / 2, { delay: 30 });
  await page.waitForTimeout(300);
  assert.deepEqual(saved().items, {});
  assert.equal(await page.locator("#dock form").count(), 1);
});

test("Enter in a box of the change form does not approve", async (t) => {
  const page = await open(t, { at: longest(await view()).id });
  await press(page, "c");
  for (const name of ["owner", "ready_by", "due_kind", "owner_role", "accepted_by"]) {
    await page.locator(`[name="${name}"]`).focus();
    await page.keyboard.press("Enter");
    await page.keyboard.press("Escape").catch(() => {});
    if (!(await page.locator("#dock form").count())) await press(page, "c");
  }
  await page.waitForTimeout(200);
  assert.deepEqual(saved().items, {});
});

test("a form that opens is on the screen in a low window", async (t) => {
  const { rows } = await view();
  const page = await open(t, { width: 720, height: 450, at: rows[0].id });
  for (const key of ["c", "l"]) {
    await press(page, key);
    assert.equal(await inSight(page, "#dock form h2"), true);
    assert.equal(await page.evaluate(() => document.activeElement.closest("#dock form") !== null), true);
    await page.keyboard.press("Escape");
  }
});

// 3. A decision can be changed

test("the day an amendment was signed can be added to a saved answer", async (t) => {
  const page = await open(t);
  const [first] = questionsOf(await view());
  await post("decide", { id: first.id, action: "answered", answer: ANSWER });
  await reload(page, first.id);
  assert.match(await text(page, "#dock .note"), /signed amendment/);
  assert.match(await text(page, "#dock .note"), /throws this answer away/);
  await choice(page, /^Change the answer/).click();
  assert.deepEqual([await page.inputValue('[name="text"]'), await page.inputValue('[name="where"]')], [ANSWER.text, ANSWER.where]);
  await page.fill('[name="signed_on"]', "2026-12-22");
  await choice(page, "Save the answer").click();
  await told(page, "Answered.");
  assert.deepEqual(saved().items[first.id].answer, { ...ANSWER, signed_on: "2026-12-22" });
});

test("opening a decision again can be undone, and the form still knows the words", async (t) => {
  const page = await open(t);
  const [first] = questionsOf(await view());
  await post("decide", { id: first.id, action: "answered", answer: ANSWER, made_at: "2026-12-20T09:00:00-06:00" });
  await reload(page, first.id);
  await press(page, "o");
  await told(page, "Taken back.");
  assert.deepEqual(saved().items, {});
  await press(page, "u");
  await page.locator("#dock .note", { hasText: "Answered." }).waitFor();
  assert.deepEqual([saved().items[first.id].answer, saved().items[first.id].at], [ANSWER, "2026-12-20T09:00:00-06:00"]);
  await frames(page);
  await press(page, "o");
  await choice(page, /^Record the answer/).waitFor();
  await press(page, "r");
  assert.equal(await page.inputValue('[name="text"]'), ANSWER.text);
});

test("a change on top of a change keeps the earlier one", async (t) => {
  const page = await open(t);
  const row = longest(await view());
  const changes = { test: "Passes when the clerk agrees.", due: { kind: "from_event", event: "kickoff", days: 10 }, without: [row.lines[0].id] };
  await post("decide", { id: row.id, action: "change", changes, note: "Not bought." });
  await reload(page, row.id);
  assert.match(await text(page, "#dock .note"), /launch test/);
  await press(page, "c");
  assert.deepEqual([await page.inputValue('[name="due_kind"]'), await page.inputValue('[name="due_value"]')], ["kickoff", "10"]);
  await page.fill('[name="accepted_by"]', "City clerk");
  await choice(page, "Save and approve").click();
  await told(page, "Approved with changes.");
  assert.deepEqual(saved().items[row.id].changes, { ...changes, accepted_by: "City clerk" });
  assert.equal(saved().items[row.id].note, "Not bought.");
});

// 4 and 6. Values and messages

test("a value that cannot be right is refused right under its box", async (t) => {
  const row = longest(await view());
  for (const width of [1440, 375]) {
    const page = await open(t, { width, height: 812, at: row.id });
    await press(page, "c");
    const refused = async (name, said) => {
      await choice(page, "Save and approve").click();
      assert.match(await text(page, "#dock .wrong"), said);
      assert.equal(await inSight(page, "#dock .wrong"), true, `${name} at ${width} has its message on the screen`);
      const gap = await page.evaluate((one) => {
        const [box, wrong] = [document.querySelector(`#dock [name="${one}"]`).closest(".field, fieldset"), document.querySelector("#dock .wrong")];
        return box.contains(wrong);
      }, name);
      assert.equal(gap, true, `the message belongs to ${name}`);
      const foot = await page.evaluate(() => { const [a, b] = ["#dock .wrong", "#dock .foot"].map((one) => document.querySelector(one).getBoundingClientRect()); return a.bottom <= b.top + 1; });
      assert.equal(foot, true, `nothing covers the message on ${name} at ${width}`);
    };
    const before = await page.inputValue('[name="evidence"]');
    await page.fill('[name="evidence"]', "");
    await refused("evidence", /proof/);
    await page.fill('[name="evidence"]', before);
    await page.selectOption('[name="due_kind"]', "kickoff");
    await page.fill('[name="due_value"]', "3012027");
    await refused("due_value", /too many days/);
    await page.fill('[name="due_value"]', "10");
    for (const box of await page.locator('[name="line"]').all()) await box.uncheck();
    await page.getByLabel("Why leave those lines out?").fill("Not bought.");
    await refused("line", /That is every line/);
    await page.locator('[name="line"]').last().check();
    assert.equal(await page.locator("#dock .wrong").isVisible(), false);
    assert.deepEqual(saved().items, {});
  }
});

test("a failed save says so next to the buttons at every size, and the message goes when saving works", async (t) => {
  const [first] = questionsOf(await view());
  for (const [width, height] of [[1440, 900], [375, 635], [320, 568], [812, 375], [720, 450]]) {
    const page = await open(t, { width, height, expected: /Failed to load resource/ });
    await stopSaving(page);
    await choice(page, /^Ask/).click();
    await page.locator("#dock .trouble", { hasText: "nothing was saved" }).waitFor();
    assert.equal(await inSight(page, "#dock .trouble"), true, `at ${width} by ${height}`);
    await press(page, "s");
    await page.fill('[name="note"]', "Finance confirmed it.");
    await choice(page, "Mark as settled").click();
    await page.locator("#dock .trouble").waitFor();
    assert.equal(await inSight(page, "#dock .trouble"), true, `in the form at ${width} by ${height}`);
    assert.equal(await page.locator("#dock .trouble p").evaluate((one) => one.scrollHeight <= one.clientHeight + 1), true, "all of it can be read");
    await shot(page, `${width}-trouble-form`);
    await page.unroute("**/api/{decide,event,undo}");
    await frames(page);
    await choice(page, "Mark as settled").click();
    await told(page, "Settled.");
    assert.equal(await page.locator(".trouble").count(), 0);
    assert.equal(saved().items[first.id].note, "Finance confirmed it.");
  }
});

test("a plan date that was not saved does not look saved", async (t) => {
  const page = await open(t, { expected: /Failed to load resource/ });
  await page.getByRole("button", { name: "Plan dates" }).first().click();
  await stopSaving(page);
  await page.fill('#small [name="kickoff"]', "2027-02-01");
  await page.locator("#small .trouble", { hasText: "nothing was saved" }).waitFor();
  await page.waitForFunction(() => document.querySelector('#small [name="kickoff"]').value === "");
  await page.unroute("**/api/{decide,event,undo}");
  await page.fill('#small [name="go_live"]', "2027-06-01");
  await until(({ events }) => events.go_live === "2027-06-01");
  await page.waitForFunction(() => !document.querySelector(".trouble"));
  assert.deepEqual(saved().events, { go_live: "2027-06-01" });
});

// 5. An older page

test("an older page does not replace newer decisions, and can load them", async (t) => {
  const [first] = questionsOf(await view());
  const page = await open(t, { expected: /409/ });
  await press(page, "s");
  await page.fill('[name="note"]', "My reason.");
  await post("decide", { id: first.id, action: "answered", answer: ANSWER });
  await choice(page, "Mark as settled").click();
  await page.locator("#dock .trouble", { hasText: "another window" }).waitFor();
  assert.equal(saved().items[first.id].action, "answered");
  await choice(page, "Load the decisions").click();
  await page.locator("#dock .note", { hasText: "Answered." }).waitFor();
  assert.match(await text(page, "#dock .note"), /What you typed is kept/);
  assert.equal(await page.locator(".trouble").count(), 0);
  await go(page, questionsOf(await view())[1].id);
  await press(page, "a");
  await told(page, "Waiting for");
});
