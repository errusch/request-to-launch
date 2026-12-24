// Windows, places on the page and what counts as seen.
import assert from "node:assert/strict";
import { test } from "node:test";

import { frames, focused, inSight, go, longest, ANSWER } from "./behavior-tools.mjs";
import { choice, isAt, open, post, press, questionsOf, reload, saved, shot, text, told, until, view } from "./deal.mjs";

// 7. Windows

test("every window can be scrolled and closed on a small screen and at 400 percent", async (t) => {
  for (const [width, height] of [[640, 360], [667, 375], [568, 320], [360, 225], [320, 256]]) {
    const page = await open(t, { width, height });
    const check = async (id) => {
      const at = await page.locator(`#${id}`).evaluate((dialog) => {
        const box = dialog.getBoundingClientRect();
        const last = [...dialog.querySelectorAll("input, dd, .row, .sheet-whole")].filter((one) => one.offsetParent).at(-1);
        last.scrollIntoView({ block: "end" });
        const [end, close] = [last.getBoundingClientRect(), [...dialog.querySelectorAll(":scope > header .btn")].at(-1).getBoundingClientRect()];
        const hit = document.elementFromPoint(close.left + close.width / 2, close.top + close.height / 2);
        return { fits: box.top >= 0 && box.bottom <= innerHeight + 1, last: end.bottom <= innerHeight + 1 && end.bottom > 0, close: hit?.closest("button")?.textContent };
      });
      await shot(page, `${width}-${id}`);
      assert.deepEqual(at, { fits: true, last: true, close: "Close" }, `${id} at ${width} by ${height}`);
      await shot(page, `${width}-${id}`);
      await page.locator(`#${id} > header`).getByRole("button", { name: "Close" }).click();
      assert.equal(await page.locator(`#${id}`).isVisible(), false);
    };
    await page.locator("#all").click();
    await page.locator("#index").getByRole("button", { name: "Plan dates" }).click();
    await check("small");
    await page.locator("#index").getByRole("button", { name: "Keys" }).click();
    assert.match(await text(page, "#small"), /Next line, previous line/); // the names on the buttons
    await check("small");
    await check("index");
    await page.getByRole("button", { name: /^See the whole page/ }).first().click();
    await page.locator("#whole .sheet-whole img").evaluate((one) => one.decode());
    await check("whole");
  }
});

test("Back closes the window first, and the page behind it stays where it was", async (t) => {
  const page = await open(t, { width: 375, height: 812 });
  const [first, second] = questionsOf(await view());
  await page.getByRole("button", { name: /^See the whole page/ }).first().click();
  await page.goBack();
  await page.waitForFunction(() => !document.querySelector("dialog[open]"));
  await isAt(page, first.id);
  await page.getByRole("button", { name: /^Later|^Next/ }).first().click();
  await isAt(page, second.id);
  await page.evaluate(() => scrollTo(0, 120));
  await page.locator("#all").click();
  await page.mouse.move(180, 400);
  await page.mouse.wheel(0, 4000);
  await page.mouse.wheel(0, 4000);
  await page.waitForTimeout(150);
  await page.locator("#index").getByRole("button", { name: "Keys" }).click();
  await page.goBack();
  await page.waitForFunction(() => document.querySelectorAll("dialog[open]").length === 1);
  await page.goBack();
  await page.waitForFunction(() => !document.querySelector("dialog[open]"));
  assert.deepEqual([await page.evaluate(() => scrollY), await page.evaluate(() => location.hash)], [120, `#${second.id}`]);
  await page.locator("#all").click();
  await page.keyboard.press("Escape");
  await page.waitForTimeout(150);
  await page.goBack();
  await isAt(page, first.id);
});

test("Back never says that everything is decided while something is open", async (t) => {
  const all = await view();
  const page = await open(t);
  for (const { id } of questionsOf(all)) await post("decide", { id, action: "ask" });
  await post("decide", { ids: all.rows.slice(1).map((row) => row.id), action: "approve" });
  await reload(page, all.rows[0].id);
  await press(page, "l");
  await page.fill('[name="note"]', "Withdrawn.");
  await choice(page, "Leave it out").click();
  await isAt(page, "end");
  await press(page, "u");
  await isAt(page, all.rows[0].id);
  await page.evaluate(() => { history.back(); });
  await page.waitForTimeout(200);
  assert.notEqual(await text(page, "h1"), "Every decision is made");
  await go(page, all.rows[1].id);
  await page.evaluate(() => { location.hash = "end"; });
  await isAt(page, all.rows[0].id);
});

// 8. Seen

test("a line is seen once its page was on the screen, also when there is only one", async (t) => {
  const { rows } = await view();
  const [single, many] = [rows.find((row) => row.lines.length === 1), longest({ rows })];
  const page = await open(t, { width: 375, height: 812, at: single.id });
  assert.equal(await inSight(page, ".lines .cut"), false);
  await press(page, "a");
  assert.match(await text(page, "#dock .note"), /^1 line has not been shown yet\. Approve it anyway\? Show it$/);
  await page.keyboard.press("Escape");
  await page.locator(".lines .cut").first().evaluate((one) => one.scrollIntoView({ block: "center" }));
  await page.waitForFunction(() => !/not seen yet/.test(document.querySelector("#dock .note").textContent));
  await press(page, "a");
  await told(page, "Approved.");
  await go(page, many.id);
  assert.match(await text(page, "#dock .note"), new RegExp(`${many.lines.length} lines not seen yet`));
  await page.setViewportSize({ width: 1152, height: 632 });
  await go(page, many.id);
  await press(page, "j");
  await frames(page);
  assert.equal(await page.locator(".lines").evaluate((one) => one.getBoundingClientRect().top < innerHeight / 2), true, "the line comes into sight");
});

test("both buttons that approve many ask about lines nobody has seen", async (t) => {
  const all = await view();
  const clean = all.rows.filter((row) => row.clean);
  const page = await open(t);
  await press(page, "/");
  const many = page.locator("#index").getByRole("button", { name: /^Approve \d/ });
  if (!(await many.count())) return t.skip("This deal has no two clean requirements in one stage");
  await many.first().click();
  await page.locator("#index .news", { hasText: "have not been shown yet" }).waitFor();
  await page.keyboard.press("Enter");
  assert.deepEqual(saved().items, {});
  await shot(page, "1440-list-warning");
  await page.locator("#index .news").getByRole("button", { name: "Approve anyway" }).click();
  await until(({ items }) => Object.keys(items).length > 1);
  await page.locator("#index .news", { hasText: "Approved." }).waitFor();
  assert.notEqual(await page.evaluate(() => document.activeElement.tagName), "BODY");
  await page.locator("#index .news").getByRole("button", { name: /^Undo/ }).click();
  await until(({ items }) => Object.keys(items).length === 0);
  assert.equal(await page.locator("#index").isVisible(), true);
  for (const { id } of questionsOf(all)) await post("decide", { id, action: "ask" });
  await reload(page, all.rows[0].id);
  await page.evaluate(() => { location.hash = "next"; });
  await page.getByRole("button", { name: /^Approve \d/ }).click();
  await page.locator("main .news", { hasText: "have not been shown yet" }).waitFor();
  assert.ok(Object.keys(saved().items).every((id) => !clean.some((row) => row.id === id)));
  await shot(page, "1440-pause-warning");
});

// 9 and 10. Questions and answers

test("asking says that nothing has been sent, here and on the way back", async (t) => {
  const page = await open(t);
  const all = await view();
  const [first] = questionsOf(all);
  const SAYS = /Nothing has been sent\. Copy the question and email it\./;
  await press(page, "a");
  await page.locator(".slot.receipt", { hasText: SAYS }).waitFor();
  await page.setViewportSize({ width: 320, height: 568 });
  await page.waitForFunction(() => { // the message can be read in full on a phone
    const { scrollHeight, clientHeight, clientWidth } = document.querySelector(".slot.receipt p");
    return scrollHeight <= clientHeight + 1 && clientWidth > 200;
  }, null, { timeout: 4000 });
  await shot(page, "320-asked");
  await page.setViewportSize({ width: 1440, height: 900 });
  await go(page, first.id);
  assert.match(await text(page, "#dock"), SAYS);
  await choice(page, "Copy the question").click();
  await page.locator("#dock", { hasText: "Copied" }).waitFor();
  assert.equal(await page.evaluate(() => navigator.clipboard.readText()), first.question);
  const others = questionsOf(all).filter(({ id }) => id !== first.id);
  const wayBack = async (said) => {
    await reload(page, all.rows[0].id);
    await page.evaluate(() => { location.hash = "next"; });
    await page.locator(".awaited", { hasText: said }).waitFor();
  };
  for (const { id } of others) await post("decide", { id, action: "not_a_problem", note: "Checked" });
  await wayBack(SAYS);
  for (const { id } of others) await post("decide", { id, action: "ask" });
  await wayBack(/Nothing has been sent\. Copy the questions and email them\./);
});

test("an approval that is older than an answer says so", async (t) => {
  const all = await view();
  const question = questionsOf(all).find((one) => one.rows.length);
  const row = question.rows[0];
  const SAYS = "Read the launch test again, then keep the approval or change it.";
  const page = await open(t);
  await post("decide", { id: row, action: "approve" });
  await post("decide", { id: question.id, action: "answered", answer: ANSWER });
  await reload(page, row);
  const said = await text(page, "#dock .note");
  assert.ok(said.includes("A question on it was closed after that.") && said.includes(SAYS), said);
  await choice(page, /^Keep it approved/).click();
  await told(page, "Approved.");
  await go(page, row);
  assert.ok(!(await text(page, "#dock .note")).includes(SAYS));
});

// 11. The whole page, and places

test("a whole page marks only what was pressed and keeps the place in its buttons", async (t) => {
  const all = await view();
  const page = await open(t, { width: 375, height: 812 });
  for (const question of questionsOf(all).slice(0, 6)) {
    await go(page, question.id);
    for (const [i, strip] of (await page.locator(".cut").all()).entries()) {
      const wanted = await strip.locator(".mark").count();
      await page.getByRole("button", { name: /^See the whole page/ }).nth(i).click();
      await page.locator("#whole img").evaluate((one) => one.decode());
      await frames(page);
      assert.equal(await page.locator("#whole .mark").count(), wanted);
      if (wanted) {
        const off = await page.evaluate(() => { const room = document.querySelector("#whole .scroller").getBoundingClientRect(); return Math.min(...[...document.querySelectorAll("#whole .mark")].map((one) => one.getBoundingClientRect().left)) - room.left; });
        assert.ok(off >= -1, `the first words of ${question.id} are ${off} off the side`);
      }
      await page.keyboard.press("Escape");
      await page.waitForFunction(() => !history.state?.isWindow);
    }
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  await go(page, questionsOf(all)[0].id);
  await page.getByRole("button", { name: /^See the whole page/ }).first().click();
  const number = async () => Number((await text(page, "#whole-title")).match(/\d+$/)[0]);
  const from = await number();
  await page.locator("#whole").getByRole("button", { name: "Page back" }).focus();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Enter");
  assert.equal(await number(), from - 2);
  assert.match(await focused(page), /Page back/);
  await page.locator("#whole").getByRole("button", { name: "Read as text" }).click();
  assert.match(await focused(page), /Show the picture/);
});

test("the place is kept after a plan date, a line and opened words", async (t) => {
  const row = longest(await view());
  const page = await open(t, { at: row.id });
  await page.getByRole("button", { name: "Plan dates" }).first().focus();
  await page.keyboard.press("Enter");
  await page.fill('#small [name="kickoff"]', "2027-02-01");
  await until(({ events }) => events.kickoff === "2027-02-01");
  await frames(page);
  await page.keyboard.press("Escape");
  await frames(page);
  assert.match(await focused(page), /Plan dates/);
  await page.locator("#main .lines .link").first().focus();
  await press(page, "j");
  await frames(page);
  assert.equal(await page.evaluate(() => document.activeElement.closest(".lines") !== null), true);
  await press(page, "/");
  await page.locator("#index").getByRole("button", { name: "Plan dates" }).focus();
  await page.keyboard.press("Enter");
  await page.fill('#small [name="kickoff"]', "2027-02-02");
  await until(({ events }) => events.kickoff === "2027-02-02");
  await frames(page);
  await page.keyboard.press("Escape");
  await frames(page);
  assert.equal(await page.locator("#index").isVisible(), true, "one Escape closes one window");
  assert.match(await focused(page), /Plan dates/);
});

test("the arrow keys work at every width and the skip link hides when it leads nowhere", async (t) => {
  const all = await view();
  const [first, second] = questionsOf(all);
  const page = await open(t, { width: 700, height: 600 });
  await press(page, "ArrowRight");
  await isAt(page, second.id);
  await press(page, "ArrowLeft");
  await isAt(page, first.id);
  assert.equal(await page.locator("#skip").evaluate((one) => one.hidden), false);
  for (const { id } of questionsOf(all)) await post("decide", { id, action: "ask" });
  await post("decide", { ids: all.rows.map((row) => row.id), action: "approve" });
  await reload(page, "");
  assert.equal(await page.locator("#skip").evaluate((one) => one.hidden), true);
  await press(page, "ArrowLeft");
  await isAt(page, all.rows.at(-1).id);
});

// 12 and 13. The end, long answers, fingers

test("the end says first that no plan date is set", async (t) => {
  const all = await view();
  const page = await open(t);
  for (const { id } of questionsOf(all)) await post("decide", { id, action: "ask" });
  await post("decide", { ids: all.rows.map((row) => row.id), action: "approve" });
  await reload(page, "");
  const said = await text(page, ".between .what");
  assert.ok(said.indexOf("No plan date is set") > 0 && said.indexOf("No plan date is set") < said.indexOf("paste this command into a terminal"), said);
  await shot(page, "1440-end-no-dates");
  await page.getByRole("button", { name: "Set the plan dates" }).click();
  await page.fill('#small [name="kickoff"]', "2027-02-01");
  await until(({ events }) => events.kickoff === "2027-02-01");
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".between").textContent.includes("No plan date is set"));
});

test("a long answer scrolls inside and leaves the question in sight", async (t) => {
  const [first] = questionsOf(await view());
  for (const [width, height] of [[1440, 900], [375, 812]]) {
    const page = await open(t, { width, height });
    await post("decide", { id: first.id, action: "answered", answer: { ...ANSWER, text: "We have checked this with our finance team and they agree.\n".repeat(70) } });
    await reload(page, first.id);
    const { dock, title } = await page.evaluate(() => ({ dock: document.querySelector("#dock").getBoundingClientRect().height, title: document.querySelector("h1").getBoundingClientRect().bottom }));
    assert.ok(dock < height * 0.5, `the dock is ${dock} high at ${width}`);
    assert.ok(title < height - dock, "the title is in sight");
    await shot(page, `${width}-long-answer`);
  }
});

test("Save and Cancel stay in sight in a long form", async (t) => {
  const row = longest(await view());
  for (const [width, height] of [[375, 812], [320, 568], [375, 380], [812, 375], [1440, 900]]) {
    const page = await open(t, { width, height, at: row.id });
    await press(page, "c");
    for (const name of ["text", "test", "evidence", "accepted_by"]) {
      await page.locator(`[name="${name}"]`).evaluate((one) => { one.focus(); one.scrollIntoView({ block: "center" }); });
      for (const label of ["Save and approve", "Cancel"]) {
        const box = await choice(page, label).boundingBox();
        assert.ok(box.y >= 0 && box.y + box.height <= height + 1, `${label} at ${width} by ${height} in ${name}: ${box.y}`);
      }
    }
    await shot(page, `${width}x${height}-change`);
  }
});

test("every button has room for a finger on a wide touch screen", async (t) => {
  const { rows } = await view();
  const page = await open(t, { at: longest({ rows }).id, width: 1024, height: 768 });
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
  await cdp.send("Emulation.setEmitTouchEventsForMouse", { enabled: true, configuration: "mobile" });
  const small = () => page.evaluate(() => [...document.querySelectorAll("button, select, summary, label.check")]
    .filter((one) => one.offsetParent && Math.max(one.offsetHeight, parseFloat(getComputedStyle(one, "::after").height) || 0) < 40)
    .map((one) => one.textContent.trim()));
  assert.equal(await page.evaluate(() => matchMedia("(pointer: coarse)").matches), true);
  assert.deepEqual(await small(), []);
  await press(page, "c");
  assert.deepEqual(await small(), []);
});
