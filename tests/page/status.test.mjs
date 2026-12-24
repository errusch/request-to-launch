// The weekly status: one Friday at a time, and never more than was known on that day.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { frames } from "./behavior-tools.mjs";
import { open, shot, text } from "./deal.mjs";

const { AXE } = process.env;
const DEAL = process.env.DEAL ?? join(import.meta.dirname, "..", "..", "deals", "cooper-city");
const { weeks, jobs, steps, label } = JSON.parse(readFileSync(join(DEAL, "history.json"), "utf8"));
const [FIRST, LAST] = [weeks[0], weeks.at(-1)];
const HARD = weeks.findIndex(({ ends }) => ends === "2026-01-09");
const status = (t, at, options) => open(t, { path: "status.html", at, ...options });
const headline = (page) => text(page, "h1");
const names = (page, selector) => page.locator(selector).allInnerTexts();
const press = async (page, name) => { await page.getByRole("button", { name }).click(); await frames(page); };

test("the newest week comes first, and every week has its own address", async (t) => {
  const page = await status(t, "");
  assert.equal(await headline(page), LAST.headline);
  await press(page, "Previous week");
  assert.equal(await headline(page), weeks.at(-2).headline);
  assert.equal(await page.evaluate(() => location.hash), `#${weeks.at(-2).ends}`);
  await page.evaluate((to) => { location.hash = to; }, weeks[HARD].ends);
  await page.locator("h1", { hasText: weeks[HARD].headline }).waitFor();
  assert.match(await page.title(), /^At risk, week ending January 9, 2026\./);
  await shot(page, "status");
});

test("the title line names the deal and the label of its record", async (t) => {
  const page = await status(t, "");
  const { title, customer } = await page.evaluate(async () => (await fetch("api/launch")).json());
  assert.equal(await text(page, "#bar p"), `${title} ${customer} · ${label}`);
  await page.route("**/api/launch", async (route) => route.fulfill({ json: { ...(await (await route.fetch()).json()), label: null } }));
  await page.reload();
  await page.waitForSelector("h1");
  assert.equal(await text(page, "#bar p"), `${title} ${customer}`);
});

test("a launch nobody kept the invoices of says nothing about money", async (t) => {
  const page = await status(t, "");
  assert.match(await text(page, ".figures"), /invoiced/);
  const without = (view) => ({ ...view, weeks: view.weeks.map((week) => ({ ...week, invoiced: null, agreed: null })) });
  await page.route("**/api/launch", async (route) => route.fulfill({ json: without(await (await route.fetch()).json()) }));
  await page.reload();
  await page.waitForSelector("h1");
  assert.doesNotMatch(await text(page, "#main"), /invoiced|null/);
});

test("on a phone the invoices are below the map, because the numbers above it have no room for them", async (t) => {
  const said = /\$44,465\.00 of the \$44,465\.00 agreed for the first year has been invoiced\./;
  const wide = await status(t, "");
  assert.doesNotMatch(await text(wide, ".said"), said);
  const phone = await status(t, "", { width: 390, height: 664 });
  assert.doesNotMatch(await text(phone, ".figures"), /invoiced/);
  assert.match(await text(phone, ".said"), said);
});

test("the arrow keys go from week to week and stop at both ends", async (t) => {
  const page = await status(t, weeks[1].ends);
  await page.keyboard.press("ArrowLeft");
  await page.keyboard.press("ArrowLeft");
  assert.equal(await headline(page), FIRST.headline);
  assert.ok(await page.getByRole("button", { name: "Previous week" }).isDisabled());
  await page.keyboard.press("ArrowRight");
  assert.equal(await headline(page), weeks[1].headline);
});

test("a button that can go no further hands the focus to the other one", async (t) => {
  const page = await status(t, weeks[1].ends);
  await page.getByRole("button", { name: "Previous week" }).focus();
  await page.keyboard.press("Enter");
  assert.equal(await page.evaluate(() => document.activeElement.textContent), "Next week");
});

test("a week shows nothing that happened after its Friday", async (t) => {
  const page = await status(t, FIRST.ends);
  for (const week of weeks) {
    const ahead = await page.evaluate(() => {
      const today = document.querySelector(".today i").getBoundingClientRect().right;
      const marks = [...document.querySelectorAll(".row :is(.line, .dot, .miss):not(.ahead), .steps .over")];
      return marks.filter((node) => node.getBoundingClientRect().left > today + 1).length;
    });
    assert.equal(ahead, 0, week.ends);
    const colored = await page.locator(".strip a:not(.later)").count();
    assert.equal(colored, weeks.indexOf(week) + 1);
    await page.keyboard.press("ArrowRight");
  }
});

test("a date that is moved later still shows the old one in the weeks before", async (t) => {
  const page = await status(t, weeks[HARD].ends);
  const live = page.locator(".step", { hasText: "Go-live" });
  assert.equal(await live.innerText().then((said) => said.replaceAll("\n", " ")), "Go-live Feb 2");
  await press(page, "Next week");
  assert.equal(await live.innerText().then((said) => said.replaceAll("\n", " ")), "Go-live Feb 10 plan Feb 2");
  assert.equal(steps.find(({ id }) => id === "go_live").planned, "2026-02-02");
});

test("the map, the number at the top and the list count the same", async (t) => {
  const page = await status(t, FIRST.ends);
  await page.locator(".listing summary").click();
  for (const week of weeks) {
    const [own, stages] = [await text(page, ".figures dd"), await names(page, ".stage .what span")];
    const inMap = stages.reduce((sum, said) => sum + Number(said.split(" ")[0]), 0);
    const inList = (await names(page, "td:last-child")).filter((said) => said.startsWith("Passed")).length;
    assert.deepEqual([own, inList], [`${inMap} of ${jobs.length}`, inMap], week.ends);
    await page.keyboard.press("ArrowRight");
  }
});

test("the frame around the chosen week is never covered by a word", async (t) => {
  for (const width of [768, 1100, 1440]) {
    const page = await status(t, "", { width });
    for (const { ends } of weeks) {
      await page.evaluate((to) => { location.hash = to; }, ends);
      await page.locator("h1", { hasText: weeks.find((week) => week.ends === ends).headline }).waitFor();
      const covered = await page.evaluate(() => {
        const week = document.querySelector('.strip [aria-current="date"]').getBoundingClientRect();
        return [...document.querySelectorAll(".strip span")].filter((word) => {
          const { left, right } = word.getBoundingClientRect();
          return right > week.left - 4 && left < week.right + 4;
        }).map((word) => word.textContent);
      });
      assert.deepEqual(covered, [], `${ends} at ${width}`);
    }
  }
});

/** Laptops, a tablet upright, and phones with the bars of their browser showing. */
const SCREENS = [[1920, 970], [1440, 789], [1366, 650], [1280, 720], [1025, 700], [900, 800], [768, 954], [390, 664], [375, 553]];

for (const [width, height] of SCREENS) {
  test(`the launch plays on one screen of ${width} by ${height}, and nothing on it moves`, async (t) => {
    const page = await status(t, FIRST.ends, { width, height });
    const places = [];
    for (const { ends, headline: said } of weeks) {
      await page.evaluate((to) => { location.hash = to; }, ends);
      await page.locator("h1", { hasText: said }).waitFor();
      const { bottom, top, tops, next, chart } = await page.evaluate(() => {
        const box = (node) => node.getBoundingClientRect();
        const parts = [...document.querySelectorAll("h1, .figures > div, .chart, .plot, .plot .row, .axis")];
        return { top: box(document.querySelector(".weeks")).top, bottom: box(document.querySelector(".plot")).bottom, chart: box(document.querySelector(".chart")),
          tops: parts.map((node) => `${Math.round(box(node).left)} ${Math.round(box(node).top)}`).join(", "), next: box(document.querySelector(".detail")).top };
      });
      assert.ok(top >= 0 && bottom <= height, `${ends}: the map ends at ${Math.round(bottom)}`);
      assert.ok(next >= bottom, `${ends}: the details begin at ${next}`);
      assert.ok(chart.top >= 0 && chart.bottom <= height && chart.width >= 150 && chart.height >= 50, `${ends}: the chart is ${JSON.stringify(chart)}`);
      places.push(tops);
    }
    assert.equal(new Set(places).size, 1, "something moves from week to week");
    await shot(page, `one-screen-${width}`);
  });
}

test("the text of a week stays easy to read", async (t) => {
  for (const width of [1025, 1100, 1280, 1440]) {
    const page = await status(t, "", { width });
    for (const { ends, headline: said } of weeks) {
      await page.evaluate((to) => { location.hash = to; }, ends);
      await page.locator("h1", { hasText: said }).waitFor();
      const long = await page.evaluate(() => {
        const text = document.querySelector(".said p");
        const range = document.createRange();
        range.selectNodeContents(text);
        const lines = new Set([...range.getClientRects()].map(({ top }) => Math.round(top))).size;
        return lines > 2 ? text.textContent.length / lines : 0;
      });
      assert.ok(long < 80, `${ends} at ${width}: ${long} letters on a line`);
    }
  }
});

test("the launch can be played, paused and played on", async (t) => {
  const page = await status(t, LAST.ends);
  await press(page, "Play all weeks");
  assert.equal(await headline(page), FIRST.headline);
  await page.locator("h1", { hasText: weeks[1].headline }).waitFor();
  assert.equal(await page.evaluate(() => document.activeElement.textContent), "Pause", "the button keeps the focus while the weeks go by");
  await press(page, "Pause");
  const at = await headline(page);
  await page.waitForTimeout(1200);
  assert.equal(await headline(page), at);
  await press(page, "Play from here");
  assert.equal(await headline(page), at);
  assert.equal(await page.getByRole("button", { name: "Pause" }).count(), 1);
});

test("playing goes back up to the map, and a pause leaves the details of that week below it", async (t) => {
  const page = await status(t, LAST.ends, { height: 720 });
  const down = () => page.evaluate(() => { scrollTo(0, document.body.scrollHeight); return scrollY; });
  assert.ok(await down() > 200);
  assert.ok(await page.getByRole("button", { name: "Play all weeks" }).evaluate((node) => node.getBoundingClientRect().top >= 0), "the buttons stay in reach");
  await press(page, "Play all weeks");
  assert.equal(await page.evaluate(() => scrollY), 0);
  await press(page, "Pause");
  assert.equal(await headline(page), FIRST.headline);
  assert.equal(await text(page, ".said p"), FIRST.detail);
  assert.ok(await down() > 200);
});

test("what gets the focus is never behind the line with the buttons", async (t) => {
  const page = await status(t, weeks[HARD].ends, { height: 720 });
  await page.evaluate(() => scrollTo(0, document.body.scrollHeight));
  await page.locator(".listing summary").focus();
  for (let i = 0; i < 12; i += 1) {
    await page.keyboard.press("Shift+Tab");
    const [top, nav] = await page.evaluate(() => [document.activeElement.getBoundingClientRect().top, document.querySelector(".weeks").getBoundingClientRect().bottom]);
    if (await page.evaluate(() => !document.activeElement.closest(".detail"))) break;
    assert.ok(top >= nav, `${await page.evaluate(() => document.activeElement.textContent)} at ${Math.round(top)}, the line ends at ${Math.round(nav)}`);
  }
});

test("a week with a new status stays longer than the others", async (t) => {
  const page = await status(t, LAST.ends);
  await page.clock.install();
  await press(page, "Play all weeks");
  const seen = [];
  for (let i = 0; i < 400 && (await headline(page)) !== LAST.headline; i += 1) {
    seen.push(await headline(page));
    await page.clock.runFor(100);
  }
  const stays = weeks.slice(0, -1).map(({ headline: said }) => seen.filter((one) => one === said).length);
  const isNew = (i) => weeks[i].state !== weeks[i - 1]?.state;
  assert.ok(stays.every((count, i) => (isNew(i) ? count > 15 : count > 5 && count < 12)), stays.join(" "));
  assert.equal(await page.getByRole("button", { name: "Play all weeks" }).count(), 1);
});

test("the numbers at the top are the ones in the details", async (t) => {
  const page = await status(t, weeks[HARD].ends);
  assert.deepEqual((await names(page, ".figures dd:not(.note)")).map((said) => said.trim()), ["39 of 45", "2", "0", "1", "$36,340.00"]);
  assert.deepEqual(await page.locator(".figures dt").evaluateAll((all) => all.map((node) => node.textContent)),
    ["requirements passed", "decisions needed", "open questions", "open defect", "invoiced"]);
  assert.match(await text(page, ".figures"), /first plan: 40[^]*by January 13[^]*of \$42,365\.00/);
  await page.keyboard.press("ArrowRight");
  assert.deepEqual(await names(page, ".figures .changed dd:not(.note)"), ["42 of 45", "1"]);
});

test("the chart of the passed requirements stands beside the numbers and grows from week to week", async (t) => {
  const page = await status(t, weeks[HARD].ends);
  assert.deepEqual([await page.locator(".lead .chart").count(), await page.locator(".detail .chart").count()], [1, 0]);
  const points = async () => (await page.locator(".lead .chart .passed").getAttribute("points")).split(" ").length;
  assert.equal(await points(), HARD + 1);
  assert.equal(await text(page, ".chart > b"), "39 passed");
  await page.keyboard.press("ArrowRight");
  assert.equal(await points(), HARD + 2);
  assert.equal(await text(page, ".chart > b"), "42 passed");
});

test("a line says its requirement and where it stands", async (t) => {
  const page = await status(t, weeks[HARD].ends);
  const name = page.locator(".row .name");
  assert.equal(await name.innerText(), "Move existing records into the new system");
  await name.hover();
  assert.match(await text(page, ".plot .tip"), /Move existing records into the new system\s+A check failed January 8 and waits for its fix\. It is due January 9\. Technical engineer\./);
  await page.locator(".chart").hover({ position: { x: 5, y: 40 } });
  assert.match(await text(page, ".chart .tip"), /Sep 5\s+0 passed, 0 in the first plan/);
});

test("a requirement leads to its pages, and the pages lead back", async (t) => {
  const page = await status(t, weeks[HARD].ends);
  await page.locator(".due").getByRole("link", { name: "Move existing records into the new system" }).click();
  await page.locator("h1", { hasText: "Move existing records into the new system" }).waitFor();
  await page.getByRole("link", { name: "Weekly status" }).click();
  await page.locator("h1", { hasText: LAST.headline }).waitFor();
});

test("a question that nothing waits for is open without a date", async (t) => {
  const page = await open(t);
  let asked;
  await page.route("**/api/launch", async (route) => {
    const launch = await (await route.fetch()).json();
    [asked] = launch.weeks[0].questions;
    asked.due = null;
    await route.fulfill({ json: launch });
  });
  await page.goto(`${page.url().split("#")[0]}status.html#${FIRST.ends}`);
  await page.locator("h1", { hasText: FIRST.headline }).waitFor();
  const said = await page.locator(".rest li", { hasText: `(${asked.id})` }).textContent();
  assert.ok(said.endsWith(`${asked.who}, nothing waits for it`), said);
});

test("a deal that has not started says so", async (t) => {
  const page = await open(t, { expected: /404/ });
  await page.route("**/api/launch", (route) => route.fulfill({ status: 404, json: { error: "history.json is missing" } }));
  await page.goto(`${page.url().split("#")[0]}status.html`);
  assert.equal(await text(page, ".nothing"), "This deal has no launch record yet. Open its requirements");
});

/** Words that lie on other words or run into them, a line through or right beside a word, dates off their line, and anything that sticks out of the window. */
const faults = (page) => page.evaluate(() => {
  const ROOM = 3; // pixels between two words, and between a word and the line for the chosen day
  const shown = (selector) => [...document.querySelectorAll(selector)].map((node) => [node.textContent, node.getBoundingClientRect()]).filter(([, box]) => box.width);
  const touch = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const pairs = (list) => list.flatMap(([said, box], i) => list.slice(i + 1).filter(([, other]) => touch(box, other)).map(([other]) => `${said} lies on ${other}`));
  const named = [...document.querySelectorAll(".name")].filter((node) => node.offsetWidth).map((node) => {
    const range = document.createRange();
    range.selectNodeContents(node);
    const [{ left, right, top, bottom }, room] = [range.getBoundingClientRect(), node.getBoundingClientRect()];
    // Only what can be seen: a long name ends in dots. A line right below the letters would look like an underline.
    return [node.textContent, { left: Math.max(left, room.left), right: Math.min(right, room.right), top: top + 2, bottom: bottom + 1 }];
  });
  const lettersOf = (node) => { const range = document.createRange(); range.selectNodeContents(node.firstChild); return range.getBoundingClientRect(); };
  const words = (selector) => [...document.querySelectorAll(selector)].filter((node) => node.offsetWidth).map((node) => {
    const { left, right, top, bottom } = lettersOf(node);
    return [node.textContent, { left: left - ROOM / 2, right: right + ROOM / 2, top, bottom }];
  });
  const today = document.querySelector(".today i").getBoundingClientRect();
  const beside = [...document.querySelectorAll(".step b, .step span")].filter((node) => {
    const letters = lettersOf(node);
    // A date has the color of the page behind it, a little wider than the word. That part of the line is hidden.
    const cover = [node.parentElement, node].find((one) => getComputedStyle(one).backgroundColor !== "rgba(0, 0, 0, 0)").getBoundingClientRect();
    const seen = [[today.left, Math.min(today.right, cover.left)], [Math.max(today.left, cover.right), today.right]].filter(([from, to]) => to - from > 0.1);
    return seen.some(([from, to]) => to > letters.left - ROOM + 0.1 && from < letters.right + ROOM - 0.1);
  }).map((node) => `the line for the day runs right beside: ${node.textContent}`);
  const middles = [...document.querySelectorAll(".steps .dot, .steps .line")].map((mark) => mark.getBoundingClientRect()).map(({ top, bottom }) => (top + bottom) / 2);
  const uneven = Math.max(...middles) - Math.min(...middles) > 0.6 ? ["the dots of the big dates are not on their line"] : [];
  // The label of the chart stands on the page's own color, so a line behind it would end in the middle.
  const [board, label] = [document.querySelector(".chart svg"), document.querySelector(".chart > b")];
  const [area, letters, { width: weeks, height: all }] = [board.getBoundingClientRect(), lettersOf(label), board.viewBox.baseVal];
  const steps = (line) => [...line.points].flatMap(({ x, y }, i, spots) => Array.from({ length: 20 }, (_, n) => {
    const to = spots[i + 1] ?? { x, y };
    return [area.left + ((x + ((to.x - x) * n) / 20) / weeks) * area.width, area.top + ((y + ((to.y - y) * n) / 20) / all) * area.height];
  }));
  const drawn = [...board.querySelectorAll("polyline")].filter((line) => steps(line).some(([x, y]) => x > letters.left - 1 && x < letters.right + 1 && y > letters.top + 1 && y < letters.bottom - 1))
    .map((line) => `the ${line.getAttribute("class")} line runs through: ${label.textContent}`);
  const crossed = named.flatMap(([said, box]) => shown(".row i").filter(([, line]) => touch(box, line)).slice(0, 1).map(() => `a line runs through: ${said}`));
  const out = shown("main *").filter(([, box]) => box.right > innerWidth + 1 || box.left < -1).map(([said]) => `sticks out: ${said}`);
  return [...pairs(words(".step b, .step span")), ...pairs(words(".month")), ...pairs(shown(".name")), ...pairs(words(".figures dd")), ...pairs(shown(".chart > b, .chart > .first")), ...drawn, ...crossed, ...beside, ...uneven,
    ...named.flatMap(([said, box]) => shown(".work .what > *").filter(([, label]) => touch(box, label)).map(([label]) => `${said} lies on ${label}`)), ...out];
});

for (const [width, height] of [[1440, 900], [1366, 650], [1040, 660], [820, 900], [768, 900], [390, 664], [320, 664]]) {
  test(`every week fits at a width of ${width}`, async (t) => {
    const page = await status(t, FIRST.ends, { width, height });
    for (const week of weeks) {
      assert.deepEqual(await faults(page), [], week.ends);
      await page.keyboard.press("ArrowRight");
    }
    const lines = await page.locator(".weeks p > *").evaluateAll((parts) => parts.map((part) => { const range = document.createRange(); range.selectNodeContents(part); return new Set([...range.getClientRects()].filter((box) => box.width > 1).map((box) => Math.round(box.top / 6))).size; }));
    assert.ok(lines.every((count) => count <= 1), `the status and the date stay on one line each: ${lines}`);
    await shot(page, `status-${width}`);
  });

  test(`the status can be used without seeing it at a width of ${width}`, { skip: !AXE }, async (t) => {
    const page = await status(t, weeks[HARD].ends, { width, height });
    await page.locator(".listing summary").click();
    await page.evaluate(() => scrollTo(0, 0));
    await page.evaluate(readFileSync(AXE, "utf8"));
    const found = await page.evaluate(() => axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] })
      .then(({ violations }) => violations.map((v) => `${v.id}: ${v.nodes.slice(0, 3).map((n) => `${n.target} ${n.failureSummary.split("\n")[1] ?? ""}`).join(" | ")}`)));
    assert.deepEqual(found, []);
  });
}
