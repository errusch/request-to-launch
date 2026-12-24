// A launch that is over: every question has its answer and every requirement the day its test passed.
import assert from "node:assert/strict";
import { test } from "node:test";

import { go } from "./behavior-tools.mjs";
import { choice, open, press, shot, text, told, view } from "./deal.mjs";

const DAY = /^[A-Z][a-z]+ \d{1,2}, \d{4}$/;
const clean = (words) => words.replace(/\s+/g, " ");

test("a finished launch opens on its first question, with the answer and how it ended", async (t) => {
  const page = await open(t, { finished: true });
  const { problems, rows, record } = await view();
  assert.equal(await text(page, "h1"), problems[0].title);
  const said = clean(await text(page, "#slot"));
  assert.match(said, new RegExp(`${problems.filter(({ level }) => level !== "note").length} questions answered and ${rows.length} requirements passed\\. Live since ${record.live}\\.`));
  assert.equal(clean(await page.locator("#slot p").nth(1).innerText()), record.about);
  assert.equal(await text(page, "#bar .left"), `All ${rows.length} passed`);
  assert.match(await text(page, "#dock"), /^Answered\./);
  assert.equal(await page.getByRole("link", { name: "Weekly status" }).count(), 1);
  assert.equal(await page.getByRole("button", { name: "Start from the beginning" }).count(), 0, "only a copy on the web can do that");
  await shot(page, "finished-first");
  await go(page, problems[1].id);
  assert.match(clean(await text(page, "#slot")), new RegExp(`^Question 2 of \\d+ · ${record.label}$`));
});

test("every item of a finished launch says where its dates and answers come from, on one line on a phone", async (t) => {
  const page = await open(t, { finished: true, width: 375, height: 812 });
  const { problems, rows, record } = await view();
  for (const { id } of [problems[1], problems.at(-1), rows[0], rows.at(-1)]) {
    await go(page, id);
    const said = page.locator("#slot p");
    assert.ok(clean(await said.innerText()).endsWith(` · ${record.label}`), id);
    const lines = await said.evaluate((node) => node.scrollHeight / parseFloat(getComputedStyle(node).lineHeight));
    assert.ok(lines < 1.5, `${id} takes ${lines} lines`);
  }
});

test("a requirement that passed says when, and nothing on it is late", async (t) => {
  const page = await open(t, { finished: true });
  const { rows } = await view();
  assert.ok(rows.every(({ passed }) => DAY.test(passed)));
  const row = rows.find(({ stops }) => Object.values(stops).every((pages) => pages.length));
  await go(page, row.id);
  assert.match(clean(await text(page, ".path")), new RegExp(`test passed.*The test passed on ${row.passed}\\.`));
  assert.equal(await page.locator(".path .dot.passed").count(), 1);
  assert.equal(await page.locator(".facts .red").count(), 0);
  const dock = clean(await text(page, "#dock"));
  assert.ok(dock.startsWith(`Passed on ${row.passed}. Approved on `), dock);
  assert.match(dock, /Changed here: who delivers it, .*the due date/);
  await shot(page, "finished-requirement");
});

test("the list says what passed and when", async (t) => {
  const page = await open(t, { finished: true });
  const { rows } = await view();
  await press(page, "/");
  assert.equal(await text(page, "#index-title"), `All ${rows.length} passed`);
  const said = clean(await text(page, "#index .index > div:last-of-type"));
  assert.equal(said.match(/Passed on [A-Z][a-z]+ \d{1,2}, \d{4}\./g).length, rows.length);
  assert.doesNotMatch(said, /has passed|to decide|all decided/);
  await shot(page, "finished-list");
});

test("the full list says where the record comes from, and only once the launch is finished", async (t) => {
  const page = await open(t, { finished: true });
  const { rows, record } = await view();
  await press(page, "/");
  assert.equal(await page.locator("#index .record").innerText(), record.about);
  await shot(page, "finished-list-source");
  await page.locator("#index").getByRole("button", { name: "Close" }).click();
  await page.waitForFunction(() => !history.state?.isWindow); // closing a window takes one step back
  await go(page, rows.at(-1).id);
  await choice(page, "Open it again").click();
  await told(page, "Taken back");
  await press(page, "/");
  await page.locator("#index-title").waitFor();
  assert.equal(await page.locator("#index .record").count(), 0);
});

test("the last screen of a finished launch leaves nothing to do", async (t) => {
  const page = await open(t, { finished: true, at: "end" });
  const { rows, record } = await view();
  assert.equal(await text(page, "h1"), `Live since ${record.live}`);
  const said = clean(await text(page, "#main"));
  assert.match(said, new RegExp(`All ${rows.length} requirements passed their tests\\.`));
  assert.ok(said.includes(record.about));
  assert.doesNotMatch(said, /terminal|plan date/i);
  assert.equal(await page.locator('#main a[href="status.html"]').count(), 1);
  await shot(page, "finished-end");
});

test("a requirement that is opened again has not passed until its decision is back", async (t) => {
  const page = await open(t, { finished: true });
  const { rows } = await view();
  const { id, passed } = rows.at(-1);
  await go(page, id);
  await choice(page, "Open it again").click();
  await told(page, "Taken back");
  assert.match(clean(await text(page, ".path")), /not run yet/);
  assert.equal(await text(page, "#bar .left"), "1 to decide");
  await page.locator("#slot").getByRole("button", { name: "Undo" }).click();
  await page.locator(".path", { hasText: `The test passed on ${passed}.` }).waitFor();
  assert.equal(await text(page, "#bar .left"), `All ${rows.length} passed`);
});

test("on a phone the title of the first question is still on the first screen", async (t) => {
  const page = await open(t, { finished: true, width: 390, height: 844 });
  const { bottom, height } = await page.locator("h1").evaluate((node) => ({ bottom: node.getBoundingClientRect().bottom, height: innerHeight }));
  const dock = await page.locator("#dock").evaluate((node) => node.getBoundingClientRect().top);
  assert.ok(bottom < Math.min(height, dock), `${bottom} is below ${Math.min(height, dock)}`);
  await shot(page, "finished-phone");
});
