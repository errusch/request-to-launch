// The decision: the question in its exact words, or a note on the requirement, and the choices.

import { button, copier, h, link, list, plural } from "./dom.js";
import { beforeApproving, isNote, isUnsigned, isWaiting, leftToDo, linesOf, outcome, PEOPLE, questionsIn, stateOf } from "./entries.js";
import { draftsOf, formFor } from "./forms.js";

const day = (stamp) => new Date(stamp).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
const opens = (form) => ({ "data-form": form });

const oneByOne = (text) => questionsIn(text).map((question) => h("span", {}, question));

// What stands beside the buttons

/** The exact words that will be asked. On a phone two lines show until somebody taps. */
function wording(item, on) {
  const text = h("p", { class: "ask clamp", tabindex: "-1" }, oneByOne(item.question));
  const count = questionsIn(item.question).length;
  const more = link(count > 1 ? `Show all ${count} questions` : "Show the whole question", () => { text.classList.remove("clamp"); more.remove(); text.focus({ preventScroll: true }); }, { class: "link phone" });
  requestAnimationFrame(() => text.scrollHeight <= text.clientHeight + 1 && more.remove());
  return [h("h2", {}, `Question for ${PEOPLE[item.ask]} `, link("Reword it", () => on.form("reword"), opens("reword"))), text, more];
}

const PARTS = { text: "the requirement", test: "the launch test", evidence: "the proof to keep", owner: "who delivers it", owner_role: "the role",
  accepted_by: "who signs off", needs: "what the customer supplies first", ready_by: "the stage", start: "the day work on it starts", due: "the due date" };

/** What was changed, and which lines were taken out. */
function changed({ decision, lines = [] }) {
  const parts = Object.keys(PARTS).filter((name) => name in decision.changes).map((name) => PARTS[name]);
  const out = lines.filter((line) => line.left_out);
  return [
    parts.length ? h("p", {}, `Changed here: ${list(parts)}.`) : null,
    out.length ? h("p", {}, `Left out here: ${plural(out.length, "line")}.`) : null,
  ];
}

const answered = ({ by_role: who, date, where, text, changes_contract: isChange, signed_on: signed }) => [
  h("p", {}, `${who} on ${day(`${date}T12:00`)}:`), h("p", { class: "said" }, text),
  h("p", {}, `Written down here: ${where.replace(/\.$/, "")}.`),
  isChange && signed ? h("p", {}, `The amendment was signed on ${day(`${signed}T12:00`)}.`) : null,
  isChange && !signed ? h("p", {}, "This changes the contract. The plan waits until you add the day the amendment was signed.") : null,
];

/** What "Open it again" throws away, said before anybody presses it. */
function loses({ action, note, changes }) {
  const what = action === "answered" ? "this answer" : Object.keys(changes).length ? "these changes" : note ? "this reason" : null;
  return what ? h("p", { class: "quiet" }, `"Open it again" throws ${what} away.`) : null;
}

function asked({ item }, on) {
  return [h("p", { class: "ask" }, oneByOne(item.question)),
    h("p", { class: "send" }, h("b", {}, "Nothing has been sent. Copy the question and email it."), copier("Copy the question", questionsIn(item.question).join("\n"), on.copy))];
}

const isOutdated = ({ type, item }) => type === "requirement" && Boolean(item.since?.length);

function made(entry, { view }, on) {
  const { id, item: { decision, passed } } = entry;
  const unusable = (view.unusable?.[id] ?? []).map((name) => PARTS[name] ?? "a date");
  return [
    h("p", {}, h("b", { class: stateOf(entry) }, `${outcome(entry)}.`), ` ${passed ? "Approved" : "Decided"} on ${day(decision.at)}.`),
    isOutdated(entry) ? h("p", { class: "red" }, h("b", {}, "Read the launch test again, then keep the approval or change it.")) : null,
    unusable.length ? h("p", { class: "red" }, `What was saved for ${list(unusable)} cannot be used, so the page shows what the documents say instead. Press Change to set it again.`) : null,
    changed(entry.item), decision.note ? h("p", { class: "said" }, decision.note) : null,
    decision.answer ? answered(decision.answer) : null, isWaiting(entry) ? asked(entry, on) : null, loses(decision),
  ];
}

export const unseen = (row, seen) => linesOf(row).filter((line) => !seen.includes(line.id)).length;

/** Goes to the first line nobody has seen yet. */
function toMissed(item, seen, on) {
  const lines = linesOf(item);
  const at = lines.findIndex((line) => !seen.includes(line.id));
  return link(lines.length > 1 ? `Show line ${at + 1}` : "Show it", () => on.line(at));
}

function beforeApproval({ item }, { seen, isSure }, on) {
  const hidden = unseen(item, seen);
  if (isSure && hidden) return h("p", {}, h("b", {}, `${plural(hidden, "line has", "lines have")} not been shown yet.`), " Approve it anyway? ", toMissed(item, seen, on));
  return [h("p", {}, beforeApproving(item)), hidden ? h("p", { class: "quiet" }, `${plural(hidden, "line")} not seen yet. `, toMissed(item, seen, on)) : null];
}

/** Words somebody typed and did not save. */
const kept = (id, on) => draftsOf(id).slice(0, 1).map((name) =>
  h("p", {}, "What you typed is kept, but it is not saved. ", link("Keep writing", () => on.form(name))));

// The buttons

function questionChoices({ item }, on) {
  return [
    button(`Ask ${PEOPLE[item.ask]}`, () => on.decide({ action: "ask" }), { letter: "A", main: true }),
    button("Record the answer", () => on.form("answer"), { letter: "R", ...opens("answer") }),
    button("Settled", () => on.form("settled"), { letter: "S", ...opens("settled") }),
    button("Not a problem", () => on.form("not_a_problem"), { letter: "N", ...opens("not_a_problem") }),
  ];
}

/** The warning has no single key, so a second press never approves what nobody was shown.
 *  While pages disagree and no question asks about it, somebody has to write down which page is right, so Change leads. */
function rowChoices({ item }, { seen, isSure }, on) {
  const hidden = unseen(item, seen);
  const isSplit = item.disagrees && !item.open.length && !item.unsigned.length;
  return [
    isSure && hidden ? [button("Approve anyway", () => on.approve(true)), button("Not yet", on.notYet)]
      : button("Approve", () => on.approve(false), { letter: "A", main: !hidden && !isSplit }),
    button("Change", () => on.form("change"), { letter: "C", main: isSplit, ...opens("change") }),
    button("Leave out", () => on.form("leave_out"), { letter: "L", ...opens("leave_out") }),
  ];
}

const EDITS = { answered: ["Change the answer", "answer"], settled: ["Change the reason", "settled"], not_a_problem: ["Change the reason", "not_a_problem"],
  leave_out: ["Change the reason", "leave_out"], approve: ["Change", "change"], change: ["Change", "change"] };

/** What can still be done after a decision. Its words come back into the form, so nothing has to be typed twice. */
function madeChoices(entry, on) {
  const { action, note, changes } = entry.item.decision;
  const [label, form] = EDITS[action] ?? [];
  return [
    isWaiting(entry) ? button("Record the answer", () => on.form("answer"), { letter: "R", main: true, ...opens("answer") }) : null,
    isOutdated(entry) ? button("Keep it approved", () => on.decide({ action, note, changes }), { letter: "A" }) : null,
    isUnsigned(entry) ? button("Add the signing date", () => on.form("answer", "signed_on"), { letter: "D", main: true, ...opens("answer") }) : null,
    form ? button(label, () => on.form(form), { letter: "C", ...opens(form) }) : null,
    button("Open it again", on.reopen, { letter: "O" }),
  ];
}

function turn({ entries, id }, on) {
  const at = entries.findIndex((entry) => entry.id === id);
  return h("div", { class: "turn" },
    button("Back", () => on.step(-1), { disabled: at === 0, "aria-keyshortcuts": "ArrowLeft" }),
    h("p", { class: "num", title: leftToDo(entries) }, `${at + 1} of ${entries.length}`),
    button("Next", () => on.step(1), { disabled: at === entries.length - 1, "aria-keyshortcuts": "ArrowRight" }));
}

/** An open form is left alone, so a redraw never touches the words in it. */
function drawForm(root, { form, undone, seen, view }, { id, type, item }, on) {
  const node = formFor(form, item, item.decision ?? undone[id], on, view.is_copy);
  const hidden = type === "requirement" ? unseen(item, seen) : 0;
  node.querySelector(".foot .quiet").textContent = hidden ? `${plural(hidden, "line has", "lines have")} not been shown yet.` : "";
  if (!root.contains(node)) root.replaceChildren(node);
}

export function drawDock(root, state, entry, on) {
  root.classList.toggle("open", Boolean(entry && state.form));
  root.hidden = !entry;
  if (!entry) return root.replaceChildren();
  if (state.form) return drawForm(root, state, entry, on);
  const isDecided = Boolean(entry.item.decision);
  const isQuestion = entry.type === "question";
  const note = isDecided ? made(entry, state, on) : isQuestion ? wording(entry.item, on) : beforeApproval(entry, state, on);
  const choices = isDecided ? madeChoices(entry, on) : isQuestion ? questionChoices(entry, on) : rowChoices(entry, state, on);
  return root.replaceChildren(h("div", { class: "note", tabindex: "-1" }, note, kept(entry.id, on)),
    h("div", { class: "choices" }, choices), isNote(entry) ? "" : turn(state, on));
}
