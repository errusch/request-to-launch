// The two moments between decisions: the questions are done, and everything is done.

import { button, copier, h, plural } from "./dom.js";
import { approveWords, cleanOnes, isFinished, isOpen, isUnsettled, isWaiting, PEOPLE, plannedOf, stillToCome } from "./entries.js";
import { linksTo } from "./question.js";

const count = (entries, ...actions) => entries.filter((entry) => actions.includes(entry.item.decision?.action)).length;

/** Who still owes an answer, what they were asked, and the words to send them. */
function awaited({ view, entries }, room, on) {
  const waiting = entries.filter(isWaiting);
  if (!waiting.length) return null;
  return h("div", { class: "awaited" }, h("p", {}, h("b", {}, `Nothing has been sent. ${waiting.length === 1 ? "Copy the question and email it" : "Copy the questions and email them"}.`)), [...new Set(waiting.map((entry) => entry.item.ask))].map((who) => {
    const asked = waiting.filter((entry) => entry.item.ask === who);
    return h("section", {}, h("header", {}, h("h2", {}, `${plural(asked.length, "answer")} to come from ${PEOPLE[who]}`),
      copier(`Copy the ${asked.length === 1 ? "question" : "questions"} for ${PEOPLE[who]}`, view.messages[who], on.copy)), linksTo(asked, room, true));
  }));
}

const between = (what, side) => h("article", { class: "between" }, h("div", { class: "what" }, what), side);

/** Between the questions and the requirements. */
export function pauseView(state, room, on) {
  const rows = state.entries.filter((entry) => entry.type === "requirement" && isOpen(entry));
  const clean = cleanOnes(rows);
  return between([
    h("h1", { tabindex: "-1" }, `Questions done, ${plural(rows.length, "requirement")} next`),
    button("Go to the first one", () => on.go(rows[0].id), { main: true, letter: "A" }),
    clean.length > 1 ? h("section", {}, h("h2", {}, `${clean.length} of them have no questions and no changes`),
      linksTo(clean, room), button(approveWords(clean), () => on.approveAll(clean))) : null,
  ], awaited(state, room, on));
}

const DATES = { kickoff: "Kickoff", work_start: "Work starts", testing: "Testing starts", go_live: "Go-live" };

/** Plan dates that are missing, over, or run backwards have to be put right before the plan is sent. */
function datesFirst({ events, events_warning: warning, events_backwards: isBackwards }, on) {
  const missing = Object.keys(DATES).filter((name) => !events[name]);
  if (!missing.length && !warning) return null;
  const isNone = missing.length === Object.keys(DATES).length;
  return h("section", { class: "first" },
    h("h2", {}, isNone ? "No plan date is set" : missing.length ? `Not set yet: ${missing.map((name) => DATES[name]).join(", ")}` : isBackwards ? "The plan dates run backwards" : "A plan date has passed"),
    h("p", {}, warning ?? "Work without a date of its own goes to Jira with no due date. Set the plan dates first, then send the plan."),
    button("Set the plan dates", on.dates, { main: isNone }));
}

/** Approvals that are older than the end of a question on them. */
function readAgain(entries, room) {
  const older = entries.filter(({ type, item }) => type === "requirement" && item.since?.length);
  return older.length ? h("section", { class: "first" }, h("h2", {}, older.length === 1
    ? "A question on this was closed after you approved it. Read its test again."
    : "Questions on these were closed after you approved them. Read their tests again."), linksTo(older, room, true)) : null;
}

/** Requirements that were approved as they are, although nobody has settled which of their pages is right. */
function stillSplit(entries, room) {
  const split = entries.filter(({ type, item }) => type === "requirement" && isUnsettled(item));
  return split.length ? h("section", { class: "first" }, h("h2", {}, `The pages still disagree on ${plural(split.length, "requirement")}`),
    h("p", {}, `Open ${split.length === 1 ? "it" : "each one"} and use Change to write down which page is right.`), linksTo(split, room, true)) : null;
}

/** What happens with a finished list. A copy on the web sends nothing. */
const sending = ({ send, is_copy: isCopy }, on) => (isCopy
  ? [h("p", {}, "On your own computer, the tool puts the plan in Jira and links it to the deal in Salesforce.")]
  : [h("p", {}, "To send the plan, paste this command into a terminal on this computer and press Return:"),
    h("p", { class: "command" }, h("code", {}, send), copier("Copy", send, on.copy)),
    h("p", { class: "quiet" }, "It adds a task in Jira for each requirement and each question, and updates the deal in Salesforce with where the launch stands. You can run it again at any time. It only sends what has changed.")]);

/** The launch is over, so there is nothing left to send. */
const overView = ({ view: { record }, entries }) => between([
  h("h1", { tabindex: "-1" }, record.live ? `Live since ${record.live}` : "Every test has passed"),
  h("p", { class: "lead" }, `All ${plannedOf(entries).length} requirements passed their tests.`),
  h("p", {}, h("a", { href: "status.html" }, "See the launch week by week")),
  h("p", { class: "quiet" }, record.about),
]);

export function endView(state, room, on) {
  const { view, entries } = state;
  if (view.record && isFinished(entries)) return overView(state);
  const [planned, out, owed] = [count(entries, "approve", "change"), count(entries, "leave_out"), stillToCome(entries)];
  const isOne = /^1 [a-z ]+$/.test(owed) && !owed.includes(" and ");
  return between([
    h("h1", { tabindex: "-1" }, "Every decision is made"),
    h("p", { class: "lead" }, `${plural(planned, "requirement goes", "requirements go")} into the launch plan${out ? `, ${out} ${out === 1 ? "is" : "are"} left out` : ""}. `,
      owed ? `${owed} ${isOne ? "is" : "are"} still to come. The work that depends on ${isOne ? "it" : "them"} waits in Jira.` : null),
    view.is_copy ? null : datesFirst(view, on), readAgain(entries, room), stillSplit(entries, room), sending(view, on),
  ], awaited(state, room, on));
}
