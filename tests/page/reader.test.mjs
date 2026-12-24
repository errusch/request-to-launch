// What somebody needs who sees the page for the first time: where to look, what is missing, what to do next.
import assert from "node:assert/strict";
import { test } from "node:test";

import { ANSWER, go, inSight, longest, openWith } from "./behavior-tools.mjs";
import { choice, isAt, open, post, press, questionsOf, saved, shot, text, told, view } from "./deal.mjs";

const found = (page) => page.locator("#index .row:visible .name").allInnerTexts();
const clashing = (rows) => rows.find((row) => row.lines.length > 1);
/** The deal with one requirement whose pages disagree while no question is about it. */
const withClash = (id) => (all) => ({ ...all, rows: all.rows.map((row) => (row.id === id ? { ...row, disagrees: true, open: [], unsigned: [], problems: [], clean: false } : row)) });

test("a question that is closed no longer says when its answer is needed", async (t) => {
  await open(t);
  await post("event", { event: "kickoff", date: "2025-03-03" });
  const [first, second, third] = questionsOf(await view());
  await post("decide", { id: first.id, action: "settled", note: "Finance confirmed it." });
  await post("decide", { id: second.id, action: "answered", answer: { ...ANSWER, changes_contract: false } });
  await post("decide", { id: third.id, action: "ask" });
  const page = await open(t, { keep: true, at: first.id });
  const facts = () => text(page, ".title .facts");
  assert.doesNotMatch(await facts(), /Answer needed by|That day has passed/);
  await go(page, second.id);
  assert.doesNotMatch(await facts(), /Answer needed by|That day has passed/);
  await go(page, third.id);
  assert.match(await facts(), /Answer needed by .* That day has passed\./);
});

test("the list shows when each answer is needed, and no other date beside it", async (t) => {
  await open(t);
  const { problems } = await post("event", { event: "go_live", date: "2027-05-03" }).then(() => post("event", { event: "kickoff", date: "2027-01-19" }));
  const asked = questionsOf({ problems }).find((p) => p.answer_by.words);
  const page = await open(t, { keep: true });
  await press(page, "/");
  assert.match(await page.locator("#index .row", { hasText: asked.title }).innerText(), new RegExp(`Answer needed by ${asked.answer_by.words}\\.`));
  assert.doesNotMatch(await page.locator("#index .group", { hasText: "before work starts" }).first().locator("header").innerText(), /by /);
  await shot(page, "1440-list-dates");
});

test("a search finds every typed word in any order, in lines, questions and page numbers", async (t) => {
  const { rows } = await view();
  const row = longest({ rows });
  const page = await open(t);
  await press(page, "/");
  const words = row.text.split(" ").filter((word) => word.length > 4);
  await page.fill("#find", `${words.at(-1)} ${words[0]}`.toUpperCase());
  assert.ok((await found(page)).includes(row.text), "words in another order");
  await page.fill("#find", row.lines.at(-1).text);
  assert.ok((await found(page)).includes(row.text), "the words of a line");
  const { page: number } = Object.values(row.lines[0].strips).flat()[0];
  await page.fill("#find", `page ${number}`);
  assert.ok((await found(page)).includes(row.text), "a page number");
  await page.fill("#find", "no such words anywhere");
  assert.equal(await text(page, "#index [role=status]"), "Nothing has all of those words.");
});

test("the small drawings say what their dots stand for, and lead to what the marks mean", async (t) => {
  for (const width of [1440, 390]) {
    const page = await open(t, { width });
    await page.locator("#all").click();
    const heads = page.locator("#index .dots-key").first().locator("p span");
    assert.deepEqual(await heads.allInnerTexts(), ["Asked", "Promised", "Contract", "Test"]);
    const middle = (node) => { const { left, right } = node.getBoundingClientRect(); return (left + right) / 2; };
    const words = page.locator("#index .group:has(.dots-key) .row:not(:has(.clash))").first().locator("text.stop"); // a fork has its words beside it
    for (let i = 0; i < 4; i += 1) {
      const off = Math.abs(await heads.nth(i).evaluate(middle) - await words.nth(i).evaluate(middle));
      assert.ok(off < 4, `heading ${i + 1} stands over its dots at ${width}: ${off}`);
    }
    await page.getByRole("button", { name: "What the marks mean" }).click();
    assert.equal(await inSight(page, "#small #marks"), true);
    await shot(page, `${width}-marks`);
  }
});

test("a line nobody has seen is named, and one press shows it", async (t) => {
  const row = longest(await view());
  const page = await open(t, { at: row.id, height: 500 });
  const last = row.lines.length;
  await page.getByRole("button", { name: `Line ${last}, not seen yet` }).click();
  await page.waitForFunction((n) => document.querySelector(`.dots .dot:nth-child(${n})`).classList.contains("seen"), last);
  const next = page.getByRole("button", { name: /^Next line/ });
  assert.deepEqual([await next.isDisabled(), await next.evaluate((node) => node.classList.contains("main"))], [true, false], "no main button that does nothing");
  const show = page.locator("#dock .note").getByRole("button", { name: /^Show line \d+$/ });
  const wanted = (await show.innerText()).replace(/\D/g, "");
  await show.click();
  assert.equal(await page.locator('.dots [aria-current="true"]').innerText(), wanted);
  await page.waitForFunction((n) => document.querySelector(`.dots .dot:nth-child(${n})`).classList.contains("seen"), Number(wanted));
});

test("while pages disagree, Change is the main button, and approving anyway stays in sight at the end", async (t) => {
  const { rows, problems } = await view();
  const row = clashing(rows);
  await open(t);
  const page = await openWith(t, withClash(row.id), { at: row.id });
  const isMain = (name) => choice(page, name).evaluate((node) => node.classList.contains("main"));
  assert.match(await text(page, "#dock .note"), /Its pages disagree\. Use Change to write down which page is right/);
  assert.deepEqual([await isMain(/^Change/), await isMain(/^Approve/)], [true, false]);
  await choice(page, /^Change/).click();
  assert.match(await text(page, "#dock .form"), /Its pages disagree\. Write down which page is right\./);

  await post("decide", { ids: rows.map(({ id }) => id), action: "approve" });
  await post("decide", { ids: questionsOf({ problems }).map(({ id }) => id), action: "settled", note: "Agreed on a call." });
  const end = await openWith(t, withClash(row.id), { keep: true, at: "end" });
  const still = end.locator(".first", { hasText: "pages still disagree" });
  assert.ok((await still.locator("a").allInnerTexts()).includes(row.text));
  await shot(end, "1440-end-disagree");
  await still.locator("a", { hasText: row.text }).click();
  await isAt(end, row.id);
  assert.match(await text(end, "#dock .note"), /^Approved\. .*Its pages still disagree\./);
  assert.equal(await end.locator("#dock .note b").first().getAttribute("class"), "state waits", "green is for what is finished");
});

test("the end says how to run the command, what it does, and that it can be run again", async (t) => {
  const { rows, problems } = await view();
  await open(t);
  await post("decide", { ids: rows.map(({ id }) => id), action: "approve" });
  await post("decide", { ids: questionsOf({ problems }).map(({ id }) => id), action: "ask" });
  const page = await open(t, { keep: true, at: "end" });
  const said = await text(page, ".between");
  for (const words of ["paste this command into a terminal on this computer", "a task in Jira for each requirement and each question", "run it again"]) assert.ok(said.includes(words), `${words}: ${said}`);
});

test("an answer that needs an amendment has its own button for the signing date", async (t) => {
  const [first] = questionsOf(await view());
  await open(t);
  await post("decide", { id: first.id, action: "answered", answer: ANSWER });
  const page = await open(t, { keep: true, at: first.id });
  await choice(page, /^Add the signing date/).click();
  assert.equal(await page.evaluate(() => document.activeElement.name), "signed_on");
  await page.fill('[name="signed_on"]', "2026-12-21");
  await page.getByRole("button", { name: "Save the answer" }).click();
  await page.waitForFunction((id) => location.hash !== `#${id}`, first.id);
  assert.equal(saved().items[first.id].answer.signed_on, "2026-12-21");
});

test("after an undo the page names what the next undo takes back", async (t) => {
  const [first, second, third] = questionsOf(await view());
  const page = await open(t, { at: first.id });
  await press(page, "a");
  await isAt(page, second.id);
  await press(page, "a");
  await isAt(page, third.id);
  await press(page, "u");
  await told(page, "Taken back.");
  assert.ok((await text(page, ".slot")).includes(`The next Undo takes back: ${first.title}`), "the earlier decision is named");
});

test("a due rule counts calendar days, and says so", async (t) => {
  const { rows } = await view();
  const page = await open(t, { at: rows[0].id });
  await choice(page, /^Change/).click();
  await page.selectOption('[name="due_kind"]', "kickoff");
  assert.match(await text(page, "#dock .form"), /How many calendar days/);
});
