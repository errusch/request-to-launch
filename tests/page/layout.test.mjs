// What a reviewer sees at every size, with a mouse, with the keyboard and with a screen reader.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { choice, isAt, open, post, press, questionsOf, reload, shot, text, view } from "./deal.mjs";

const WIDTHS = [320, 375, 490, 768, 1024, 1440];
const heightOf = (width) => (width < 700 ? 812 : width < 1000 ? 1024 : 900);
const { AXE } = process.env;

/** One of each kind of question and one of each result, so a run stays short and still sees every shape. */
function oneOfEach({ problems, rows }) {
  const firstOf = (items, key) => [...new Map([...items].reverse().map((item) => [item[key], item])).values()];
  const longest = rows.toSorted((a, b) => b.lines.length - a.lines.length)[0];
  return [...new Set([...firstOf(questionsOf({ problems }), "kind"), ...firstOf(rows, "trail"), longest].map((item) => item.id))];
}

async function go(page, id) {
  await page.evaluate((to) => { location.hash = to; }, id);
  await isAt(page, id);
  await page.evaluate(() => new Promise((done) => { requestAnimationFrame(() => requestAnimationFrame(done)); }));
}

/** Everything that sticks out of the window or whose words are cut off. */
const sticksOut = (page) => page.evaluate(() => {
  const said = (node) => `${node.tagName.toLowerCase()}.${node.className?.baseVal ?? node.className}: ${node.textContent.trim().slice(0, 50)}`;
  const seen = [...document.querySelectorAll("body *")].filter((node) => node.offsetParent !== null && !node.closest(".cut, .tip, .sr, .skip, .scroller, svg, [hidden]"));
  const out = seen.filter((node) => {
    const box = node.getBoundingClientRect();
    return box.width && (box.right > innerWidth + 1 || box.left < -1);
  });
  const cut = seen.filter((node) => node.matches(".btn, .link, h1, h2, select") && node.scrollWidth > node.clientWidth + 1 && getComputedStyle(node).display !== "inline");
  const heads = [...document.querySelectorAll("dialog[open] > header")].filter((node) => node.getBoundingClientRect().top < 0);
  return [...heads.map((node) => `scrolled away ${said(node)}`), document.documentElement.scrollWidth > innerWidth ? `the page is ${document.documentElement.scrollWidth} wide` : null, ...out.map(said), ...cut.map((node) => `cut off ${said(node)}`)].filter(Boolean);
});

async function axe(page, about) {
  await page.evaluate(readFileSync(AXE, "utf8"));
  const found = await page.evaluate(() => axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] })
    .then(({ violations }) => violations.map((v) => `${v.id}: ${v.nodes.slice(0, 3).map((n) => `${n.target} ${n.failureSummary.split("\n")[1] ?? ""}`).join(" | ")}`)));
  assert.deepEqual(found, [], about);
}

for (const [width, height] of [[1440, 900], [1024, 768], [768, 1024], [375, 812]]) {
  test(`at ${width} by ${height} the first screen holds the title, the pages and the choice`, async (t) => {
    const all = await view();
    const page = await open(t, { width, height });
    for (const id of [questionsOf(all)[0].id, all.rows.find((row) => row.lines.length > 2).id]) {
      await go(page, id);
      const at = await page.evaluate(() => {
        const box = (selector) => { const { top, bottom } = document.querySelector(selector).getBoundingClientRect(); return { top, bottom }; };
        return { header: box(".top"), title: box("h1"), cut: box(".cut"), dock: box("#dock"), main: box("#dock .btn") };
      });
      assert.ok(at.title.top >= at.header.bottom - 1 && at.title.bottom < at.dock.top, `the title of ${id} is in sight`);
      assert.ok(at.main.bottom <= height && at.main.top > at.dock.top, `the choices of ${id} are in sight`);
      if (id === questionsOf(all)[0].id) assert.ok(at.cut.top < at.dock.top - 60, `the pages of ${id} start on the first screen, at ${Math.round(at.cut.top)} of ${Math.round(at.dock.top)}`);
    }
  });
}

test("nothing runs off the side at any width", async (t) => {
  const all = await view();
  const some = oneOfEach(all);
  for (const width of WIDTHS) {
    const page = await open(t, { width, height: heightOf(width) });
    for (const id of width === 320 || width === 1440 ? [...questionsOf(all), ...all.rows].map((item) => item.id) : some) {
      await go(page, id);
      assert.deepEqual(await sticksOut(page), [], `${id} at ${width}`);
    }
  }
});

test("the forms and the windows fit at every width", async (t) => {
  const { rows, problems } = await view();
  const [question, row] = [questionsOf({ problems })[0].id, rows.toSorted((a, b) => b.lines.length - a.lines.length)[0].id];
  for (const width of WIDTHS) {
    const page = await open(t, { width, height: heightOf(width) });
    for (const [id, name, label] of [[question, "Record the answer", "answer"], [question, "Settled", "settled"], [row, "Change", "change"]]) {
      await go(page, id);
      await choice(page, new RegExp(`^${name}`)).click();
      if (label === "answer") await page.check('[name="changes_contract"]');
      if (label === "change") await page.selectOption('[name="due_kind"]', "date");
      assert.deepEqual(await sticksOut(page), [], `the ${label} form at ${width}`);
      await shot(page, `${width}-form-${label}`);
      await page.keyboard.press("Escape");
    }
    await page.locator("#all").click();
    assert.deepEqual(await sticksOut(page), [], `the list at ${width}`);
    await shot(page, `${width}-list`);
    await page.locator("#index").getByRole("button", { name: "Plan dates" }).click();
    assert.deepEqual(await sticksOut(page), [], `the plan dates at ${width}`);
    await shot(page, `${width}-dates`);
    await page.keyboard.press("Escape");
    await page.locator("#index").getByRole("button", { name: "Keys" }).click();
    assert.deepEqual(await sticksOut(page), [], `the keys at ${width}`);
    await page.keyboard.press("Escape");
    await page.keyboard.press("Escape");
    await page.getByRole("button", { name: /^See the whole page/ }).first().click();
    assert.deepEqual(await sticksOut(page), [], `the whole page at ${width}`);
    await shot(page, `${width}-whole`);
  }
});

test("the pause and the end fit at every width", async (t) => {
  const all = await view();
  const first = await open(t);
  for (const { id } of questionsOf(all)) await post("decide", { id, action: "ask" });
  for (const width of WIDTHS) {
    const page = await open(t, { width, height: heightOf(width), keep: true });
    await page.evaluate(() => { location.hash = "next"; });
    await page.waitForSelector(".awaited");
    assert.deepEqual(await sticksOut(page), [], `the pause at ${width}`);
    await shot(page, `${width}-pause`);
  }
  await post("decide", { ids: all.rows.map((row) => row.id), action: "approve" });
  for (const width of WIDTHS) {
    const page = await open(t, { width, height: heightOf(width), keep: true });
    await isAt(page, "end");
    assert.deepEqual(await sticksOut(page), [], `the end at ${width}`);
    await shot(page, `${width}-end`);
  }
  await first.close();
});

test("a whole page opens at the marked words, turns, reads as text and closes to the same place", async (t) => {
  const page = await open(t);
  const [first] = questionsOf(await view());
  const strip = first.strips.find((one) => one.marks.length);
  const opener = page.getByRole("button", { name: new RegExp(`^See the whole page: .*page ${strip.page}$`) }).first();
  await opener.click();
  await page.waitForFunction(() => {
    const [mark, room] = [document.querySelector("#whole .mark"), document.querySelector("#whole .scroller")].map((node) => node?.getBoundingClientRect());
    return mark && mark.top >= room.top && mark.bottom <= room.bottom;
  });
  assert.match(await text(page, "#whole-title"), new RegExp(`page ${strip.page}$`));
  await page.locator("#whole").getByRole("button", { name: "Next page" }).click();
  assert.match(await text(page, "#whole-title"), new RegExp(`page ${strip.page + 1}$`));
  await page.locator("#whole").getByRole("button", { name: "Page back" }).click();
  await page.locator("#whole").getByRole("button", { name: "Read as text" }).click();
  const [word] = strip.quote.match(/[A-Za-z]{5,}/);
  await page.waitForFunction((wanted) => document.querySelector("#whole pre")?.textContent.includes(wanted), word);
  await page.keyboard.press("Escape");
  assert.equal(await page.locator("#whole").isVisible(), false);
  assert.match(await page.evaluate(() => document.activeElement.getAttribute("aria-label")), new RegExp(`page ${strip.page}$`));
});

test("the list opens at the current item, finds words and can hide what is decided", async (t) => {
  const { rows, ...rest } = await view();
  const [last, first] = [rows.at(-1), questionsOf(rest)[0]];
  const page = await open(t, { at: last.id });
  await press(page, "/");
  assert.equal(await page.evaluate(() => {
    const [row, room, head] = ['#index [aria-current="true"]', ".index", "#index header"].map((one) => document.querySelector(one).getBoundingClientRect());
    return row.top >= room.top && row.bottom <= room.bottom && head.top >= 0;
  }), true);
  await page.keyboard.type(first.title.slice(0, 24).toLowerCase());
  assert.deepEqual(await page.locator("#index .row:visible .name").allInnerTexts(), [first.title]);
  await page.fill("#find", "no such words anywhere");
  assert.equal(await page.locator("#index .nothing").isVisible(), true);
  await page.fill("#find", "");
  await post("decide", { id: first.id, action: "ask" });
  await page.getByLabel("Hide decided").check();
  await reload(page);
  await press(page, "/");
  assert.equal(await page.getByLabel("Hide decided").isChecked(), true);
  assert.equal(await page.locator("#index .row:visible .name", { hasText: first.title }).count(), 0);
  assert.equal(await page.locator("#index .row:visible").count(), rows.length + questionsOf(rest).length - 1);
});

for (const [width, height] of [[1440, 900], [375, 812]]) {
  test(`at ${width} the keyboard reaches everything and the focus is never covered`, async (t) => {
    const all = await view();
    const page = await open(t, { width, height, at: all.rows.find((row) => row.lines.length > 2 && row.problems.length).id });
    await page.evaluate(() => { document.activeElement.blur(); scrollTo(0, 0); });
    const wanted = await page.evaluate(() => [...document.querySelectorAll("a[href], button, summary, input")].filter((node) => !node.disabled && (node.offsetParent || node.id === "skip") && !node.closest("dialog")).length);
    const reached = new Set();
    for (let i = 0; i < wanted + 2; i += 1) {
      await page.keyboard.press("Tab");
      const at = await page.evaluate(() => {
        const [node, main] = [document.activeElement, document.activeElement.closest("main")];
        if (node === document.body) return null;
        const [box, over, under] = [node, document.querySelector(".top"), document.querySelector("#dock")].map((one) => one.getBoundingClientRect());
        const name = node.getAttribute("aria-label") ?? node.textContent;
        node.dataset.reached ??= String(globalThis.reached = (globalThis.reached ?? 0) + 1); // a redrawn button counts anew
        return { id: node.dataset.reached, name, isCovered: Boolean(main) && (box.bottom <= over.bottom || box.top >= under.top), ring: getComputedStyle(node).outlineStyle };
      });
      if (!at) continue;
      reached.add(at.id);
      assert.ok(at.name.trim(), "every control has a name");
      assert.equal(at.isCovered, false, `${at.name} is covered`);
      assert.notEqual(at.ring, "none", `${at.name} shows where the focus is`);
    }
    assert.ok(reached.size >= wanted, `every control is reached: ${reached.size} of ${wanted}`);
  });
}

test("reading starts at the title, and a link jumps to the decision", async (t) => {
  const page = await open(t);
  assert.equal(await page.evaluate(() => document.activeElement.tagName), "H1");
  await page.locator("#skip").focus();
  assert.ok(await page.evaluate(() => document.activeElement.getBoundingClientRect().top >= 0), "the link shows itself");
  await page.keyboard.press("Enter");
  assert.equal(await page.evaluate(() => document.activeElement.closest("#dock") !== null), true);
  assert.equal(await page.locator("h1").isVisible(), true);
});

test("at 200 percent zoom nothing sticks and everything can still be used", async (t) => {
  const page = await open(t, { width: 720, height: 450 });
  const stuck = await page.evaluate(() => [".top", "#dock"].filter((one) => getComputedStyle(document.querySelector(one)).position === "sticky"));
  assert.deepEqual(stuck, []);
  assert.deepEqual(await sticksOut(page), []);
  await page.locator("#dock .btn.main").click();
  await page.locator(".slot.receipt").waitFor();
});

test("the marks wait for the page they are on", async (t) => {
  const page = await open(t);
  let arrive;
  const late = new Promise((done) => { arrive = done; });
  await page.route("**/pages/*.webp", (route) => late.then(() => route.continue()));
  await page.reload({ waitUntil: "domcontentloaded" });
  const marks = () => page.locator(".cut .marks").first().evaluate((one) => getComputedStyle(one).visibility);
  await page.locator(".cut").first().waitFor();
  assert.equal(await marks(), "hidden");
  arrive();
  await page.waitForFunction(() => getComputedStyle(document.querySelector(".cut .marks")).visibility === "visible");
});

test("the marker runs over the words, unless somebody wants less motion", async (t) => {
  const longest = (page) => page.evaluate(() => Math.max(0, ...document.getAnimations().map((one) => one.effect.getComputedTiming().endTime)));
  const [moving, still] = [await open(t, { motion: "no-preference" }), await open(t, { motion: "reduce" })];
  for (const page of [moving, still]) await press(page, "ArrowRight");
  assert.equal(await longest(still), 0);
  assert.ok(await longest(moving) <= 1500);
  await moving.waitForFunction(() => document.getAnimations().length === 0);
});

test("a screen reader finds a name, a role and enough contrast on every screen", { skip: AXE ? false : "AXE is not set" }, async (t) => {
  const all = await view();
  const page = await open(t);
  for (const id of oneOfEach(all)) {
    await go(page, id);
    await axe(page, id);
  }
  await press(page, "c");
  await axe(page, "the change form");
  await page.keyboard.press("Escape");
  await go(page, questionsOf(all)[0].id);
  await press(page, "r");
  await choice(page, "Save the answer").click();
  await axe(page, "the answer form with a field missing");
  await page.keyboard.press("Escape");
  await press(page, "/");
  await axe(page, "the list");
  await page.locator("#index").getByRole("button", { name: "Plan dates" }).click();
  await axe(page, "the plan dates");
  await page.keyboard.press("Escape");
  await page.locator("#index").getByRole("button", { name: "Keys" }).click();
  await axe(page, "the keys");
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: /^See the whole page/ }).first().click();
  await axe(page, "a whole page");
  await page.keyboard.press("Escape");
  await press(page, "a");
  await page.locator(".slot.receipt").waitFor();
  await axe(page, "after a decision");
});
