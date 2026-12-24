// The cut-outs: what is typed out, which column names stand above a row, and whether every mark can be read.
import assert from "node:assert/strict";
import { test } from "node:test";
import { isAt, open, questionsOf, shot, view } from "./deal.mjs";

globalThis.matchMedia = () => ({ matches: false });
globalThis.document = { createElement: () => { throw new Error("The rules do not draw."); } };
const WEB = "../../src/request_to_launch/web";
const { namesOf, part, typedLines } = await import(`${WEB}/crop.js`);
const { across } = await import(`${WEB}/sides.js`);

const ROW = [[0.12, 0.3, 0.4, 0.32], [0.6, 0.3, 0.7, 0.32]];
const strip = (doc, page, quotes, changes = {}) => ({ doc, page, quote: quotes.join(" / "), quotes, marks: ROW, money: [], top: 0.28, bottom: 0.34, near: [0.29, 0.33], sides: [0.12, 0.88], tall: 1.3, head: null, ...changes });
const typed = (...quotes) => typedLines(strip("contract", 1, quotes));

test("every row of a table is typed on a line of its own, with a comma between its cells", () => {
  assert.deepEqual(typed("Setup $165.00 40 $6,600.00 Data Migration $ 150.00 40 $6,000.00"), ["Setup, $165.00, 40, $6,600.00", "Data Migration, $150.00, 40, $6,000.00"]);
  assert.deepEqual(typed("Yearly Fee   $ Included in the license   -   $ Included in the license"), ["Yearly Fee, Included in the license, -, Included in the license"]);
  const joined = strip("contract", 1, ["Customization $ 165.00 20 $3,300.00"], { marks: [[0.1, 0.3, 0.9, 0.32]], head: [0.1, 0.13] });
  assert.deepEqual(typedLines(joined), ["Customization, $165.00, 20, $3,300.00"]);
  assert.deepEqual(typed("Support $5.00", "Hosting $6.00"), ["Support, $5.00", "Hosting, $6.00"]);
});

test("the cells the reading found decide where a row and a cell end", () => {
  const known = (rows) => typedLines({ ...strip("contract", 1, ["as it stands"]), rows: [rows] });
  assert.deepEqual(known([["Support (Per Hour)", "$ included in the license", "included in the license"]]), ["Support (Per Hour), included in the license, included in the license"]);
  assert.deepEqual(known([["Support", "$6,798.00"], ["Year 2 Total", "$23,344.95"]]), ["Support, $6,798.00", "Year 2 Total, $23,344.95"]);
  assert.deepEqual(known([["Yearly Fee", "$", "$"]]), ["Yearly Fee, (no amount)"]);
});

test("an empty price table says that it has no amounts", () => {
  assert.deepEqual(typed("$ $ $ $ $ $ Subtotal $"), ["(no amount)", "Subtotal, (no amount)"]);
  assert.deepEqual(typed("$- - $- $- - $-"), ["(no amount)"]);
});

test("running words are typed exactly as they are printed", () => {
  const prose = strip("contract", 1, ["Storage costs $300 for each block of 100 GB. The $200 City fee - if any - stays."], { marks: [[0.1, 0.3, 0.9, 0.32], [0.1, 0.33, 0.5, 0.35]] });
  assert.deepEqual(typedLines(prose), prose.quotes);
});

test("column names are added only when the cut-out starts below them", () => {
  const area = { top: 0.28, height: 0.06, x: 0.1, width: 0.8 };
  assert.equal(namesOf(strip("contract", 1, ["x"]), area), null);
  assert.equal(namesOf(strip("contract", 1, ["x"], { head: [0.28, 0.3] }), area), null, "they are in the cut-out");
  const names = namesOf(strip("contract", 1, ["x"], { head: [0.1, 0.13] }), area);
  assert.deepEqual([names.x, names.width], [0.1, 0.8], "the columns stand under their names");
});

test("a table's head begins a hair inside its color, so the line above it never shows", () => {
  const isInside = ({ top, height }, end) => top > 0.1 && top < 0.102 && Math.abs(top + height - end) < 1e-9;
  const apart = strip("contract", 1, ["x"], { head: [0.1, 0.13] });
  assert.ok(isInside(namesOf(apart, part(apart, false)), 0.13), "shown on its own");
  const joined = strip("contract", 1, ["x"], { top: 0.1, near: [0.1, 0.33], head: [0.1, 0.13] });
  assert.ok(isInside(part(joined, false), 0.34) && isInside(part(joined, true), 0.33), "shown with the rows below it");
  assert.equal(part(apart, false).top, 0.28, "any other cut stays where it is");
});

test("no line is cut off at the side, on a phone or on a desk", () => {
  const one = strip("contract", 1, ["x"], { marks: [[0.5, 0.3, 0.7, 0.32]], sides: [0.05, 0.95] });
  for (const isPhone of [true, false]) {
    const { x, width } = part(one, isPhone);
    assert.ok(x < 0.05 && x + width > 0.95);
  }
  assert.deepEqual([part({ ...one, top: 0.02 }, false).x, part({ ...one, top: 0.02 }, false).width], [0, 1], "a stamp at the top of the page stays whole");
});

test("a row the contract prints as well is shown from the contract, and never beside its own copy", () => {
  const [rule, offered, own, large] = [strip("contract", 14, ["No pay without a written agreement"]), strip("proposal", 66, ["Data Migration   $ 150.00   40   $ 6,000.00"]),
    strip("contract", 59, ["Data Migration $ 150.00 40 $6,000.00"]), strip("contract", 60, ["Public Portal 10,000 Views Per Month $4,200.00 1 $4,200.00"])];
  const facing = (...strips) => [across(strips).a, across(strips).b].map(([one]) => one.page);
  assert.deepEqual(facing(rule, offered, own), [14, 59]);
  assert.deepEqual(across([rule, offered, own]).rest, [offered]);
  assert.deepEqual(facing(own, offered, large), [59, 60]);
  assert.deepEqual(facing(own, offered), [59, 66], "the copy is better than nothing");
});

/** Goes to a question and waits until it is on the screen. */
async function goTo(page, { id, title }) {
  await page.evaluate((to) => { location.hash = to; }, id);
  await isAt(page, id);
  await page.waitForFunction((want) => document.querySelector("h1").textContent.replace(/\s+/g, " ") === want.replace(/\s+/g, " "), title);
}

/** Every cut-out on the screen with small marked words and nothing typed out below it. */
const unreadable = (page) => page.evaluate(() => [...document.querySelectorAll(".sheet")].flatMap((sheet) => {
  const cut = sheet.querySelector(".cut:has(.marks)");
  const heights = [...cut.querySelectorAll(".mark")].map((mark) => mark.getBoundingClientRect().height);
  const isTyped = sheet.querySelector(".typed")?.offsetHeight > 0;
  return !isTyped && heights.length && Math.max(...heights) < 11 ? [`${sheet.querySelector("figcaption").innerText}: ${Math.max(...heights)}`] : [];
}));

for (const [width, height] of [[375, 812], [768, 1024], [1440, 900]]) {
  test(`the marked words of every question can be read at ${width} wide`, async (t) => {
    const page = await open(t, { width, height });
    for (const question of questionsOf(await view())) {
      await goTo(page, question);
      assert.deepEqual(await unreadable(page), [], question.id);
    }
  });
}

test("words of a page that is a picture are always typed out", async (t) => {
  const all = await view();
  const one = questionsOf(all).find((p) => p.strips.some((strip) => strip.copied));
  if (!one) return t.skip("This deal has no such page.");
  const page = await open(t, { at: one.id });
  const missing = await page.evaluate(() => [...document.querySelectorAll(".sheet:has(small)")].filter((sheet) => !sheet.querySelector(".typed")?.offsetHeight).length);
  assert.equal(missing, 0);
  return undefined;
});

/** Darkest and brightest ink inside the widest mark of the first page, as the browser paints it. */
async function inkUnder(page) {
  const box = await page.evaluate(() => [...document.querySelector(".cut:has(.marks)").querySelectorAll(".mark")]
    .map((mark) => mark.getBoundingClientRect()).toSorted((one, other) => other.width - one.width)
    .map(({ x, y, width, height }) => ({ x, y, width, height }))[0]);
  const png = (await page.screenshot({ clip: box })).toString("base64");
  return page.evaluate(async (data) => {
    const image = new Image();
    image.src = `data:image/png;base64,${data}`;
    await image.decode();
    const canvas = Object.assign(document.createElement("canvas"), { width: image.width, height: image.height });
    const pen = canvas.getContext("2d");
    pen.drawImage(image, 0, 0);
    const { data: dots } = pen.getImageData(0, 0, image.width, image.height);
    const light = Array.from({ length: dots.length / 4 }, (_, i) => (dots[i * 4] + dots[i * 4 + 1] + dots[i * 4 + 2]) / 3);
    return { dark: Math.min(...light), bright: Math.max(...light) };
  }, png);
}

for (const colorScheme of ["dark", "light"]) {
  test(`a ${colorScheme} high-contrast theme leaves the marked words readable and the ticks in sight`, async (t) => {
    const all = await view();
    const page = await open(t, { at: questionsOf(all).find((p) => p.strips.some((x) => x.marks.length)).id });
    await page.emulateMedia({ forcedColors: "active", colorScheme, reducedMotion: "reduce" });
    await page.waitForFunction(() => document.querySelector(".cut:has(.marks) img").complete);
    await shot(page, `contrast-${colorScheme}`);
    const { dark, bright } = await inkUnder(page);
    assert.ok(bright - dark > 90, `the words stand out from the mark: ${dark} to ${bright}`);
    const hidden = await page.evaluate(() => {
      const back = getComputedStyle(document.body).backgroundColor;
      return [...document.querySelectorAll(".tick")].filter((tick) => {
        const { backgroundColor, borderTopColor, borderTopWidth } = getComputedStyle(tick, "::before");
        return backgroundColor === back && (borderTopWidth === "0px" || borderTopColor === back);
      }).length;
    });
    assert.equal(hidden, 0, "every tick has a color of its own");
    const colors = await page.evaluate(() => [".tick.clash:not(.here)", ".tick:not(.clash, .here)"].map((name) => {
      const tick = document.querySelector(name);
      return tick && getComputedStyle(tick, "::before").backgroundColor;
    }));
    if (colors.every(Boolean)) assert.notEqual(...colors, "a tick for pages that disagree can be told apart");
  });
}

test("the red but keeps away from the brackets", async (t) => {
  const page = await open(t);
  for (const question of questionsOf(await view()).filter((p) => p.kind === "conflict")) {
    await goTo(page, question);
    const room = await page.evaluate(() => {
      const but = document.querySelector(".clash .fold span");
      if (!but) return [];
      const words = document.createRange();
      words.selectNodeContents(but);
      const [text, HOOK] = [words.getBoundingClientRect(), 10]; // px from the page to the end of a bracket
      const [left, right] = [...document.querySelectorAll(".clash .leaf")].map((leaf) => leaf.getBoundingClientRect());
      return [text.left - left.right - HOOK, right.left - HOOK - text.right];
    });
    assert.ok(room.every((gap) => gap >= 7), `${question.id}: ${room}`);
  }
});
