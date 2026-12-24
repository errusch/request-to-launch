// The decisions in the order they come, what each one is called, and what was decided.

import { h, list, plural } from "./dom.js";

const WORST_FIRST = ["contradicts", "promised_only", "asked_only", "partly", "changed", "new_in_contract", "kept"];
const LEVELS = [["before_work", "Settle before work starts"], ["before_launch", "Settle before go-live"]];
const ROWS = ["rows", "Requirements to approve"];
const NOTE = "note";
export const STAGES = [["work_start", "In place before work starts"], ["testing", "Ready before testing starts"], ["go_live", "Done before go-live"]];

export const KINDS = {
  conflict: "Pages disagree",
  price: "Price not clear",
  promised_not_signed: "In the proposal, not in the contract itself",
  no_date: "No date",
  vague: "Details missing",
  unanswered: "Never answered",
  blank: "Left blank",
  fact: "Not in the papers",
};
export const PEOPLE = { customer: "the customer", vendor: "the vendor", sales: "sales", finance: "finance", legal: "legal" };
const SIGNATURE = "It waits for a signed amendment";

/** What kind of question it is. A conflict on a single page is that page against itself. */
export function kindOf(item) {
  const pages = new Set(item.strips.map(({ doc, page }) => `${doc} ${page}`));
  return item.kind === "conflict" && pages.size === 1 ? "This page disagrees with itself" : KINDS[item.kind];
}

// Every decision, in order

const questionEntry = (item) => ({ id: item.id, type: "question", group: item.level, item });

/** What blocks the work, what blocks go-live, then the requirements by stage. Smaller questions are not in this list. */
export function entriesOf(view) {
  const questions = LEVELS.flatMap(([level]) => view.problems.filter((p) => p.level === level).map(questionEntry));
  return [...questions, ...view.rows.map((item) => ({ id: item.id, type: "requirement", group: ROWS[0], item }))];
}

/** A smaller question as an entry, so it can be opened and asked like any other. Nobody has to decide it. */
export function noteEntry(view, id) {
  const item = view.problems.find((p) => p.id === id && p.level === NOTE);
  return item ? questionEntry(item) : null;
}

export const isNote = (entry) => entry.item.level === NOTE;

export const groupsOf = (entries) =>
  [...LEVELS, ROWS].map(([id, title]) => ({ id, title, entries: entries.filter((e) => e.group === id) })).filter((g) => g.entries.length);

export const stagesOf = (entries) =>
  STAGES.map(([id, title]) => ({ id, title, entries: entries.filter((e) => e.item.ready_by === id) })).filter((g) => g.entries.length);

// Where one stands

export const nameOf = (entry) => entry.item.title ?? entry.item.text;
export const isOpen = (entry) => !entry.item.decision;
export const isWaiting = (entry) => entry.item.decision?.action === "ask";
/** A question that needs nothing more from the person who was asked. */
export const isClosed = ({ decision }) => ["answered", "settled", "not_a_problem"].includes(decision?.action);
/** Its answer changes the contract, and nobody has written down that the amendment is signed. */
export const isUnsigned = (entry) => entry.type === "question" && Boolean(entry.item.unsigned);

/** It was approved as it is, although its pages disagree and nobody has written down which page is right. */
export const isUnsettled = ({ decision, disagrees, open = [], unsigned = [] }) => decision?.action === "approve" && disagrees && !open.length && !unsigned.length;

/** What an approved requirement still waits for, or what has changed since. */
function approved(said, item) {
  const { open = [], unsigned = [], since = [] } = item;
  const waits = [open.length ? plural(open.length, "answer") : null, unsigned.length ? "a signed amendment" : null].filter(Boolean);
  return [said, waits.length ? `It waits for ${list(waits)}` : null, since.length ? "A question on it was closed after that" : null,
    isUnsettled(item) ? "Its pages still disagree" : null].filter(Boolean).join(". ");
}

const DONE = {
  approve: (item) => approved("Approved", item),
  change: (item) => approved("Approved with changes", item),
  leave_out: () => "Left out",
  ask: (item) => `Waiting for ${PEOPLE[item.ask]}`,
  answered: (item) => (item.unsigned ? `Answered. ${SIGNATURE}` : "Answered"),
  settled: () => "Settled",
  not_a_problem: () => "Not a problem",
};
export function outcome(entry) {
  if (isOpen(entry)) return null;
  return entry.item.passed ? `Passed on ${entry.item.passed}` : DONE[entry.item.decision.action](entry.item);
}

/** Something still has to come in, or be read again, before this one is finished. */
export function isHeld({ item }) {
  const { action } = item.decision ?? {};
  if (item.passed) return false;
  if (action === "ask" || (action === "answered" && item.unsigned)) return true;
  return ["approve", "change"].includes(action) && Boolean(item.open?.length || item.unsigned?.length || item.since?.length || isUnsettled(item));
}

/** Green is for what is finished. What still waits for something stays neutral. */
export const stateOf = (entry) => (isHeld(entry) ? "state waits" : "state");

/** How much hangs on the answer to a question. A smaller question, or one that is closed, holds nothing up. */
export function hangsOn({ rows, level, decision, unsigned }) {
  if (!rows.length) return "No requirement in the plan depends on this.";
  const isHolding = level !== NOTE && (!decision || decision.action === "ask" || unsigned);
  if (isHolding) return `${plural(rows.length, "requirement waits", "requirements wait")} for this.`;
  return `It is about ${plural(rows.length, "requirement")}.${level === NOTE ? " No work waits for it." : ""}`;
}

/** What a person has to know before approving a requirement. It never says that all is well while pages disagree. */
export function beforeApproving({ open, unsigned, problems, disagrees }) {
  if (open.length) {
    return `${plural(open.length, "question is", "questions are")} still open. You can approve the wording now, and the task waits for the ${open.length === 1 ? "answer" : "answers"}.`;
  }
  if (unsigned.length) return `${SIGNATURE}. You can approve the wording now, and the task waits for the signatures.`;
  if (disagrees) return "Its pages disagree. Use Change to write down which page is right before you approve it.";
  return problems.length ? "No open question blocks it." : "It has no questions.";
}

// Moving on

/** The next one that still needs a decision, looking ahead from here and then from the top. */
export function nextOpen(entries, id) {
  const at = entries.findIndex((entry) => entry.id === id);
  return [...entries.slice(at + 1), ...entries.slice(0, Math.max(at, 0))].find(isOpen) ?? null;
}

/** What pressing Undo once more would take back, so nobody loses another decision by surprise. */
export function nextUndo(steps, entries) {
  if (!steps) return "";
  const [first] = steps;
  const entry = entries.find(({ id }) => id === first.id);
  const name = steps.length > 1 ? `${steps.length} approvals` : entry ? nameOf(entry) : "a smaller question";
  return ` The next Undo takes back: ${name}`;
}

/** The requirements that are in the plan, or will be. */
export const plannedOf = (entries) => entries.filter(({ type, item }) => type === "requirement" && item.decision?.action !== "leave_out");
/** The launch is over: every requirement in the plan has passed its test. */
export const isFinished = (entries) => plannedOf(entries).length > 0 && plannedOf(entries).every(({ item }) => item.passed);

/** Requirements a person can approve together: no question on them, nothing new, nothing changed, not decided yet. */
export const cleanOnes = (entries) => entries.filter((e) => e.type === "requirement" && e.item.clean && isOpen(e));

/** What one press approves: how many requirements, why they can go together, and how many lines they hold. */
export const approveWords = (entries) =>
  `Approve ${entries.length} without questions or changes, ${plural(entries.reduce((sum, entry) => sum + linesOf(entry.item).length, 0), "line")} in all`;

/** The lines of a requirement, the ones that need a careful look first. */
export const linesOf = (row) =>
  row.lines.filter((line) => !line.left_out).sort((a, b) => WORST_FIRST.indexOf(a.trail) - WORST_FIRST.indexOf(b.trail));

/** The questions and notes on a requirement. Pages that disagree come first. */
export function aboutRow(row, view) {
  const all = row.problems.map((id) => view.problems.find((p) => p.id === id));
  const questions = all.filter((p) => p.level !== NOTE);
  return {
    questions: [...questions.filter((p) => p.kind === "conflict"), ...questions.filter((p) => p.kind !== "conflict")],
    notes: all.filter((p) => p.level === NOTE),
  };
}

/** What other people still owe: "3 answers and 1 signed amendment", or null when nothing is missing. */
export function stillToCome(entries) {
  const [answers, signatures] = [entries.filter(isWaiting).length, entries.filter(isUnsigned).length];
  return list([answers ? plural(answers, "answer") : null, signatures ? plural(signatures, "signed amendment") : null].filter(Boolean)) || null;
}

export function leftToDo(entries) {
  const open = entries.filter(isOpen).length;
  const waiting = entries.filter((entry) => isWaiting(entry) || isUnsigned(entry)).length;
  if (open) return `${open} to decide${waiting ? `, ${waiting} waiting` : ""}`;
  if (waiting) return `All decided, ${stillToCome(entries)} to come`;
  return isFinished(entries) ? `All ${plannedOf(entries).length} passed` : "All decided";
}

const MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec";
const TOGETHER = new RegExp(`(\\b[a-z]{1,6}-[a-z]{1,6}\\b|\\b[a-z]-[a-z]+|pages? \\d+(?: to \\d+)?|\\b(?:${MONTHS})\\.? \\d{1,2}\\b)`, "i");

/** One or two questions stay a sentence. More of them about one subject are read one by one. */
export const questionsIn = (text) => (text.split("?").length > 3 ? text.split(/(?<=\?)\s+/) : [text]);

/** The same words, but "go-live", "read-only", "e-signature", "page 768" and "May 3" never break across two rows. */
export const unbroken = (text) => text.split(TOGETHER).filter(Boolean).map((part) => (TOGETHER.test(part) ? h("span", { class: "unbroken" }, part) : part));
