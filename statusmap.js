// The map of a launch: one line for each requirement, as far as the week goes, and the plan for what is still ahead.

import { day, earlier, later, long, month, plain, plus, short } from "./days.js";
import { h } from "./dom.js";

const WEEK = 7;
const MIDDLE = 45; // percent. A name goes to the left of its line from here on, where the map is empty.

// Where a day lies

/** From the first day of the first week to the last Friday, in percent of the width. */
function scaleOf({ weeks }) {
  const [first, last] = [day(weeks[0].ends) - WEEK, day(weeks.at(-1).ends)];
  return (iso) => ((day(iso) - first) / (last - first)) * 100;
}

const between = (x, from, to) => ({ left: `${x(from)}%`, right: `${100 - x(to)}%` });
const on = (x, iso) => ({ left: `${x(iso)}%` });

// A requirement

export const dueOf = (row, week) => week.moved[row.id] ?? row.due;
const failures = (row, week) => row.failed.filter((iso) => iso <= week.ends);

/** Where a requirement stands that Friday, in a sentence. */
export function standing(row, week) {
  const due = dueOf(row, week);
  const plan = `${due < week.ends ? "It was due" : "It is due"} ${plain(due)}.`;
  return {
    passed: () => `Passed ${plain(row.passed)}${row.passed > row.due ? `, planned for ${plain(row.due)}` : ""}.`,
    failed: () => `A check failed ${plain(failures(row, week).at(-1))} and waits for its fix. ${plan}`,
    working: () => `Work began ${plain(row.began)}. ${plan}`,
    waiting: () => `Work ${row.start < week.ends ? "was to start" : "starts"} ${plain(row.start)}. ${plan}`,
  }[week.stand[row.id]]();
}

/** What is done, in one color up to the day it was planned for and in another one after it. */
function done(row, week, x) {
  const end = week.stand[row.id] === "passed" ? row.passed : week.ends;
  const turn = later(row.began, row.due);
  return [
    row.began < earlier(end, turn) ? h("i", { class: "line", style: between(x, row.began, earlier(end, turn)) }) : null,
    end > turn ? h("i", { class: "line late", style: between(x, turn, end) }) : null,
  ];
}

function marks(row, week, x) {
  const [state, due] = [week.stand[row.id], dueOf(row, week)];
  const from = state === "waiting" ? row.start : week.ends;
  return [
    state === "waiting" ? null : done(row, week, x),
    state !== "passed" && from <= due ? [h("i", { class: "line ahead", style: between(x, from, due) }), h("i", { class: "dot ahead", style: on(x, due) })] : null,
    state === "passed" ? h("i", { class: row.passed > row.due ? "dot late" : "dot", style: on(x, row.passed) }) : null,
    failures(row, week).map((iso) => h("i", { class: "miss", style: on(x, iso) })),
  ];
}

const isInTrouble = (row, week) => week.stand[row.id] === "failed" || (week.stand[row.id] !== "passed" && dueOf(row, week) < week.ends);

const CLOSE = 3; // lines. A name is about that high.

/** Where each name goes, counted in lines and in names. Names on lines close together stand right below each other. The lines never move. */
function placesOf(rows, week) {
  const named = rows.flatMap((row, i) => (isInTrouble(row, week) ? [i] : []));
  const runs = named.reduce((all, i) => (i - all.at(-1)?.at(-1) < CLOSE ? [...all.slice(0, -1), [...all.at(-1), i]] : [...all, [i]]), []);
  return new Map(runs.flatMap((run) => {
    const middle = run.reduce((sum, i) => sum + i, 0) / run.length;
    const place = { "--names": run.length, "--above": middle + 0.5, "--below": rows.length - middle - 0.5 };
    return run.map((i, k) => [rows[i].id, { ...place, "--lines": middle - i, "--turn": k - (run.length - 1) / 2 }]);
  }));
}

/** The first and the last day drawn on a line and on its neighbors. Names that stand together reach further. */
function around(rows, i, week, names) {
  const near = rows.slice(Math.max(0, i - CLOSE - names), i + CLOSE + names + 1);
  const from = (row) => (week.stand[row.id] === "waiting" ? row.start : row.began);
  const to = (row) => (week.stand[row.id] === "passed" ? week.ends : later(week.ends, dueOf(row, week)));
  return [near.map(from).reduce(earlier), near.map(to).reduce(later)];
}

/** A requirement in trouble says its name, on the side where the map is empty. */
function nameOf(rows, i, week, x, place) {
  if (!place) return null;
  const [first, last] = around(rows, i, week, place["--names"]);
  const isLeft = x(rows[i].began) > MIDDLE;
  const side = isLeft ? { left: 0, right: `calc(${100 - x(first)}% + 0.6rem)` } : { left: `calc(${x(last)}% + 0.8rem)`, right: 0 };
  return h("b", { class: isLeft ? "name left" : "name", style: { ...side, ...place } }, rows[i].text);
}

// The parts of the map

/** The lines are for the eye. The list at the end of the page says the same in words. A stage gets as much height as it has lines. */
function stage({ id, name }, view, week, x) {
  const rows = view.rows.filter((row) => row.stage === id);
  const [passed, places] = [rows.filter((row) => week.stand[row.id] === "passed").length, placesOf(rows, week)];
  return h("div", { class: "stage work", style: { "--count": rows.length } },
    h("p", { class: "what" }, h("b", {}, name), h("span", {}, `${passed} of ${rows.length} passed`)),
    h("div", { class: "rows", "aria-hidden": "true" }, rows.map((row, i) =>
      h("a", { class: "row", href: `./#${row.id}`, tabindex: "-1", "data-row": row.id }, marks(row, week, x), nameOf(rows, i, week, x, places.get(row.id))))));
}

/** The big dates as they stood that day. A date that moved shows the first plan too. */
function step({ id, name, planned }, week, x) {
  const date = week.steps[id];
  const isOver = date <= week.ends;
  return [
    date === planned ? null : [h("i", { class: "line late", style: between(x, earlier(planned, date), later(planned, date)) }), h("i", { class: "dot late ahead", style: on(x, planned) })],
    h("i", { class: isOver ? "dot over" : "dot ahead", style: on(x, date) }),
    h("p", { class: "step", style: { "--at": `${x(date)}%` } }, h("b", {}, name), h("span", {}, short(date)), date === planned ? null : h("span", { class: "was" }, `plan ${short(planned)}`)),
  ];
}

const WORD = 3; // weeks that the word for a state needs, with room for the frame around the chosen one

/** Weeks of the same state in a row carry its word once, on the first of them, as long as it stays clear of the chosen week. */
function hasWord(weeks, i, at) {
  if (weeks[i].state === weeks[i - 1]?.state) return false;
  const other = weeks.slice(i, at).findIndex(({ state }) => state !== weeks[i].state);
  return (other < 0 ? at - i : other) >= WORD;
}

function strip({ weeks, states }, at, x, go) {
  return h("ol", { class: "strip" }, weeks.map(({ ends, state }, i) => {
    const isKnown = i <= at;
    return h("li", { style: between(x, plus(ends, -WEEK), ends) },
      h("a", { href: `#${ends}`, class: isKnown ? state : "later", tabindex: i === at ? "0" : "-1", id: i === at ? "here" : null, "aria-current": i === at ? "date" : null,
        "aria-label": isKnown ? `${long(ends)}: ${states[state]}` : long(ends), title: isKnown ? `${short(ends)}: ${states[state]}` : short(ends),
        onclick: (event) => { event.preventDefault(); go(i); } }),
      isKnown && hasWord(weeks, i, at) ? h("span", { class: state, "aria-hidden": "true" }, states[state]) : null);
  }));
}

function months(weeks, x) {
  const firsts = [...new Set(weeks.map(({ ends }) => `${ends.slice(0, 7)}-01`))];
  return firsts.map((iso) => h("span", { class: "month", style: on(x, iso) }, month(iso), iso.slice(5, 7) === "01" || iso === firsts[0] ? h("span", { class: "year" }, ` ${iso.slice(0, 4)}`) : null));
}

// A phone has room for the short words only.
const KEY = [["line", "dot", "passed on time", "on time"], ["line late", "dot late", "passed after its planned date", "late"], ["line", "miss", "a check failed", "check failed"], ["line ahead", "dot ahead", "still ahead", "ahead"]];

const key = () => h("ul", { class: "key" }, KEY.map(([line, end, said, brief]) => h("li", {}, h("span", { class: "mark", "aria-hidden": "true" }, h("i", { class: line }), h("i", { class: end })), h("span", { class: "wide" }, said), h("span", { class: "phone" }, brief))));

// The words at the pointer

/** Shows words next to the pointer and keeps them inside ``root``. */
export function tipIn(root) {
  const tip = h("p", { class: "tip", hidden: true });
  root.append(tip);
  root.addEventListener("pointerleave", () => { tip.hidden = true; });
  return (event, words) => {
    tip.hidden = !words;
    if (!words) return;
    tip.replaceChildren(...words);
    const box = root.getBoundingClientRect();
    tip.style.left = `${Math.max(0, Math.min(event.clientX - box.left + 14, box.width - tip.offsetWidth))}px`;
    tip.style.top = `${event.clientY - box.top + 18}px`;
  };
}

function pointed(root, view, week) {
  const say = tipIn(root);
  root.addEventListener("pointermove", (event) => {
    const row = view.rows.find(({ id }) => id === event.target.closest("[data-row]")?.dataset.row);
    say(event, row ? [h("b", {}, row.text), h("span", {}, `${standing(row, week)} ${row.owner}.`)] : null);
  });
}

export function map(view, at, go) {
  const [week, x] = [view.weeks[at], scaleOf(view)];
  const plot = h("div", { class: "plot" },
    h("div", { class: "today", "aria-hidden": "true" }, h("i", { style: on(x, week.ends) })),
    h("div", { class: "stage" }, h("p", { class: "what" }, h("b", {}, "Status each Friday")), h("div", { class: "rows" }, strip(view, at, x, go))),
    h("div", { class: "stage steps" }, h("p", { class: "what" }), h("div", { class: "rows" }, view.steps.map((one) => step(one, week, x)))),
    view.stages.map((one) => stage(one, view, week, x)),
    h("div", { class: "stage axis", "aria-hidden": "true" }, h("p", { class: "what" }), h("div", { class: "rows" }, months(view.weeks, x))));
  pointed(plot, view, week);
  return h("figure", { class: "map" },
    h("figcaption", {}, h("h2", {}, "Each line is one requirement, from the first day of work to the day it passed"), key()),
    plot);
}
