// Cut-outs of the real pages. The quoted words are marked, and the rows that clash get a bracket.

import { h } from "./dom.js";

// Shares of the page
const SIDE = 0.03; // room beside the marks
const LEAST = 0.82; // a cut-out is never narrower
const EDGE = 0.015; // paper to show beside the words
const OUTER = 0.06; // the margin at the top and the bottom
const MARGIN = 0.09; // where a cut-out starts on most pages
const SAME_BRACE = 0.02; // rows closer than this share one bracket
const TOUCHING = 0.003;
const HAIR = 0.0012; // a table's colored head is cut this far down, or the line above it shows on a half pixel
const SMALL = 11; // px. Lower lines than this get their words typed out below

export const phone = matchMedia("(max-width: 45rem)");

const share = (n) => `${(n * 100).toFixed(3)}%`;
const least = (boxes, side) => Math.min(...boxes.map((box) => box[side]));
const most = (boxes, side) => Math.max(...boxes.map((box) => box[side]));

/** The part of the page to show: the marked words with the lines around them, as wide as the words of the page. */
export function part(strip, isPhone) {
  const [from, bottom] = isPhone ? strip.near : [strip.top, strip.bottom];
  const top = from === strip.head?.[0] ? from + HAIR : from;
  const [boxes, height] = [[...strip.marks, ...strip.money], bottom - top];
  if (!boxes.length) return { top, height, x: 0.04, width: 0.92 };
  if (top < OUTER || bottom > 1 - OUTER) return { top, height, x: 0, width: 1 }; // stamps and page numbers reach farther out
  const x = Math.max(0, Math.min(least(boxes, 0) - SIDE, MARGIN, strip.sides[0] - EDGE));
  return { top, height, x, width: Math.min(1, Math.max(most(boxes, 2) + SIDE, strip.sides[1] + EDGE, x + LEAST)) - x };
}

/** The column names of a table, when they stand farther up the page than the cut-out begins. Same width, same columns. */
export function namesOf(strip, area) {
  if (!strip.head || area.top < strip.head[1] - TOUCHING) return null;
  const top = strip.head[0] + HAIR;
  return { ...area, top, height: strip.head[1] - top };
}

const place = (box, area) => ({
  left: share((box[0] - area.x) / area.width), top: share((box[1] - area.top) / area.height),
  width: share((box[2] - box[0]) / area.width), height: share((box[3] - box[1]) / area.height),
});

/** The marks on a page. The amounts of a sum also get a frame. */
export function marksOn(strip, area) {
  return h("div", { class: "marks" },
    strip.marks.map((box, i) => h("span", { class: "mark", style: { ...place(box, area), "--i": Math.min(i, 8) } })),
    strip.money.map((box) => h("span", { class: "money", style: place(box, area) })));
}

const overlap = (a, b) => Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
const sameLine = (a, b) => overlap(a, b) > 0.5 * Math.min(a[3] - a[1], b[3] - b[1]);

/** Running words, as opposed to a table where several marks sit side by side. */
export const isProse = (strip) => !strip.marks.some((a, i) => strip.marks.some((b, k) => k > i && sameLine(a, b)));

const ENDS_IN_AMOUNT = /\$[\s\d,.-]*$/;
/** Whether the marks are cells of a table. The cells of one row can also touch and make one long mark. */
const isRow = (strip) => !isProse(strip) || (Boolean(strip.head) && ENDS_IN_AMOUNT.test(strip.quote));

/** Top and bottom of the rows a bracket goes around: the amounts if there are any, else the marked words. */
export function braced(strip) {
  const boxes = [...(strip.money.length ? strip.money : strip.marks)].sort((a, b) => a[1] - b[1]);
  return boxes.reduce((rows, [, top, , bottom]) => {
    const last = rows.at(-1);
    return last && top - last[1] < SAME_BRACE ? [...rows.slice(0, -1), [last[0], Math.max(last[1], bottom)]] : [...rows, [top, bottom]];
  }, []);
}

function braces(strip, area) {
  return braced(strip).map(([top, bottom]) => h("span", {
    class: "brace", style: { top: share((top - area.top) / area.height), height: share((bottom - top) / area.height) },
  }));
}

const BLANK_CELLS = /(?<!\S)\$-?(?:\s+(?:\$-?|-))+(?=\s+[^\d\s]|$)|(?<!\S)\$-?$/g;
const ROW_END = /(\$\s*\d[\d,.]*|\(no amount\))\s+(?=\p{Lu}\p{L})/gu;

// A comma goes between the cells of a row: at a wide gap, before and after an amount, and at a dollar sign before words.
const CELLS = [[/\s{3,}/g, ", "], [/\$\s+(?=\d)/g, "$"], [/,?\s+\$\s*(?=\p{L})/gu, ", "], [/,?\s+(?=\$\d|\(no amount\))/g, ", "],
  [/(\$\d[\d,.]*\d),?\s+(?=\d)/g, "$1, "], [/,?\s+-(?=,)/g, ", -"]];
const withCommas = (row) => CELLS.reduce((text, [from, to]) => text.replace(from, to), row);

/** The marked words as lines of text. Rows of a table get a line each, and cells with only a dollar sign say so.
 *  The reading knows the cells of most tables. For the others the amounts show where a row ends. */
export function typedLines(strip) {
  const quotes = (strip.quotes ?? [strip.quote]).filter(Boolean);
  return quotes.flatMap((quote, i) => {
    const rows = strip.rows?.[i] ?? [];
    const words = (rows.map((row) => row.join("   ")).join("\n") || quote.trim()).replace(BLANK_CELLS, "(no amount)");
    if (!rows.length && !isRow(strip)) return [words];
    return (rows.length ? words : words.replace(ROW_END, "$1\n")).split("\n").map(withCommas);
  });
}

/** How tall the marked letters are for a cut-out one dot wide. In a table the smallest ones count. */
function lineOf(strip, area) {
  const lines = strip.marks.map((box) => box[3] - box[1]).sort((a, b) => a - b);
  return (lines[isRow(strip) ? 0 : lines.length >> 1] * strip.tall) / area.width;
}

export const address = (strip) => `pages/${strip.doc}-${strip.page}.webp`;

function picture(strip, area, alt) {
  const here = ({ target }) => target.classList.add("here"); // the marks wait for it
  return h("img", {
    src: address(strip), alt, decoding: "async", onload: here, onerror: here,
    style: { width: share(1 / area.width), left: share(-area.x / area.width), top: share(-area.top / area.height) },
  });
}

const shapeOf = (strip, area) => ({ "aspect-ratio": `${area.width} / ${(area.height * strip.tall).toFixed(4)}` });

/** One cut-out with its name above it. ``room`` knows the names of the documents and how to open a whole page. */
export function sheet(strip, room, { brace = false } = {}) {
  const area = part(strip, phone.matches);
  const paper = room.label(strip.doc);
  const name = `${paper}, page ${strip.page}`;
  const open = () => room.open(strip);
  const names = namesOf(strip, area);
  const lines = typedLines(strip);
  const said = lines.length ? `The marked words are: ${lines.join(" / ")}` : "Nothing is marked on it.";
  const isTyped = strip.copied || !strip.marks.length; // else checkSizes looks how small the letters are
  return h("figure", { class: "sheet" },
    h("figcaption", {},
      h("span", {}, h("b", {}, paper), ` page ${strip.page}`, strip.copied ? h("small", {}, "read from a picture") : null),
      h("button", { type: "button", class: "link", "aria-label": `See the whole page: ${name}`, onclick: open }, "Whole page")),
    h("div", { class: "paper" },
      names ? h("div", { class: "cut names", onclick: open, style: shapeOf(strip, names) }, picture(strip, names, "The column names of this table.")) : null,
      h("div", { class: "window" },
        h("div", {
          class: "cut", onclick: open, style: shapeOf(strip, area), "data-line": isTyped ? null : lineOf(strip, area).toFixed(5),
        }, picture(strip, area, `Part of ${name}. ${said}`), marksOn(strip, area)),
        brace ? braces(strip, area) : null),
      lines.length ? h("p", { class: `typed${isTyped ? " shown" : ""}` }, lines.map((line) => h("span", {}, h("mark", {}, line)))) : null));
}

/** Where the marked words are too small to read on this screen, they are set in type below the picture. */
export function checkSizes(root) {
  for (const cut of root.querySelectorAll(".cut[data-line]")) {
    cut.closest(".paper").querySelector(".typed")?.classList.toggle("shown", cut.clientWidth * Number(cut.dataset.line) < SMALL);
  }
}
