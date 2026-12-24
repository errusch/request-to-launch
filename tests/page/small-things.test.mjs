// Small things that are easy to break: windows that close at once, dates that are over, where a form or a search opens.
import assert from "node:assert/strict";
import { test } from "node:test";

import { frames, go, longest } from "./behavior-tools.mjs";
import { choice, isAt, open, post, press, questionsOf, text, told, view } from "./deal.mjs";

test("two windows that close at the same moment leave the page where it was", async (t) => {
  const [, second] = questionsOf(await view());
  const page = await open(t, { at: second.id });
  await press(page, "/");
  await page.locator("#index").getByRole("button", { name: "Plan dates" }).click();
  await page.evaluate(() => { for (const name of ["small", "index"]) document.getElementById(name).close(); });
  await page.waitForTimeout(300);
  await isAt(page, second.id);
  await press(page, "/");
  await page.goBack();
  await frames(page);
  assert.equal(await page.locator("dialog[open]").count(), 0, "Back still closes the next window");
  await isAt(page, second.id);
});

test("the end names a plan date that has passed, and dates that run backwards as backwards", async (t) => {
  const all = await view();
  await open(t);
  for (const { id } of questionsOf(all)) await post("decide", { id, action: "ask" });
  await post("decide", { ids: all.rows.map((row) => row.id), action: "approve" });
  const dates = { kickoff: "2025-02-03", work_start: "2099-02-02", testing: "2099-03-02", go_live: "2099-04-01" };
  for (const [event, date] of Object.entries(dates)) await post("event", { event, date });
  const over = await open(t, { keep: true, at: "end" });
  assert.equal(await text(over, ".first h2"), "A plan date has passed");
  assert.equal(await text(over, ".first p"), "The date for kickoff, February 3, 2025, has passed.");
  await post("event", { event: "kickoff", date: "2099-05-04" });
  const back = await open(t, { keep: true, at: "end" });
  assert.equal(await text(back, ".first h2"), "The plan dates run backwards");
});

test("a form opens at its title, also when the form before it was scrolled", async (t) => {
  const all = await view();
  const page = await open(t, { width: 375, height: 812 });
  await choice(page, "Record the answer").click();
  await page.fill('[name="text"]', "Yes.");
  await page.fill('[name="by_role"]', "Finance manager");
  await page.fill('[name="where"]', "Email of December 22");
  await page.locator("#dock").evaluate((dock) => { dock.scrollTop = 200; });
  await choice(page, "Save the answer").click();
  await told(page, "Answered.");
  await go(page, longest(all).id);
  await choice(page, "Change").click();
  await frames(page);
  assert.equal(await page.locator("#dock").evaluate((dock) => dock.scrollTop), 0);
});

test("the example of who answered fits the side that was asked", async (t) => {
  const questions = questionsOf(await view());
  const page = await open(t);
  for (const [who, says] of [["customer", "Customer project manager"], ["vendor", "Vendor project manager"]]) {
    const one = questions.find(({ ask }) => ask === who);
    if (!one) continue;
    await go(page, one.id);
    await choice(page, /^Record the answer/).click();
    assert.equal(await page.getAttribute('[name="by_role"]', "placeholder"), says);
    await page.keyboard.press("Escape");
  }
});

test("a search starts at the top of what it found, and one smaller question is called it", async (t) => {
  const all = await view();
  const note = all.problems.find(({ level }) => level === "note");
  for (const [width, height] of [[375, 812], [1440, 900]]) {
    const page = await open(t, { width, height, at: all.rows.at(-1).id });
    await page.locator("#all").click();
    await page.fill("#find", "contract");
    await frames(page);
    assert.deepEqual(await page.evaluate(() => [...document.querySelectorAll(".index, .index > div")].map((one) => one.scrollTop)), [0, 0, 0], `at ${width}`);
    await page.fill("#find", note.title);
    assert.match(await text(page, '#index [aria-label="Smaller questions"] header'), /^1 smaller question\s+No work waits for it$/);
  }
});

test("the line about the deal is shown whole or not at all", async (t) => {
  const all = await view();
  await open(t);
  for (const { id } of questionsOf(all)) await post("decide", { id, action: "ask" });
  for (const width of [1100, 1280, 1366, 1440, 1600, 1920]) {
    const page = await open(t, { width, keep: true, at: all.rows[0].id });
    const cut = await page.evaluate(() => {
      const [line, words] = [".deal", ".deal span"].map((name) => document.querySelector(name).getBoundingClientRect());
      return words.top < line.bottom - 2 && words.right > line.right + 1;
    });
    assert.equal(cut, false, `at ${width}`);
  }
});

test("several questions about one subject each get a line, on the page and in the copy", async (t) => {
  const { id } = questionsOf(await view())[0];
  await post("decide", { id, action: "ask", changes: { question: "How many files are there? How big are they? Who can export them?" } });
  const page = await open(t, { at: id, keep: true });
  const each = ["How many files are there?", "How big are they?", "Who can export them?"];
  assert.deepEqual((await text(page, "#dock .ask")).split("\n").filter(Boolean), each);
  await page.locator("#dock").getByRole("button", { name: "Copy the question" }).click();
  assert.equal(await page.evaluate(() => navigator.clipboard.readText()), each.join("\n"));
});
