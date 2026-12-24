// The written half of the status. The headline and the numbers stand above the map, and the details of the week below it.

import { day, plain, plus, short } from "./days.js";
import { h, plural, s } from "./dom.js";
import { unbroken } from "./entries.js";
import { dueOf, standing, tipIn } from "./statusmap.js";

const SOON = 14;
const FEW = 4; // a longer list stays closed until somebody opens it

const rowOf = (view, id) => view.rows.find((row) => row.id === id);
const toRow = (view, id) => h("a", { href: `./#${id}` }, rowOf(view, id).text);

// Above the map

/** A number that changed since the week before lights up for a moment, so the eye finds it while the launch plays. */
function figure([count, before, name, after, note], old) {
  const look = [count !== old?.[0] && old ? "changed" : null, count === 0 ? "none" : null].filter(Boolean).join(" ");
  const small = (said) => (said ? h("span", { class: "wide" }, said) : null);
  return h("div", { class: look }, h("dt", {}, small(before && `${before} `), name, small(after && ` ${after}`)), h("dd", { class: "num" }, `${count}`),
    note ? h("dd", { class: "note num" }, note) : null);
}

const few = (count, one) => (count === 1 ? one : `${one}s`);

/** The five numbers that people ask for first. Each one keeps its place from week to week. */
function numbersOf({ rows }, { ends, passed, planned, needs: asked, questions, defects, invoiced, agreed }) {
  const [late, [first]] = [questions.filter(({ due }) => due && due < ends).length, asked.map(({ by }) => by).toSorted()];
  return [
    [`${passed} of ${rows.length}`, "requirements", "passed", "", `first plan: ${planned}`],
    [asked.length, "", few(asked.length, "decision"), "needed", first ? `by ${plain(first)}` : ""],
    [questions.length, "open", few(questions.length, "question"), "", late ? `${late} late` : ""],
    [defects.length, "open", few(defects.length, "defect"), "", ""],
    ...(invoiced ? [[invoiced, "", "invoiced", "", `of ${agreed}`]] : []),
  ];
}

/** The two lines are drawn in weeks and requirements. The page stretches them to its width. */
function lines(view, at) {
  const [last, all] = [view.weeks.length - 1, view.rows.length];
  const points = (name, upTo) => view.weeks.slice(0, upTo + 1).map((week, i) => `${i},${all - week[name]}`).join(" ");
  return s("svg", { viewBox: `0 0 ${last} ${all}`, preserveAspectRatio: "none", "aria-hidden": "true" },
    s("polyline", { class: "planned", points: points("planned", last) }), s("polyline", { class: "passed", points: points("passed", at) }));
}

/** How many requirements have passed, week by week, next to the first plan. */
function chart(view, at) {
  const [last, all, week] = [view.weeks.length - 1, view.rows.length, view.weeks[at]];
  const root = h("div", { class: "chart", role: "img", style: { "--x": `${(at / last) * 100}%`, "--y": `${(1 - week.passed / all) * 100}%` },
    "aria-label": `${week.passed} of ${all} requirements passed by ${plain(week.ends)}. The first plan had ${week.planned}.` },
    lines(view, at), h("i", { class: "dot" }), h("b", {}, `${week.passed} passed`), h("span", { class: "first" }, "first plan"));
  const say = tipIn(root);
  root.addEventListener("pointermove", (event) => {
    const box = root.getBoundingClientRect();
    const i = Math.max(0, Math.min(last, Math.round(((event.clientX - box.left) / box.width) * last)));
    const one = view.weeks[i];
    say(event, [h("b", {}, short(one.ends)), h("span", {}, `${i <= at ? `${one.passed} passed, ` : ""}${one.planned} in the first plan`)]);
  });
  return root;
}

/** ``was`` is the week that was on the screen before this one. */
export function lead(view, at, was) {
  const [now, old] = [at, was].map((i) => numbersOf(view, view.weeks[i]));
  return h("div", { class: "lead" },
    h("div", { class: "brief" }, h("h1", {}, unbroken(view.weeks[at].headline)), h("dl", { class: "figures" }, now.map((one, i) => figure(one, at === was ? null : old[i])))),
    chart(view, at));
}

// What happened, and what somebody has to decide

function needs({ needs: asked }) {
  if (!asked.length) return h("section", { class: "needs" }, h("h2", {}, "Decisions needed"), h("p", { class: "quiet" }, "None this week."));
  return h("section", { class: "needs" }, h("h2", {}, asked.length > 1 ? "Decisions needed" : "Decision needed"),
    h("ul", {}, asked.map(({ who, by, text }) => h("li", {}, h("p", {}, unbroken(text)), h("p", { class: "quiet" }, h("b", {}, who), ` by ${plain(by)}`)))));
}

/** How many questions reached the vendor's support, once the system is in use. */
function calls(weeks, at) {
  const [count, before] = [weeks[at].calls, weeks[at - 1]?.calls];
  if (count === null) return null;
  return h("p", {}, `${plural(count, "question")} reached support this week${before ? `, after ${before} the week before` : ""}.`);
}

/** On a phone the invoices have no room beside the other numbers, so they are here. */
const billed = ({ invoiced, agreed }) => (invoiced ? h("p", { class: "phone" }, `${invoiced} of the ${agreed} agreed for the first year has been invoiced.`) : null);

const now = (view, at) => h("div", { class: "now" }, h("section", { class: "said" }, h("h2", {}, "What happened this week"),
  h("p", {}, unbroken(view.weeks[at].detail)), calls(view.weeks, at), billed(view.weeks[at])), needs(view.weeks[at]));

// Lists

function group(title, items) {
  if (!items.length) return null;
  return h("details", { open: items.length <= FEW }, h("summary", {}, title), h("ul", {}, items.map((item) => h("li", {}, item))));
}

function next(view, week) {
  const soon = plus(week.ends, SOON);
  const steps = view.steps.filter(({ id }) => week.steps[id] > week.ends && week.steps[id] <= soon)
    .map(({ id, name }) => ({ due: week.steps[id], said: h("b", {}, name) }));
  const work = week.next.map(({ id, due }) => ({ due, said: toRow(view, id), owner: rowOf(view, id).owner }));
  const all = [...steps, ...work].toSorted((a, b) => day(a.due) - day(b.due));
  return h("section", {}, h("h2", {}, "Due in the next two weeks"), all.length ? h("ul", { class: "due" }, all.map(({ due, said, owner }) =>
    h("li", {}, h("p", { class: due < week.ends ? "red" : null }, due < week.ends ? `was due ${short(due)}` : short(due)), h("div", {}, h("p", {}, said), owner ? h("p", { class: "quiet" }, owner) : null)))) : h("p", { class: "quiet" }, "Nothing is due."));
}

/** What is over since the Friday before. A defect that is still open is in the list of open things instead. */
function fresh(view, { new: { passed, answered, fixed } }) {
  return h("section", {}, h("h2", {}, "New this week"),
    group(`${plural(passed.length, "requirement")} passed`, passed.map((id) => toRow(view, id))) ?? h("p", { class: "quiet" }, "No requirement passed."),
    group(`${plural(fixed.length, "defect")} fixed`, fixed.map((id) => `${view.defects[id].seen} (${id})`)),
    group(`${plural(answered.length, "question")} answered`, answered.map((id) => `${view.titles[id]} (${id})`)));
}

function open(view, week) {
  const isLate = (due) => due < week.ends;
  const needed = (due) => due ? h("span", { class: isLate(due) ? "red" : null }, `${isLate(due) ? "was needed" : "needed"} by ${plain(due)}`) : "nothing waits for it";
  const groups = [
    group(plural(week.questions.length, "question"), week.questions.map(({ id, title, who, due }) => [h("p", {}, `${title} (${id})`), h("p", { class: "quiet" }, `${who}, `, needed(due))])),
    group(plural(week.defects.length, "defect"), week.defects.map((id) => [h("p", {}, `${view.defects[id].seen} (${id})`), h("p", { class: "quiet" }, `Found ${plain(view.defects[id].found)}`)])),
  ].filter(Boolean);
  return h("section", {}, h("h2", {}, "Still open"), groups.length ? groups : h("p", { class: "quiet" }, "No open questions and no open defects."));
}

const rest = (view, week) => h("div", { class: "rest" }, next(view, week), fresh(view, week), open(view, week));

/** Everything the map shows, as words. */
function listing(view, at, isOpen) {
  const week = view.weeks[at];
  return h("details", { class: "listing", open: isOpen }, h("summary", {}, `All ${view.rows.length} requirements with their owners and dates`),
    h("table", {}, h("thead", {}, h("tr", {}, ["Requirement", "Owner", "Due", "Where it stands"].map((name) => h("th", { scope: "col" }, name)))),
      h("tbody", {}, view.rows.map((row) => h("tr", {}, h("td", {}, toRow(view, row.id)), h("td", {}, row.owner), h("td", { class: "num" }, short(dueOf(row, week))), h("td", {}, standing(row, week)))))));
}

/** Everything below the map, for reading once the launch is paused. */
export const detail = (view, at, isListOpen) => h("div", { class: "detail" }, now(view, at), rest(view, view.weeks[at]), listing(view, at, isListOpen));
