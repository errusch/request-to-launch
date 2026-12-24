// Every decision a reviewer can make, on the real page and a copy of a real deal.
import assert from "node:assert/strict";
import { test } from "node:test";

import { choice, isAt, open, post, press, questionsOf, reload, saved, shot, text, told, until, view } from "./deal.mjs";

const wrong = (page) => text(page, "#dock .wrong");
const focused = (page) => page.evaluate(() => document.activeElement.name || document.activeElement.textContent);
const copied = (page) => page.evaluate(() => navigator.clipboard.readText());

test("asking saves the question, moves on, and can be taken back", async (t) => {
  const page = await open(t);
  const [first, second] = questionsOf(await view());
  await press(page, "a");
  await told(page, "Waiting for");
  assert.deepEqual([saved().items[first.id].action, saved().items[first.id].by], ["ask", "Tester"]);
  await isAt(page, second.id);
  assert.match(await text(page, ".left"), /to decide, 1 waiting$/);
  await page.getByRole("button", { name: "Copy the question", exact: true }).click();
  await page.getByRole("button", { name: "Copied", exact: true }).waitFor();
  assert.equal(await text(page, "#said"), "Copied.");
  assert.equal(await copied(page), first.question);
  await shot(page, "1440-asked");
  await press(page, "u");
  await told(page, "Taken back.");
  await isAt(page, first.id);
  assert.deepEqual(saved().items, {});
});

test("an answer needs its words, who gave it and where it is written down", async (t) => {
  const page = await open(t);
  const [first, second] = questionsOf(await view());
  await press(page, "r");
  assert.equal(await focused(page), "text");
  await choice(page, "Save the answer").click();
  assert.equal(await wrong(page), "Write down the answer first.");
  assert.equal(await page.locator("[aria-invalid]").getAttribute("name"), "text");
  await page.fill('[name="text"]', "Support is included for all three years. a k u");
  assert.equal(await page.locator("[aria-invalid]").count(), 0, "the mark goes away as soon as somebody types");
  await choice(page, "Save the answer").click();
  assert.equal(await wrong(page), "Add who answered. A role is enough.");
  assert.equal(await focused(page), "by_role");
  await page.keyboard.type("Vendor project manager");
  await page.keyboard.press("Enter");
  assert.equal(await wrong(page), "Add where it is written down.");
  await page.keyboard.type("Email");
  assert.equal(await page.locator('[name="signed_on"]').isVisible(), false);
  await page.check('[name="changes_contract"]');
  assert.equal(await page.locator('[name="signed_on"]').isVisible(), true);
  await shot(page, "1440-answer-form");
  await choice(page, "Save the answer").click();
  await told(page, "Answered.");
  await isAt(page, second.id);
  const { answer } = saved().items[first.id];
  assert.deepEqual([answer.by_role, answer.where, answer.changes_contract, answer.signed_on], ["Vendor project manager", "Email", true, null]);
  await press(page, "ArrowLeft");
  await isAt(page, first.id);
  assert.match(await text(page, "#dock .note"), /Answered\.[^]*Vendor project manager[^]*Support is included for all three years/);
  await press(page, "o");
  await told(page, "Taken back.");
  assert.deepEqual(saved().items, {});
});

test("a question can be asked in other words, and its answer keeps them", async (t) => {
  const page = await open(t);
  const [first] = questionsOf(await view());
  await page.getByRole("button", { name: "Reword it" }).click();
  await page.fill('[name="question"]', "");
  await choice(page, "Ask it this way").click();
  assert.equal(await wrong(page), "Write the question first.");
  await page.fill('[name="question"]', "Is support really free in all three years?");
  await choice(page, "Ask it this way").click();
  await told(page, "Waiting for");
  await press(page, "ArrowLeft");
  await isAt(page, first.id);
  assert.match(await text(page, "#dock .note"), /Is support really free in all three years\?/);
  await press(page, "r");
  for (const [name, words] of [["text", "Yes, it is."], ["by_role", "Vendor project manager"], ["where", "Email"]]) await page.fill(`[name="${name}"]`, words);
  await choice(page, "Save the answer").click();
  await told(page, "Answered.");
  const kept = saved().items[first.id];
  assert.deepEqual([kept.action, kept.changes.question], ["answered", "Is support really free in all three years?"]);
});

test("settled, not a problem and left out all need a reason", async (t) => {
  const page = await open(t);
  const { rows, ...rest } = await view();
  const [first, second] = questionsOf(rest);
  for (const [key, button, word, id] of [["s", "Mark as settled", "Settled.", first.id], ["n", "Save", "Not a problem.", second.id], ["l", "Leave it out", "Left out.", rows[0].id]]) {
    await page.evaluate((to) => { location.hash = to; }, id);
    await isAt(page, id);
    await press(page, key);
    await choice(page, button).click();
    assert.equal(await wrong(page), "Add a short reason first.");
    await page.keyboard.press("Escape");
    assert.equal(await page.locator("#dock form").count(), 0);
    await press(page, key);
    await page.fill('[name="note"]', "Finance confirmed it.");
    await choice(page, button).click();
    await told(page, word);
    assert.equal(saved().items[id].note, "Finance confirmed it.");
  }
});

test("a form leaves the pages where they are and gives the focus back to its button", async (t) => {
  const page = await open(t);
  const top = () => page.evaluate(() => scrollY);
  await press(page, "r");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  assert.equal(await top(), 0);
  await page.keyboard.press("Escape");
  assert.match(await focused(page), /^Record the answer/);
  for (let i = 0; i < 4; i += 1) await page.keyboard.press("Tab");
  assert.equal(await top(), 0, "moving through the buttons does not move the page");
});

test("approval asks once when some lines have not been on the screen", async (t) => {
  const { rows } = await view();
  const row = rows.find((one) => one.lines.length > 2);
  const page = await open(t, { at: row.id });
  await press(page, "a");
  assert.match(await text(page, "#dock .note"), new RegExp(`^${row.lines.length - 1} lines have not been shown yet\\. Approve it anyway\\? Show line \\d+$`));
  assert.match(await focused(page), /Approve it anyway/);
  assert.deepEqual(saved().items, {});
  for (let i = 1; i < row.lines.length; i += 1) {
    await press(page, "j");
    assert.match(await text(page, ".linetext"), new RegExp(`^Line ${i + 1} of ${row.lines.length}`));
  }
  assert.equal(await page.locator(".linenav .dot.seen").count(), row.lines.length);
  await press(page, "a");
  await told(page, "Approved.");
  assert.equal(saved().items[row.id].action, "approve");
});

test("a requirement can lose a line, change its words and move to another stage", async (t) => {
  const { rows } = await view();
  const row = rows.find((one) => one.lines.length > 2 && one.ready_by !== "go_live");
  const page = await open(t, { at: row.id });
  await press(page, "c");
  const reason = page.getByLabel("Why leave those lines out?");
  assert.equal(await reason.isVisible(), false);
  await page.locator('[name="line"]').last().uncheck();
  assert.equal(await reason.isVisible(), true);
  await choice(page, "Save and approve").click();
  assert.equal(await wrong(page), "Add a short reason for the lines you leave out.");
  await reason.fill("The price is accepted.");
  await page.fill('[name="text"]', "");
  await choice(page, "Save and approve").click();
  assert.equal(await wrong(page), "The requirement and its test cannot be empty.");
  await page.fill('[name="text"]', "Confirm the yearly price");
  await page.selectOption('[name="ready_by"]', "go_live");
  await page.selectOption('[name="due_kind"]', "kickoff");
  await choice(page, "Save and approve").click();
  assert.equal(await wrong(page), "Write the number of days.");
  await page.fill('[name="due_value"]', "10");
  await page.getByLabel("Work on it starts").fill("2027-03-15");
  await shot(page, "1440-change-form");
  await choice(page, "Save and approve").click();
  await told(page, "Approved with changes.");
  const { changes, note } = saved().items[row.id];
  assert.deepEqual(Object.keys(changes).sort(), ["due", "ready_by", "start", "text", "without"]);
  assert.deepEqual([changes.due, note], [{ kind: "from_event", event: "kickoff", days: 10 }, "The price is accepted."]);
  await page.evaluate((to) => { location.hash = to; }, row.id);
  await isAt(page, row.id);
  assert.equal(await text(page, "h1"), "Confirm the yearly price");
  assert.match(await text(page, ".facts"), /Work on it starts\s*Mar 15, 2027\./);
  assert.equal(await page.locator(".linenav .dot").count(), row.lines.length - 1);
});

test("saving a change with nothing changed is a plain approval", async (t) => {
  const { rows } = await view();
  const page = await open(t, { at: rows[0].id });
  await press(page, "c");
  await choice(page, "Save and approve").click();
  await told(page, "Approved.");
  assert.equal(saved().items[rows[0].id].action, "approve");
});

test("the clean ones are approved together from the list, and taken back together", async (t) => {
  const page = await open(t);
  const clean = (await view()).rows.filter((row) => row.clean);
  const many = page.locator("#index").getByRole("button", { name: /^Approve \d/ });
  await press(page, "/");
  if (!(await many.count())) return t.skip("No stage of this deal has two clean requirements");
  const count = Number((await many.first().innerText()).match(/\d+/)[0]);
  await many.first().click();
  await page.locator("#index .news").getByRole("button", { name: "Approve anyway" }).click();
  await page.waitForFunction((n) => document.querySelectorAll("#index .row .state").length === n, count);
  assert.ok(Object.keys(saved().items).every((id) => clean.some((row) => row.id === id)));
  await page.getByRole("button", { name: "Close", exact: true }).click();
  await press(page, "u");
  await told(page, "Taken back.");
  assert.deepEqual(saved().items, {});
});

test("after the last question comes a pause, and after the last requirement the end", async (t) => {
  const page = await open(t);
  const all = await view();
  const questions = questionsOf(all);
  const [last, others] = [questions.at(-1), questions.slice(0, -1)];
  for (const { id } of others) await post("decide", { id, action: "ask" });
  await reload(page, "");
  await isAt(page, last.id);
  await press(page, "a");
  await isAt(page, "next");
  assert.equal(await text(page, "h1"), `Questions done, ${all.rows.length} requirements next`);
  assert.equal(await page.locator("#dock").isVisible(), false);
  await shot(page, "1440-pause");
  const people = [...new Set(questions.map((p) => p.ask))];
  assert.equal(await page.locator(".awaited section").count(), people.length);
  for (const [i, who] of people.entries()) {
    const asked = questions.filter((p) => p.ask === who);
    await page.locator(".awaited .btn").nth(i).click();
    await page.waitForFunction((n) => document.querySelectorAll(".awaited .btn")[n].textContent === "Copied", i);
    for (const { question } of asked) assert.ok((await copied(page)).includes(question), `the message to ${who} leaves out: ${question}`);
    assert.doesNotMatch(await copied(page), /—|undefined|null/);
  }
  await press(page, "a");
  await isAt(page, all.rows[0].id);

  await post("decide", { ids: all.rows.slice(1).map((row) => row.id), action: "approve" });
  await reload(page);
  await isAt(page, all.rows[0].id);
  await press(page, "l");
  await page.fill('[name="note"]', "The customer withdrew it.");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await isAt(page, "end");
  assert.equal(await text(page, "h1"), "Every decision is made");
  assert.match(await text(page, ".lead"), new RegExp(`^${all.rows.length - 1} requirements go into the launch plan, 1 is left out\\. ${questions.length} answers are still to come\\.`));
  await page.locator(".command .btn").click();
  await page.locator(".command .btn", { hasText: "Copied" }).waitFor();
  assert.match(await copied(page), / send \S/);
  await shot(page, "1440-end");
  await reload(page);
  await isAt(page, "end");
  await press(page, "/");
  assert.equal(await text(page, "#index-title"), `All decided, ${questions.length} answers to come`);
});

test("plan dates give the requirements dates, and a wrong order is called out", async (t) => {
  const page = await open(t);
  await page.getByRole("button", { name: "Plan dates" }).first().click();
  // Typed at full speed. The browser reports a date after every digit of the year.
  const type = (name, digits) => page.locator(`#small [name="${name}"]`).pressSequentially(digits);
  for (const [name, digits] of [["kickoff", "02012027"], ["work_start", "02082027"], ["testing", "04052027"], ["go_live", "05032027"]]) await type(name, digits);
  await until(({ events: now }) => [now.kickoff, now.work_start, now.testing, now.go_live].join() === "2027-02-01,2027-02-08,2027-04-05,2027-05-03");
  assert.deepEqual((await view()).rows.filter((row) => !row.due.date).map((row) => row.id), [], "every requirement has a date now");
  await shot(page, "1440-dates");
  await type("testing", "01152027");
  await until(({ events: now }) => now.testing === "2027-01-15");
  await page.locator("#small .wrong", { hasText: "Testing starts on January 15, before work starts on February 8." }).waitFor();
  await page.keyboard.press("Escape");
  await press(page, "/");
  assert.match(await text(page, "#index"), /by May 3/);
});

test("letters typed into a field never decide anything, and the keys can be switched off", async (t) => {
  const page = await open(t);
  await page.getByRole("button", { name: "Reword it" }).click();
  await page.locator('[name="question"]').press("End");
  await page.keyboard.type("a s n r u o l c");
  await page.keyboard.press("Escape");
  assert.deepEqual(saved().items, {});
  await page.getByRole("button", { name: "Keys" }).first().click();
  await page.getByLabel("Use single keys on this page").uncheck();
  await page.keyboard.press("Escape");
  await press(page, "a");
  await reload(page);
  await press(page, "a");
  await page.waitForTimeout(300);
  assert.deepEqual(saved().items, {});
  assert.equal(await page.locator("#dock kbd").first().isVisible(), false);
});

test("a decision that cannot be saved says why and keeps what was typed", async (t) => {
  const page = await open(t, { expected: /Failed to load resource/ });
  const [first] = questionsOf(await view());
  await press(page, "s");
  await page.fill('[name="note"]', "Finance confirmed it.");
  await page.route("**/api/decide", (route) => route.abort());
  await choice(page, "Mark as settled").click();
  await page.locator(".slot.trouble", { hasText: "Launch has stopped on this computer, so nothing was saved." }).waitFor();
  assert.equal(await page.inputValue('[name="note"]'), "Finance confirmed it.");
  await shot(page, "1440-trouble");
  await page.unroute("**/api/decide");
  await page.evaluate(() => new Promise((done) => { requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(done))); }));
  await choice(page, "Mark as settled").click();
  await told(page, "Settled.");
  assert.equal(saved().items[first.id].note, "Finance confirmed it.");
});

test("a double click decides one item only", async (t) => {
  const page = await open(t);
  await page.locator("#dock .btn.main").dblclick();
  await told(page, "Waiting for");
  await page.waitForTimeout(300);
  assert.equal(Object.keys(saved().items).length, 1);
});

test("the browser's own back button goes to the item before", async (t) => {
  const page = await open(t);
  const [first, second] = questionsOf(await view());
  await press(page, "ArrowRight");
  await isAt(page, second.id);
  await page.goBack();
  await isAt(page, first.id);
  assert.equal(await text(page, "h1"), first.title);
});
