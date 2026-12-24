// Every decision at once, with search, bulk approval, the questions to copy, and what was read.

import { button, copier, h, link, plural } from "./dom.js";
import { approveWords, cleanOnes, groupsOf, hangsOn, isFinished, isOpen, kindOf, leftToDo, nameOf, outcome, PEOPLE, stagesOf, stateOf, unbroken } from "./entries.js";
import { neededBy } from "./question.js";
import { noteItem } from "./requirement.js";
import { beginLink, recordLink, statusLink } from "./top.js";
import { spoken, trail } from "./trail.js";

const OWNER = { vendor: "Vendor", customer: "Customer", both: "Both sides" };

// The rows

function under({ type, item }) {
  if (type === "question") {
    return [h("b", { class: item.kind === "conflict" ? "red" : null }, `${kindOf(item)}${item.sum ? `, ${item.sum.total}` : ""}.`), ` ${hangsOn(item)} `, neededBy(item)];
  }
  const due = item.due.words ? `due ${item.due.words}${item.due.over ? ", which has passed" : ""}` : "no date";
  return [h("b", { class: item.trail === "contradicts" ? "red" : null }, `${item.brief}.`), ` ${OWNER[item.owner]}, ${due}.`,
    item.open.length ? ` Waits for ${plural(item.open.length, "answer")}.` : null, item.unsigned.length ? " Waits for a signed amendment." : null];
}

/** Everything a search can find: titles, lines, questions, tests and page numbers. */
function wordsOf(entry) {
  const { type, item } = entry;
  const strips = type === "question" ? item.strips : item.lines.flatMap((line) => Object.values(line.strips).flat());
  const said = type === "question" ? [item.detail, item.question, kindOf(item)] : [item.result, item.test, item.evidence, item.lines.flatMap((line) => [line.text, line.change])];
  const pages = [...new Set(strips.map(({ page }) => `page ${page}`))];
  return [nameOf(entry), outcome(entry), ...said.flat(), ...pages].filter(Boolean).join(" ").toLowerCase();
}

const drawEntry = (entry, { view, id }, on) => h("li", {},
  h("button", { type: "button", class: "row", "aria-current": entry.id === id ? "true" : null, onclick: () => on.jump(entry.id) },
    h("span", { class: "words" }, h("span", { class: "name" }, unbroken(nameOf(entry))),
      h("span", { class: "under" }, outcome(entry) ? [h("b", { class: stateOf(entry) }, `${outcome(entry)}.`), " ", entry.type === "question" ? neededBy(entry.item) : null] : under(entry))),
    entry.type === "requirement" ? [trail(entry.item, view.standing, Boolean(entry.item.passed || view.jira.items[entry.id]?.done)), h("span", { class: "sr" }, spoken(entry.item))] : null));

/** The plan date a stage works towards, once somebody has set it. Each question shows a day of its own. */
function byWhen(id, events) {
  const date = events[id];
  return date ? `by ${new Date(`${date}T12:00`).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" })}` : null;
}

/** What the four dots of every drawing stand for, over its column. */
const dotsKey = (on, isFirst) => h("div", { class: "dots-key" }, isFirst ? link("What the marks mean", on.marks) : null, h("p", {}, ["Asked", "Promised", "Contract", "Test"].map((word) => h("span", {}, word))));

/** A group of rows. ``update`` makes its count and its button speak of the rows that are on the screen. */
function drawGroup(group, state, on, isFirst) {
  const head = h("header", {});
  const left = group.entries.filter(isOpen).length;
  const isOver = isFinished(group.entries);
  const all = [isOver ? null : byWhen(group.id, state.view.events), left ? `${left} of ${group.entries.length} left` : isOver ? "all passed" : "all decided"].filter(Boolean).join(", ");
  const update = (shown, isSearch) => {
    const clean = cleanOnes(shown);
    head.replaceChildren(...[h("h3", {}, group.title), h("p", { class: "quiet num" }, isSearch ? `${shown.length} found` : all),
      clean.length > 1 ? button(approveWords(clean), () => on.approveAll(clean)) : null].filter(Boolean));
  };
  const rows = group.entries.map((entry) => ({ entry, words: wordsOf(entry), node: drawEntry(entry, state, on) }));
  return { rows, update, node: h("section", { class: "group", "aria-label": group.title }, head,
    group.entries[0].type === "requirement" ? dotsKey(on, isFirst) : null, h("ol", {}, rows.map(({ node }) => node))) };
}

function copies({ messages }, on) {
  const buttons = Object.entries(messages).map(([who, words]) => copier(`Copy the questions for ${PEOPLE[who]}`, words, on.copy));
  return h("div", { class: "copies" }, buttons.length ? h("p", {}, "Nothing has been sent. Copy the questions and email them.") : null, buttons);
}

/** The smaller questions. Each one opens to its words, with a way to ask it. */
function noteGroup({ problems }, room, on) {
  const notes = problems.filter((p) => p.level === "note");
  const [title, waits] = [h("h3", {}), h("p", { class: "quiet" })];
  const update = (count) => {
    title.textContent = plural(count, "smaller question");
    waits.textContent = `No work waits for ${count === 1 ? "it" : "them"}`;
  };
  const rows = notes.map((note) => ({ note, words: wordsOf({ type: "question", item: note }), node: h("li", {},
    h("details", {}, h("summary", {}, unbroken(note.title)), h("ul", { class: "links" }, noteItem(note, room, on)))) }));
  return notes.length ? { rows, update, node: h("section", { class: "group", "aria-label": "Smaller questions" }, h("header", {}, title, waits), h("ul", {}, rows.map(({ node }) => node))) } : null;
}

// What was read

const part = (title, ...inside) => h("details", {}, h("summary", {}, title), inside);
const place = ({ doc, page }, room, on) => link(`${room.label(doc)} page ${page}`, () => on.whole({ doc, page }));

function termList({ terms }, room, on) {
  if (!terms.length) return null;
  const rules = terms.reduce((sum, term) => sum + term.lines.length, 0);
  return part(`${plural(rules, "standing rule")} in ${plural(terms.length, "group")}, nothing to do before go-live`,
    h("ul", { class: "links" }, terms.map((term) => h("li", {}, h("b", {}, `${term.text}. `), term.reason,
      h("ul", {}, term.lines.map((line) => h("li", {}, `${line.text} `, line.places.map((one) => [place(one, room, on), " "]))))))));
}

function droppedList({ dropped }, room, on) {
  if (!dropped.length) return null;
  return part(`${plural(dropped.length, "problem")} checked and dropped`,
    h("ul", { class: "links" }, dropped.map((d) => h("li", {}, h("b", {}, `${d.title}. `), `${d.reason} `, d.source ? place(d.source, room, on) : null))));
}

function asideList({ set_aside: aside }, room, on) {
  if (!aside.length) return null;
  return part(`${plural(aside.length, "passage")} set aside with a reason`,
    h("ul", { class: "links" }, aside.map((x) => h("li", {}, place(x, room, on), ` ${x.text} `, h("span", { class: "quiet" }, x.reason)))));
}

/** Words nobody could read and totals that do not add up. These stay in sight. */
function warnings({ coverage }, room, on) {
  const unread = coverage.hard_to_read.flatMap(({ doc, pages }) => pages.map((page) => ({ doc, page })));
  return [
    unread.length ? h("p", { class: "red" }, "Some words in a picture could not be read. Look at ", unread.map((one, i) => [i ? ", " : null, place(one, room, on)]), ".") : null,
    coverage.totals_off.map((said) => h("p", { class: "red" }, said)),
    coverage.missing?.length ? h("p", { class: "red" }, `${plural(coverage.missing.length, "passage")} still to sort.`) : null,
  ];
}

/** Which pages were read in each document, and what was left out. */
function pagesRead({ deal }) {
  const spans = deal.documents.map(({ label, first_page: first, pages }) => `${label}, ${pages > 1 ? `pages ${first} to ${first + pages - 1}` : `page ${first}`}`);
  return [h("p", {}, unbroken(`${spans.join(". ")}.`)), deal.not_read ? h("p", {}, unbroken(deal.not_read)) : null];
}

function whatWasRead(view, room, on) {
  const { read = 0, in_plan: used = 0 } = view.coverage;
  return h("section", { class: "group read", "aria-label": "What was read" }, h("header", {}, h("h3", {}, "What was read"),
    read ? h("p", { class: "quiet num" }, `${plural(read, "passage")}, ${used} sorted into requirements and standing rules`) : null),
  h("p", {}, view.deal.about), pagesRead(view), warnings(view, room, on),
  view.standing.text ? part("The rule on which document wins", h("p", {}, view.standing.text)) : null,
  asideList(view, room, on), termList(view, room, on), droppedList(view, room, on));
}

// The whole list

/** What the search found, in words. Nothing is said while every row is on the screen. */
function said(text, isHiding, found) {
  if (text) return found ? `${found} found` : "Nothing has all of those words.";
  return isHiding && !found ? "Nothing left to decide." : "";
}

/** Shows the rows that fit, and lets every count and button follow them. */
function filter({ groups, notes, body, status }, typed, isHiding) {
  const text = typed.trim().toLowerCase();
  const fits = ({ words }) => text.split(/\s+/).every((word) => words.includes(word));
  let found = 0;
  for (const { rows, update, node } of groups) {
    const shown = rows.filter((row) => fits(row) && !(isHiding && !isOpen(row.entry)));
    for (const row of rows) row.node.hidden = !shown.includes(row);
    node.hidden = !shown.length;
    update(shown.map(({ entry }) => entry), Boolean(text));
    found += shown.length;
  }
  for (const row of notes?.rows ?? []) row.node.hidden = !fits(row);
  const small = (notes?.rows ?? []).filter(({ node }) => !node.hidden).length;
  if (notes) notes.node.hidden = !small;
  notes?.update(small);
  for (const node of body.querySelectorAll(".read, .copies")) node.hidden = Boolean(text);
  status.textContent = said(text, isHiding, text ? found + small : found);
  status.hidden = !status.textContent;
}

export function drawIndex(dialog, state, room, on) {
  const { entries, view, isHidingDone } = state;
  const status = h("p", { class: "nothing", role: "status" });
  const find = h("input", { type: "search", id: "find", autocomplete: "off", value: dialog.querySelector("#find")?.value ?? "", oninput: () => search() });
  const hide = h("input", { type: "checkbox", checked: isHidingDone, onchange: () => { on.hideDone(hide.checked); update(); } });
  const [questions, rows] = [[groupsOf, "question"], [stagesOf, "requirement"]].map(([split, type]) =>
    split(entries.filter((entry) => entry.type === type)).map((group, i) => drawGroup(group, state, on, i === 0)));
  const notes = noteGroup(view, room, on);
  const nodes = (groups) => groups.map(({ node }) => node);
  const body = h("div", { class: "index" },
    h("div", {}, nodes(questions), copies(view, on), notes?.node, whatWasRead(view, room, on)),
    h("div", {}, nodes(rows)));
  const update = () => filter({ groups: [...questions, ...rows], notes, body, status }, find.value, hide.checked);
  const source = view.record && isFinished(entries) ? h("p", { class: "quiet record" }, view.record.about) : null;
  const search = () => {
    update();
    for (const one of [body, ...body.children]) one.scrollTop = 0;
  };
  dialog.replaceChildren(...[
    h("header", {}, h("h2", { id: "index-title" }, leftToDo(entries)),
      h("label", { class: "find" }, h("span", {}, "Find"), find), h("label", { class: "check" }, hide, h("span", {}, "Hide decided")),
      beginLink(state, on), statusLink(view), recordLink(view.deal), view.is_copy ? null : link("Plan dates", on.dates), link("Keys", on.keys), button("Close", () => dialog.close())),
    source, status, body].filter(Boolean));
  update();
}

export function openIndex(dialog, state, room, on) {
  drawIndex(dialog, state, room, on);
  dialog.showModal();
  dialog.querySelector('[aria-current="true"]')?.scrollIntoView({ block: "center" });
  dialog.querySelector("#find").focus({ preventScroll: true });
}
