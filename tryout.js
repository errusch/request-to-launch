// In a copy on the web there is no program to ask. A decision stays in this window, so a visitor can try every button.
// ``first`` is the deal without any decision. Everything is worked out from it, the way the program does it.
// A finished launch brings the decisions of its record along in ``made``, with the dates only the program can work out.

import { PEOPLE, questionsIn } from "./entries.js";

const CLOSED = ["answered", "settled", "not_a_problem"];
const IN_PLAN = ["approve", "change"];
const NOTE = "note";

const isClosed = ({ decision }) => CLOSED.includes(decision?.action);
const isUnsigned = ({ decision }) => decision?.action === "answered" && Boolean(decision.answer?.changes_contract) && !decision.answer.signed_on;
const namesOf = (items) => items.map(({ id }) => id);

const made = ({ action, note = "", changes = {}, answer = null, made_at: at }) =>
  ({ action, by: "Visitor", at: at ?? new Date().toISOString(), note, changes, answer });

/** A question with the decision on it. ``left`` holds the requirements that were left out. They no longer wait for it. */
function questionWith(item, decision, left) {
  const now = { ...item, decision };
  return { ...now, question: decision?.changes?.question ?? item.question, unsigned: isUnsigned(now), rows: item.rows.filter((id) => !left.has(id)) };
}

/** The dates on a requirement. A visitor cannot set one, so a due date in a decision is always one that came with the copy. */
function datesOf({ id }, decision, made) {
  if (!made || !decision) return {};
  const { passed, ...dates } = made.rows[id];
  // A decision that was taken back and put back is a new object that keeps the moment it was made.
  if (decision.at === made.decisions[id]?.at) return { ...dates, passed };
  return decision.changes?.due ? dates : {};
}

/** A requirement with the decision on it, and with what is still open on it. */
function requirementWith(row, decision, questions, made) {
  const isStillOpen = (id) => questions.get(id).level !== NOTE && !isClosed(questions.get(id));
  const on = row.problems.map((id) => questions.get(id));
  const dates = datesOf(row, decision, made);
  // Once the test has passed, a smaller point that was closed late changes nothing.
  const later = on.filter((one) => !(dates.passed && one.level === NOTE));
  return {
    ...row, ...decision?.changes, ...dates, decision,
    lines: row.lines.map((line) => ({ ...line, open: line.problems.filter(isStillOpen) })),
    open: row.problems.filter(isStillOpen),
    unsigned: namesOf(on.filter(isUnsigned)),
    disagrees: row.disagrees && !on.some((one) => one.kind === "conflict" && isClosed(one)),
    since: IN_PLAN.includes(decision?.action) ? namesOf(later.filter((one) => isClosed(one) && one.decision.at > decision.at)) : [],
  };
}

/** What each person was asked, ready to copy. */
function messagesFor(questions, title) {
  const asked = questions.filter(({ decision }) => decision?.action === "ask");
  return Object.fromEntries([...new Set(asked.map(({ ask }) => ask))].map((who) => {
    const parts = asked.filter(({ ask }) => ask === who).map(({ question, see }, i) => `${i + 1}. ${questionsIn(question).join("\n   ")}${see ? `\n   ${see}` : ""}`);
    return [who, `${[`Questions for ${PEOPLE[who]} about the ${title}`, ...parts].join("\n\n")}\n`];
  }));
}

/** The whole page with these decisions on it. */
function withDecisions(first, decided, events) {
  const left = new Set(namesOf(first.rows).filter((id) => decided.get(id)?.action === "leave_out"));
  const problems = first.problems.map((item) => questionWith(item, decided.get(item.id), left));
  const questions = new Map(problems.map((item) => [item.id, item]));
  const rows = first.rows.map((row) => requirementWith(row, decided.get(row.id), questions, first.made));
  return {
    ...first, events, rows, problems, messages: messagesFor(problems, first.deal.title),
    counts: { ...first.counts, requirements_decided: rows.filter(({ decision }) => decision).length,
      to_settle_decided: problems.filter(({ level, decision }) => level !== NOTE && decision).length },
  };
}

/** The page after one more step: a decision, or one taken back. */
export function tried(first, now, action, body) {
  const decided = new Map([...now.rows, ...now.problems].map(({ id, decision }) => [id, decision]));
  for (const id of body.ids ?? [body.id]) decided.set(id, action === "undo" ? null : made(body));
  return withDecisions(first, decided, now.events);
}

/** A finished launch, with everything in its record. */
export const finished = (first) => withDecisions(first, new Map(Object.entries(first.made.decisions)), first.made.events);
