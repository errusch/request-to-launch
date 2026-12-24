// The trail: one line per requirement, through what was asked, promised, signed and tested.
// MARKS says what each mark means. The Keys window shows the same words.

import { h, list, s } from "./dom.js";

export const STOPS = [
  ["asked", "Customer asked", "request"],
  ["promised", "Vendor promised", "proposal"],
  ["signed", "Contract says", "contract"],
  ["test", "Launch test", null],
];
const PAPERS = ["asked", "promised", "signed"];
const SIGNED = 2;
const ONLY_IN = { promised_only: "promised", asked_only: "asked" };
const BIG = { gap: 92, y: 14, step: 8, r: 5, bar: 28, tall: 50, words: true };
const WORDS_AT = 45; // the words below the dots
const SMALL = { gap: 21, y: 8, step: 4, r: 3, bar: 8, tall: 16, words: false };

const dot = (size, cx, cy, kind) => s("circle", { cx, cy, r: size.r, class: `dot ${kind}` });
const path = (d, kind) => s("path", { d, class: `track ${kind}` });
const word = (x, y, text, kind = "", anchor = "middle") => s("text", { x, y, "text-anchor": anchor, class: `stop ${kind}` }, text);

export function short(pages) {
  if (!pages.length) return "none";
  return pages.length > 2 ? `${pages.length} pages` : `p. ${pages.join(", ")}`;
}

/** What to draw for a row, worked out from its pages, its trail and where its pages disagree. */
export function shape(row, standing = {}) {
  const present = PAPERS.flatMap((name, i) => (row.stops[name]?.length ? [i] : []));
  const only = ONLY_IN[row.trail];
  return {
    present,
    fork: row.fork ? { at: PAPERS.indexOf(row.fork.stop), pages: row.fork.pages } : null,
    ends: only ? (standing[only] === "yes" ? "ring" : "bar") : null,
    branch: row.trail === "partly" ? (["asked", "promised"].every((name) => standing[name] === "yes") ? "ring" : "bar") : null,
    changed: row.trail === "changed",
  };
}

/** Two dots in one column. The line splits before them, and joins again if there is more to come. */
function drawFork(size, x, at, before, after) {
  const { y, step, gap } = size;
  const [cx, lead, slope] = [x(at), gap * 0.35, gap * 0.15];
  const arm = (to) => [
    before === null ? null : path(`M${cx - lead} ${y}L${cx - lead + slope} ${to}H${cx}`, "clash"),
    after === null ? null : path(`M${cx} ${to}H${cx + lead - slope}L${cx + lead} ${y}`, "clash"),
    dot(size, cx, to, "clash"),
  ];
  return [
    before === null ? null : path(`M${x(before)} ${y}H${cx - lead}`, "solid"),
    after === null ? null : path(`M${cx + lead} ${y}H${x(after)}`, "solid"), arm(y - step), arm(y + step),
  ];
}

/** Joins the stops that exist. When the terms changed, the last one sits a step lower. */
function drawLine(size, x, plan) {
  const { present, fork, changed } = plan;
  const last = present.at(-1);
  const level = (i) => (changed && i === last && present.length > 1 ? size.y + size.step : size.y);
  const joins = present.slice(1).map((to, i) => {
    const from = present[i];
    if (fork && (fork.at === from || fork.at === to)) return null;
    const [bend, half] = [(x(from) + x(to)) / 2, size.gap * 0.065];
    if (level(from) === level(to)) return path(`M${x(from)} ${level(from)}H${x(to)}`, "solid");
    return path(`M${x(from)} ${level(from)}H${bend - half}L${bend + half} ${level(to)}H${x(to)}`, "solid");
  });
  const dots = present.filter((i) => i !== fork?.at).map((i) => dot(size, x(i), level(i), "solid"));
  const place = fork ? present.indexOf(fork.at) : -1;
  const forked = fork ? drawFork(size, x, fork.at, present[place - 1] ?? null, present[place + 1] ?? null) : null;
  return { nodes: [joins, forked, dots], end: level(last ?? 0) };
}

/** The end of a line that never reaches the contract's own pages. */
function drawEnd(size, x, last, ends) {
  const { y, step, bar } = size;
  if (ends === "ring") return [path(`M${x(last)} ${y}H${x(SIGNED) - size.r}`, "thin"), dot(size, x(SIGNED), y, "ring")];
  return [path(`M${x(last)} ${y}H${x(last) + bar}`, "solid"), path(`M${x(last) + bar} ${y - step}V${y + step}`, "clash")];
}

/** Some lines of the requirement leave the main line before the contract. */
function drawBranch(size, x, branch) {
  const [low, start] = [size.y + size.step * 1.5, x(1) + size.gap * 0.2];
  const stop = branch === "ring" ? x(SIGNED) - size.gap * 0.3 : x(1) + size.gap * 0.55;
  const line = path(`M${start} ${size.y}L${start + size.gap * 0.13} ${low}H${stop}`, branch === "ring" ? "thin" : "clash");
  return [line, branch === "ring" ? dot({ r: size.r * 0.75 }, stop, low, "ring") : path(`M${stop} ${low - size.step * 0.7}V${low + size.step * 0.7}`, "clash")];
}

function pageWords(size, x, row, plan) {
  return PAPERS.map((name, i) => {
    const pages = row.stops[name];
    if (!pages) return null;
    if (plan.fork?.at === SIGNED && i === SIGNED) {
      if (plan.fork.pages.length === 1) return word(x(i) + 10, size.y + 4.5, `p. ${plan.fork.pages[0]}`, "clash", "start");
      return [-1, 1].map((side, n) => word(x(i) + 10, size.y + side * size.step + 4.5, `p. ${plan.fork.pages.at(n ? -1 : 0)}`, "clash", "start"));
    }
    if (i === SIGNED && plan.ends === "ring") return word(x(i), WORDS_AT, "not repeated");
    if (plan.fork?.at === i) return word(x(i), WORDS_AT, short(plan.fork.pages), "clash");
    return word(x(i), WORDS_AT, short(pages), pages.length ? "" : "none");
  });
}

function draw(row, standing, size, passed) {
  const x = (i) => size.gap * (i + 0.5);
  const plan = shape(row, standing);
  const { nodes, end } = drawLine(size, x, plan);
  const last = plan.present.at(-1) ?? 0;
  const split = plan.fork?.at === SIGNED;
  const loose = split || plan.ends || row.trail === "cited";
  const from = split ? x(SIGNED) + size.gap * 0.55 : plan.ends === "bar" ? x(last) + size.bar + 8 : plan.ends ? x(SIGNED) + size.r : x(last);
  return s("svg", { viewBox: `0 0 ${size.gap * 4} ${size.tall}`, class: size.words ? "trail" : "trail small-trail", "aria-hidden": "true", focusable: "false" },
    path(`M${from} ${end}H${x(3) - size.r - 1}`, loose ? "loose" : "solid"),
    plan.branch ? drawBranch(size, x, plan.branch) : null, nodes, plan.ends ? drawEnd(size, x, last, plan.ends) : null,
    dot(size, x(3), end, passed ? "passed" : "open"),
    size.words ? [pageWords(size, x, row, plan), word(x(3), WORDS_AT, passed ? "test passed" : "not run yet", passed ? "passed" : "")] : null);
}

export const trail = (row, standing, passed = false) => draw(row, standing, BIG, passed);

// What the marks mean

const [ONE, BOTH] = [[1], { asked: "yes", promised: "yes" }];
const example = (trail, changes = {}) => ({ trail, stops: { asked: ONE, promised: ONE, signed: ONE }, fork: null, ...changes });
const OFFERED = { stops: { asked: [], promised: ONE, signed: [] } };

const MARKS = [
  [example("kept"), {}, "A straight line. It was asked for, promised and signed with the same terms. Where a dot is missing, no page was found."],
  [example("changed"), {}, "A step down. The terms changed between the request and the contract."],
  [example("contradicts", { fork: { stop: "signed", pages: [1, 2] } }), {}, "A red fork. Pages disagree."],
  [example("promised_only", OFFERED), BOTH, "An open ring under Contract says. The contract does not repeat it. It still counts because the document it comes from is part of the contract."],
  [example("promised_only", OFFERED), {}, "A red bar. It is not clear whether the document it comes from is part of the contract, so it may not count."],
  [example("partly"), BOTH, "A side branch. Some of its lines are not in the contract itself."],
];

/** The drawings with their meaning, for the Keys window. */
export const marksKey = () => h("dl", { class: "marks-key" },
  MARKS.map(([row, standing, means]) => [h("dt", {}, draw(row, standing, SMALL, false)), h("dd", {}, means)]),
  h("dt", {}, "Last dot"), h("dd", {}, "The launch test. Open until Jira says the task is done, then green."));

/** The same trail in words, for people who listen to the page. */
export function spoken(row) {
  const said = [["asked", "Asked for"], ["promised", "Promised"], ["signed", "In the contract"]].flatMap(([name, start]) => {
    const pages = row.stops[name];
    if (!pages) return [];
    return pages.length ? `${start} on page${pages.length > 1 ? "s" : ""} ${list(pages.map(String))}.` : `${start}: no page found.`;
  });
  return `${row.result}. ${said.join(" ")}`;
}
