// Which cut-outs face each other. Two pages that disagree stand on either side of a fold.

import { sheet } from "./crop.js";
import { h } from "./dom.js";

const SAME_CLAIM = 0.55; // share of their words two quotes need in common to say the same thing

const SAME_ROW = 0.8; // and to be the same row of a table on another page

const words = (strip) => new Set(strip.quote.toLowerCase().match(/\p{L}{3,}/gu) ?? []);

function isAlike(one, other) {
  const [a, b] = [words(one), words(other)];
  return [...a].filter((word) => b.has(word)).length / Math.max(1, Math.min(a.size, b.size)) >= SAME_CLAIM;
}

const figures = (strip) => new Set(strip.quote.toLowerCase().match(/\p{L}{3,}|\d[\d,.]*\d/gu) ?? []);

/** The page of the contract that prints the same row as this page of another document. */
function twinOf(strip, strips) {
  const own = figures(strip);
  return strips.find((x) => {
    const other = figures(x);
    return x.doc === "contract" && strip.doc !== "contract"
      && [...own].filter((word) => other.has(word)).length >= SAME_ROW * Math.max(1, Math.min(own.size, other.size));
  });
}

const isSamePage = (one, other) => one.doc === other.doc && one.page === other.page;

/** Two sides that clash. The other side is the first page that says something else.
 *  A page that repeats the words of one side joins that side. */
export function clash(strips) {
  const [first] = strips;
  const elsewhere = strips.filter((x) => !isSamePage(x, first) && words(x).size > 1);
  const second = elsewhere.find((x) => !isAlike(x, first)) ?? elsewhere[0];
  const joins = (x, side) => side && x.doc === side.doc && words(x).size > 0 && isAlike(x, side);
  const a = strips.filter((x) => x === first || (x !== second && joins(x, first)));
  const b = strips.filter((x) => x === second || (!a.includes(x) && joins(x, second)));
  return { a, b, rest: strips.filter((x) => !a.includes(x) && !b.includes(x)) };
}

/** Nothing clashes: the two pages that show the problem best face each other. The reading names them first. A row that
 *  the contract prints as well is shown from the contract, and a page is never put beside its own copy. */
export function across(strips) {
  const shown = (strip) => twinOf(strip, strips) ?? strip;
  const best = shown(strips[0]);
  const others = strips.filter((x) => x !== best);
  const other = others.filter((x) => !isSamePage(x, best)).map(shown).find((x) => x !== best) ?? others[0];
  return { a: [best], b: other ? [other] : [], rest: others.filter((x) => x !== other) };
}

/** Two leaves with a fold between them. A side can hold cut-outs or a few words about what is missing. */
export function spread(a, b, room, { isClash = false, brace = false } = {}) {
  const leaf = (side) => h("div", { class: "leaf" },
    [side].flat().map((x) => (x instanceof Node ? x : sheet(x, room, { brace: isClash || brace }))));
  const isSingle = !b || [b].flat().length === 0;
  return h("div", { class: ["spread", isSingle && "single", isClash && "clash"].filter(Boolean).join(" ") },
    leaf(a),
    isSingle ? null : h("div", { class: "fold" }, isClash ? h("span", {}, "but") : null),
    isSingle ? null : leaf(b));
}

/** The other pages, two in a row. */
export const pairs = (strips, room) =>
  strips.flatMap((x, i) => (i % 2 ? [] : [spread([x], strips[i + 1] ? [strips[i + 1]] : [], room)]));
