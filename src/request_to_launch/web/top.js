// The top of the page: which deal this is, a tick for every decision, and one line about what just happened.

import { button, copier, h, inside, link, plural } from "./dom.js";
import { isFinished, isHeld, isOpen, leftToDo, nameOf, noteEntry, outcome, plannedOf, STAGES, unbroken } from "./entries.js";

const TRY = "Try it here. Nothing is saved.";

export const recordLink = ({ source_url: url }) => (url ? h("a", { href: url, target: "_blank", rel: "noreferrer" }, "Open the public record") : null);

/** Only once the launch has a record. */
export const statusLink = ({ record }) => (record ? h("a", { href: "status.html" }, "Weekly status") : null);

/** In the copy of a finished launch a visitor can take every decision out and make them all again. A reload brings them back. */
export const beginLink = ({ view, entries }, on) => (view.made && !entries.every(isOpen) ? link("Start from the beginning", on.begin) : null);

const buys = ({ customer, vendor, value }) => `${customer} buys from ${vendor}${value ? ` for ${value}` : ""}`;

/** Nothing is decided yet, or the launch is over, and the first question is on the screen. */
const isOpening = ({ isStart, id, entries }) => isStart && id === entries[0]?.id;

export function drawBar(root, state, on) {
  const { view, entries, id } = state;
  const at = entries.findIndex((entry) => entry.id === id);
  const { deal } = view;
  const open = entries.filter(isOpen).length;
  root.replaceChildren(
    button("Back", () => on.step(-1), { class: "btn phone", disabled: at === 0 }),
    h("p", { class: "deal" }, h("b", {}, deal.title), " ", isOpening(state) ? null : h("span", {}, buys(deal))),
    h("div", { class: "ways" }, view.is_copy ? h("span", { class: "quiet" }, TRY) : null,
      beginLink(state, on), statusLink(view), recordLink(deal), view.is_copy ? null : link("Plan dates", on.dates), link("Keys", on.keys)),
    h("p", { class: "left num" }, leftToDo(entries)),
    button(["See all", open ? h("span", { class: "num phone" }, String(open)) : null], on.index, { id: "all", letter: "/", "aria-haspopup": "dialog" }),
    button("Next", () => on.step(1), { class: "btn phone", disabled: at === entries.length - 1 || (at < 0 && !noteEntry(view, id)) }));
}

/** Hollow while something still has to come in, red while it is open and its pages disagree. */
function look(entry, id) {
  const state = isHeld(entry) ? "waits" : isOpen(entry) ? null : "made";
  const isClash = isOpen(entry) && (entry.item.kind === "conflict" || entry.item.trail === "contradicts");
  return ["tick", state, isClash && "clash", entry.id === id && "here"].filter(Boolean).join(" ");
}

function legend(group) {
  if (isFinished(group.entries)) return "Requirements, all passed";
  const left = group.entries.filter(isOpen).length;
  return `${group.title}, ${left ? `${left} left` : "all decided"}`;
}

/** Ticks are a shortcut for the mouse. Everything they do is also in the full list. */
export function drawRun(root, { groups, id }, on) {
  const tip = h("p", { class: "tip", hidden: true });
  const show = (event, entry) => {
    const [tick, all] = [event.target.getBoundingClientRect(), root.getBoundingClientRect()];
    const isLeft = tick.left - all.left < all.width * 0.55;
    tip.textContent = [nameOf(entry), outcome(entry)].filter(Boolean).join(". ");
    tip.style.left = isLeft ? `${tick.left - all.left}px` : "auto";
    tip.style.right = isLeft ? "auto" : `${all.right - tick.right}px`;
    tip.hidden = false;
  };
  root.replaceChildren(...groups.map((group) => h("div", { class: "leg", style: { "--own": group.entries.length } },
    h("div", { class: "ticks", onpointerleave: () => { tip.hidden = true; } }, group.entries.map((entry) =>
      h("span", { class: look(entry, id), onclick: () => on.go(entry.id), onpointerenter: (event) => show(event, entry) }))),
    h("p", {}, legend(group)))), tip);
}

/** What a finished launch came to, and where its answers, dates and results come from. */
function ending({ view, entries }, pages) {
  const answers = plural(entries.filter((entry) => entry.type === "question").length, "question");
  const { live, about } = view.record;
  return [h("p", {}, h("span", { class: "about" }, `${buys(view.deal)}.`), ` ${plural(pages, "page")} read. `,
    h("b", {}, `${answers} answered and ${plural(plannedOf(entries).length, "requirement")} passed.${live ? ` Live since ${live}.` : ""}`)), h("p", {}, about)];
}

/** What this is about, before anything is decided: who buys from whom, for how much, who signed, and what to do. */
function opening({ view, entries }) {
  const [questions, rows] = ["question", "requirement"].map((type) => entries.filter((entry) => entry.type === type).length);
  const pages = view.deal.documents.reduce((sum, paper) => sum + paper.pages, 0);
  if (isFinished(entries)) return ending({ view, entries }, pages);
  const first = questions ? `Settle ${plural(questions, "question")}, then approve` : "Approve";
  return h("p", {}, h("span", { class: "about" }, view.deal.about), ` ${plural(pages, "page")} read. `, h("b", {}, `${first} ${plural(rows, "requirement")}.`), view.is_copy ? h("span", { class: "phone" }, ` ${TRY}`) : null);
}

/** Where the answers and dates on an item come from. An open one shows nothing of the launch record. */
const source = ({ view }, { item }) => (item.decision && view.record?.label ? ` · ${view.record.label}` : null);

/** Where this one stands. The names of the groups are above it while there is room for them. */
function position(state) {
  const { view, entries, groups, id } = state;
  const [entry, note] = [entries.find((one) => one.id === id), id && noteEntry(view, id)];
  if (!entry) return note ? h("p", {}, "A smaller question", note.item.decision ? source(state, note) : ". You can ask it or leave it.") : null;
  const same = entries.filter((one) => one.type === entry.type);
  const [count, from] = [`${same.indexOf(entry) + 1} of ${same.length}`, source(state, entry)];
  const [name, group, space] = entry.type === "requirement"
    ? ["Requirement", STAGES.find(([stage]) => stage === entry.item.ready_by)[1], ""] : ["Question", groups.find((one) => one.id === entry.group).title, "narrow"];
  return h("p", {}, `${name} ${count}`, h("span", { class: from ? `${space} wide` : space }, `, ${inside(group)}`), from);
}

/** What just happened. A question that was asked still has to be sent by a person, so that comes first. */
const news = ({ done, copy, about }) => h("p", { role: "status" }, h("b", {}, `${done} `), copy ? "Nothing has been sent. Copy the question and email it. " : null, about);

function wordsOf(state) {
  const { receipt, view } = state;
  if (receipt) return news(receipt);
  if (isOpening(state)) return opening(state);
  return view.events_backwards ? h("p", { class: "red" }, h("b", { class: "red" }, "Check the plan dates. "), unbroken(view.events_backwards)) : position(state);
}

function actionsOf({ receipt, view }, on) {
  if (receipt) return [receipt.copy ? copier("Copy the question", receipt.copy, on.copy) : null, receipt.undo ? button("Undo", on.undo, { letter: "U" }) : null];
  return view.events_backwards ? [button("Plan dates", on.dates)] : [];
}

/** One line below the ticks. It keeps its height, so the title below stays where it is. */
export function drawSlot(root, state, on) {
  const kind = state.receipt ? "receipt" : isOpening(state) ? "opening" : "";
  root.className = `slot ${kind}`;
  root.closest(".top").classList.toggle("told", Boolean(state.receipt));
  root.replaceChildren(...[wordsOf(state), actionsOf(state, on)].flat().filter(Boolean));
}
