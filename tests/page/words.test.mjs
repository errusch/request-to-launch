// What the page says: names, counts, waiting signatures, dates and the search, on the real page and a copy of a real deal.
import assert from "node:assert/strict";
import { test } from "node:test";

import { openWith } from "./behavior-tools.mjs";
import { isAt, open, post, press, questionsOf, reload, saved, shot, text, view } from "./deal.mjs";

const ANSWER = { text: "It is included.", by_role: "Vendor project manager", date: "2026-12-20", where: "Email", changes_contract: true, signed_on: null };
const linesIn = (row, trail) => row.lines.filter((line) => line.trail === trail && !line.origin).length;
const shown = (page) => page.locator("#index .row:visible .name").allInnerTexts();
const smallest = (page, selector) => page.evaluate((wanted) => Math.min(...[...document.querySelectorAll(wanted)].filter((node) => node.getClientRects().length).map((node) => {
  const svg = node.closest("svg");
  return parseFloat(getComputedStyle(node).fontSize) * (svg ? svg.getBoundingClientRect().width / svg.viewBox.baseVal.width : 1);
})), selector);

test("the first screen says who buys from whom, for how much and what is signed, at every width", async (t) => {
  const { deal } = await view();
  for (const [width, height] of [[320, 700], [375, 812], [768, 1024], [1024, 768], [1280, 800], [1440, 900]]) {
    const page = await open(t, { width, height });
    const about = page.locator(".about");
    assert.equal(await about.innerText(), deal.about);
    assert.equal(await about.evaluate((node) => {
      const [box, room] = [node, node.closest(".slot")].map((one) => one.getBoundingClientRect());
      const title = document.querySelector(".kicker").getBoundingClientRect();
      return box.top >= 0 && box.bottom <= room.bottom + 1 && box.right <= innerWidth && box.bottom <= title.top + 1;
    }), true, `all of it can be read at ${width}`);
    await shot(page, `${width}-first`);
  }
});

test("a requirement is called what its lines are", async (t) => {
  const { rows } = await view();
  const newer = rows.find((row) => row.trail === "kept" && linesIn(row, "new_in_contract") > row.lines.length / 2);
  if (newer) {
    const page = await open(t, { at: newer.id });
    assert.match(await text(page, ".kicker"), new RegExp(`${linesIn(newer, "new_in_contract")}( of ${newer.lines.length} lines)? are new in the contract`));
  }
  for (const row of rows) {
    if (row.result === "Same in all documents") assert.ok(row.lines.every((line) => line.trail === "kept"), row.id);
    if (row.clean) assert.ok(!row.problems.length && row.lines.every((line) => line.trail === "kept"), row.id);
  }
});

test("a line found only in the contract speaks of the pages read", async (t) => {
  const { rows } = await view();
  const row = rows.find((one) => one.lines.every((line) => line.trail === "new_in_contract"));
  if (!row) return t.skip("No requirement of this deal stands only in the contract");
  const page = await open(t, { at: row.id });
  assert.equal(await text(page, ".absent p"), "Only the contract says this.");
  assert.doesNotMatch(await text(page, "main"), /nobody asked/i);
});

test("a line from an older document inside the contract names that document", async (t) => {
  const { rows } = await view();
  const id = rows.find((one) => one.lines.every((line) => line.trail === "new_in_contract"))?.id;
  if (!id) return t.skip("No requirement of this deal stands only in the contract");
  const change = (all) => ({ ...all, rows: all.rows.map((row) => (row.id === id ? { ...row, lines: row.lines.map((line) => ({ ...line, origin: "The customer's question list" })) } : row)) });
  const page = await openWith(t, change, { at: id });
  assert.equal(await page.locator(".absent .quiet").innerText(), "It comes from the customer's question list, which is now part of the contract.");
});

test("a smaller question shows its words and can be copied, on the requirement and in the list", async (t) => {
  const { rows, problems } = await view();
  const note = problems.find((p) => p.level === "note" && p.rows.length);
  if (!note) return t.skip("This deal has no smaller question");
  const page = await open(t, { at: rows.find((row) => row.problems.includes(note.id)).id });
  const item = page.locator(".notes > li", { hasText: note.title });
  assert.ok((await item.innerText()).includes(note.question));
  await item.getByRole("button", { name: "Copy the question" }).click();
  await item.getByRole("button", { name: "Copied" }).waitFor();
  assert.equal(await page.evaluate(() => navigator.clipboard.readText()), note.question);
  await press(page, "/");
  const all = problems.filter((p) => p.level === "note").length;
  const group = page.getByRole("region", { name: "Smaller questions" });
  assert.match(await group.innerText(), new RegExp(`^${all} smaller questions?\\s+No work waits for them`));
  await group.locator("summary", { hasText: note.title }).click();
  assert.equal(await group.getByText(note.question).isVisible(), true);
  await page.fill("#find", note.title);
  assert.match(await group.innerText(), /^1 smaller question\s/);
});

test("an answer without its signature is named wherever the work is listed", async (t) => {
  const { rows, ...rest } = await view();
  const question = questionsOf(rest).find((p) => p.rows.some((id) => rows.find((row) => row.id === id).open.length === 1));
  const row = rows.find((one) => question.rows.includes(one.id) && one.open.length === 1);
  await open(t);
  await post("decide", { id: question.id, action: "answered", answer: ANSWER });
  await post("decide", { id: row.id, action: "approve" });
  const page = await open(t, { keep: true, at: row.id });
  assert.match(await text(page, ".title"), /It waits for a signed amendment, because an answer below changes the contract\./);
  assert.match(await text(page, ".left"), /to decide, 1 waiting$/);
  await press(page, "/");
  for (const name of [question.title, row.text]) {
    assert.match(await page.locator("#index .row", { hasText: name }).first().innerText(), /It waits for a signed amendment\./, name);
  }
  assert.equal(await page.locator(".tick.made").count(), 0, "green is for what is finished");
  await page.keyboard.press("Escape");
  await reload(page, question.id);
  await isAt(page, question.id);
  assert.match(await text(page, ".title .facts"), /waits? for this/);
  assert.equal(await page.locator(".tick.here.waits").count(), 1);
});

test("a question closed after the approval asks for a second look", async (t) => {
  const { rows, ...rest } = await view();
  const row = rows.find((one) => one.open.length === 1);
  await open(t);
  await post("decide", { id: row.id, action: "approve" });
  await post("decide", { id: row.open[0], action: "settled", note: "Finance confirmed it." });
  const page = await open(t, { keep: true, at: row.id });
  const { title } = questionsOf(rest).find((p) => p.id === row.open[0]);
  assert.ok((await text(page, ".title")).includes(`This was closed after you approved the requirement: ${title}. Read the launch test again.`));
});

test("an approval says that a question on it was closed, also while it waits for another answer", async (t) => {
  const { rows } = await view();
  const row = rows.find((one) => one.open.length > 1);
  await open(t);
  await post("decide", { id: row.id, action: "approve" });
  await post("decide", { id: row.open[0], action: "settled", note: "Finance confirmed it." });
  const page = await open(t, { keep: true, at: row.id });
  assert.match(await text(page, "#dock .note"), /^Approved\. It waits for \d answers?\. A question on it was closed after that\./);
});

test("counts leave out what a person left out, and its words stay on the page", async (t) => {
  const { rows, problems } = await view();
  const row = rows.find((one) => one.lines.length > 2 && one.problems.length === 0);
  const asked = questionsOf({ problems }).find((p) => p.rows.length > 1);
  await open(t);
  await post("decide", { id: row.id, action: "change", note: "Not bought.", changes: { without: row.lines.slice(0, 2).map((line) => line.id), accepted_by: null } });
  await post("decide", { id: asked.rows[0], action: "leave_out", note: "Withdrawn." });
  const page = await open(t, { keep: true, at: row.id });
  const out = page.locator(".more", { hasText: "2 lines left out" });
  assert.ok((await out.innerText()).includes(row.lines[0].text));
  if (row.accepted_by) assert.match(await text(page, "dl.facts"), /Who signs off\s+Nobody yet/);
  await reload(page, asked.id);
  await isAt(page, asked.id);
  assert.match(await text(page, ".title .facts"), new RegExp(`^${asked.rows.length - 1} requirement`));
});

test("dates that run backwards stay on the page, and a day that has passed is said", async (t) => {
  await open(t);
  await post("event", { event: "kickoff", date: "2025-03-03" });
  await post("event", { event: "go_live", date: "2025-02-03" });
  const { problems } = await view();
  const [first, second] = questionsOf({ problems });
  const page = await open(t, { keep: true, at: second.id });
  assert.match(await text(page, ".slot"), /Check the plan dates\. Go-live is on February 3, before kickoff on March 3\./);
  assert.match(await text(page, ".title .facts"), /Answer needed by Mar 3, 2025\. That day has passed\./);
  await page.locator(".slot").getByRole("button", { name: "Plan dates" }).click();
  assert.match(await text(page, "#small .wrong"), /The date for kickoff, March 3, 2025, has passed\./);
  const { messages } = await post("decide", { id: first.id, action: "ask" });
  assert.doesNotMatch(Object.values(messages).join(), /Please answer by/);
});

test("a search shows only matches, and its counts and buttons speak of them", async (t) => {
  const { rows } = await view();
  const stage = rows.filter((row) => row.ready_by === rows[0].ready_by).slice(0, 3);
  const change = (all) => ({ ...all, rows: all.rows.map((row) => ({ ...row, clean: stage.some((one) => one.id === row.id) })) });
  const page = await openWith(t, change);
  await press(page, "/");
  const many = page.getByRole("button", { name: /^Approve \d+ without questions or changes, \d+ lines in all$/ });
  const lines = stage.reduce((sum, row) => sum + row.lines.length, 0);
  assert.equal(await many.innerText(), `Approve 3 without questions or changes, ${lines} lines in all`);
  await page.fill("#find", stage[0].text.toLowerCase());
  assert.deepEqual(await shown(page), [stage[0].text]);
  assert.equal(await many.count(), 0, "one match is not approved in bulk");
  assert.equal(await page.locator("#index .read, #index .copies").evaluateAll((all) => all.some((node) => node.offsetParent)), false);
  assert.equal(await text(page, "#index [role=status]"), "1 found");
  assert.match(await page.locator("#index .group:visible header").innerText(), /1 found$/);
  await page.fill("#find", "no such words anywhere");
  assert.equal(await text(page, "#index [role=status]"), "Nothing has all of those words.");
  await page.fill("#find", "");
  await many.click();
  await page.locator("#index .news").getByRole("button", { name: "Approve anyway" }).click(); // no line was on the screen yet
  await page.waitForFunction(() => document.querySelectorAll("#index .row .state").length === 3);
  assert.deepEqual(Object.keys(saved().items).sort(), stage.map((row) => row.id).sort());
});

test("with everything decided and hidden, the list says that nothing is left", async (t) => {
  const { rows, ...rest } = await view();
  await open(t);
  await post("decide", { ids: questionsOf(rest).map((p) => p.id), action: "ask" });
  await post("decide", { ids: rows.map((row) => row.id), action: "approve" });
  const page = await open(t, { keep: true });
  await press(page, "/");
  assert.equal(await page.locator("#index [role=status]").isVisible(), false);
  await page.getByLabel("Hide decided").check();
  assert.equal(await text(page, "#index [role=status]"), "Nothing left to decide.");
  assert.equal(await page.locator("#index .read").isVisible(), true);
});

test("words hold together, can be read, and are not printed twice", async (t) => {
  const { rows, problems } = await view();
  for (const width of [320, 768, 1440]) {
    const page = await open(t, { width, height: 900 });
    for (const id of [...questionsOf({ problems }).map((p) => p.id), ...rows.filter((row) => row.lines.length === 1).map((row) => row.id)]) {
      await page.evaluate((to) => { location.hash = to; }, id);
      await isAt(page, id);
      const broken = await page.evaluate(() => [...document.querySelectorAll("main .unbroken")].filter((node) => node.getClientRects().length > 1).map((node) => node.textContent));
      assert.deepEqual(broken, [], `${id} at ${width}`);
      assert.equal(await page.locator(".linetext h2").count(), 0, `${id} has one line, and the title already says it`);
    }
    await page.locator("#all").click();
    assert.ok(await smallest(page, "#index .row .stop, #index .row .under") >= 11.95, `the list at ${width}`);
    await shot(page, `${width}-list-words`);
  }
});

test("bigger text wraps at the top and at the foot", async (t) => {
  for (const [width, height] of [[375, 812], [768, 1024], [1440, 900]]) {
    const page = await open(t, { width, height });
    await page.addStyleTag({ content: "html { font-size: 24px; }" });
    const out = await page.evaluate(() => [...document.querySelectorAll(".bar *, .slot *, .choices *")].filter((node) => node.offsetParent && node.getBoundingClientRect().right > innerWidth + 1).map((node) => node.textContent));
    assert.deepEqual(out, [], `at ${width}`);
    await shot(page, `${width}-big`);
  }
});

test("the marks are explained in one place", async (t) => {
  const page = await open(t);
  const said = await page.evaluate(async () => {
    const { marksKey } = await import("./trail.js");
    const node = marksKey();
    return { words: node.textContent, drawings: node.querySelectorAll("svg").length };
  });
  assert.equal(said.drawings, 6);
  for (const word of ["straight line", "step down", "red fork", "open ring", "red bar", "side branch", "Last dot"]) assert.ok(said.words.includes(word), word);
});

test("a title keeps words like e-signature and read-only in one piece", async (t) => {
  const { rows, problems } = await view();
  const page = await open(t, { width: 1440, height: 900 });
  const HYPHENED = /\b(?:[a-z]-[a-z]+|[a-z]{1,6}-[a-z]{1,6})\b/i;
  const hyphened = [...problems.map((p) => [p.id, p.title]), ...rows.map((row) => [row.id, row.text])].filter(([, words]) => HYPHENED.test(words));
  assert.ok(hyphened.length > 0, "the deal has a title with such a word");
  for (const [id, words] of hyphened) {
    await page.evaluate((to) => { location.hash = to; }, id);
    await isAt(page, id);
    const kept = await page.evaluate(() => [...document.querySelectorAll("main h1 .unbroken")].map((node) => [node.textContent, node.getClientRects().length]));
    for (const word of words.match(new RegExp(HYPHENED, "gi"))) assert.deepEqual(kept.find(([text]) => text === word), [word, 1], `${id} ${word}`);
  }
});
