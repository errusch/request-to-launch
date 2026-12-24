// A requirement on the main stage: what has to be true, its launch test, then line by line the pages it came from.

import { button, copier, h, inside, list, plural } from "./dom.js";
import { aboutRow, linesOf, outcome, PEOPLE, questionsIn, stateOf, unbroken } from "./entries.js";
import { linksTo } from "./question.js";
import { clash, pairs, spread } from "./sides.js";
import { spoken, STOPS, trail } from "./trail.js";

const SIDE = { vendor: "The vendor", customer: "The customer", both: "Both sides" };
const PAPER = { asked: "the request", promised: "the proposal" };
const COUNTS = {
  yes: (paper) => `It still counts because ${paper} is part of the contract.`,
  no: (paper) => `Nobody owes this yet, because ${paper} is not part of the contract.`,
  unclear: (paper) => `The contract does not make clear whether ${paper} still counts.`,
};

// The heading, the test and the facts

function progress(task) {
  if (!task) return null;
  const by = task.by ? `, by ${task.by}` : "";
  const said = task.done ? `Done${task.on ? ` on ${task.on}` : ""}${by}.` : task.started ? "Started." : "Not started yet.";
  return h("p", {}, "Jira task ", task.url ? h("a", { href: task.url, target: "_blank", rel: "noreferrer" }, task.key) : task.key, `. ${said}`);
}

/** The trail from the first request to the launch test. The test is passed once Jira or the launch record says so. */
function path(row, view) {
  const task = view.jira.items[row.id];
  return h("div", { class: "path" },
    h("ol", { class: "stops", "aria-hidden": "true" }, STOPS.map(([, name]) => h("li", {}, name))),
    trail(row, view.standing, Boolean(row.passed || task?.done)), h("p", { class: "sr" }, spoken(row)),
    row.passed ? h("p", {}, `The test passed on ${row.passed}.`) : null, progress(task));
}

/** Who signs off. Empty can mean that the documents name nobody, or that somebody took the name out here. */
const signsOff = ({ accepted_by: role, decision }) => role ?? ("accepted_by" in (decision?.changes ?? {}) ? "Nobody yet" : "Not named in the documents");

function facts(row, room) {
  const after = row.depends_on.map(room.find).filter(Boolean);
  const late = row.too_early_for.map((id) => room.find(id).item.text);
  const lines = [
    ["Proof to keep", row.evidence ? `${row.evidence.replace(/\.$/, "")}.` : "Nothing named yet"],
    ["Who delivers it", `${SIDE[row.owner]}${row.owner_role ? `. ${row.owner_role}` : ""}`],
    ["Who signs off", signsOff(row)],
    ["Work on it starts", row.starts],
    ["Due", row.due.over ? h("span", { class: "red" }, row.due.said) : row.due.said],
    ["Too early", late.length ? h("span", { class: "red" }, `It is due before the work it comes after: ${late.join("; ")}.`) : null],
    ["Needed from the customer first", row.needs],
    ["Comes after", after.length ? linksTo(after, room) : null],
  ];
  return h("dl", { class: "facts" }, lines.filter(([, said]) => said).map(([name, said]) => [h("dt", {}, name), h("dd", {}, typeof said === "string" ? unbroken(said) : said)]));
}

// Its lines and their pages

/** What stands where the contract has no words of its own. */
function missing(strips, standing) {
  const from = strips.promised?.length ? "promised" : "asked";
  return h("div", { class: "absent" }, h("p", {}, "The contract itself does not say this."),
    h("p", { class: "quiet" }, COUNTS[standing[from]](PAPER[from])));
}

/** What stands where no earlier page was found. It speaks only of the pages that were read. */
const unasked = ({ origin }) => h("div", { class: "absent" }, h("p", {}, "Only the contract says this."),
  origin ? h("p", { class: "quiet" }, `It comes from ${inside(origin)}, which is now part of the contract.`) : null);

/** The pages of one line that say different things, on either side of the fold. */
function disagreement(line, all, room) {
  const own = line.strips[line.fork.stop].filter((x) => line.fork.pages.includes(x.page));
  const others = all.filter((x) => !own.includes(x));
  const { a, b, rest } = own.length > 1 ? clash(own) : { a: own, b: [], rest: [] };
  if (b.length) return [spread(a, b, room, { isClash: true }), pairs([...rest, ...others], room)];
  return [spread(a, others.slice(0, 1), room), pairs(others.slice(1), room)];
}

function pagesOf(line, room) {
  const { asked = [], promised = [], signed = [] } = line.strips;
  if (line.fork) return disagreement(line, [...asked, ...promised, ...signed], room);
  if (!signed.length) return spread([...promised, ...asked], missing(line.strips, room.view.standing), room);
  const before = asked.length ? asked : promised;
  if (before.length) return [spread(before, signed, room), pairs(asked.length ? promised : [], room)];
  return room.view.deal.documents.length > 1 ? spread(unasked(line), signed, room) : pairs(signed, room);
}

/** One button for each line. A line that has been on screen is filled. */
const lineButtons = (lines, at, seen, on) => h("div", { class: "dots" }, lines.map((line, i) => h("button", {
  type: "button", class: seen.includes(line.id) ? "dot seen" : "dot", "aria-current": i === at ? "true" : null,
  "aria-label": `Line ${i + 1}, ${seen.includes(line.id) ? "seen" : "not seen yet"}`, onclick: () => on.line(i),
}, String(i + 1))));

/** One line of the requirement, its pages, and the way to the next one. */
export function lineStage(row, { line: at, seen }, room, on) {
  const lines = linesOf(row);
  const line = lines[at];
  const isLeft = at < lines.length - 1 && lines.some((one) => !seen.includes(one.id));
  const isSame = row.lines.length === 1; // the heading of the page already says it
  return h("section", { class: "lines", "aria-label": "What it covers" },
    h("div", { class: "linebar" },
      h("div", { class: "linetext", "aria-live": "polite" },
        lines.length > 1 ? h("p", { class: "quiet num" }, `Line ${at + 1} of ${lines.length}. `,
          h("b", { class: line.trail === "contradicts" ? "red" : null }, `${line.result}.`)) : null,
        isSame ? null : h("h2", {}, unbroken(line.text)), line.change ? h("p", { class: "change" }, unbroken(line.change)) : null),
      lines.length > 1 ? h("div", { class: "linenav" }, lineButtons(lines, at, seen, on),
        button("Previous line", () => on.line(at - 1), { letter: "K", disabled: at === 0 }),
        button("Next line", () => on.line(at + 1), { letter: "J", main: isLeft, disabled: at === lines.length - 1 })) : null),
    pagesOf(line, room));
}

// What else a person has to know

/** Says which pages disagree when no single line shows them side by side. */
function behindFork({ fork, lines }) {
  if (!fork?.question || lines.some((line) => line.trail === "contradicts")) return null;
  return h("p", {}, `Contract pages ${list(fork.pages.map(String))} disagree. The question on that is below.`);
}

/** What has changed since somebody approved it, and what still has to be signed. */
function warnings(row, room) {
  const names = (ids) => ids.map((id) => room.view.problems.find((p) => p.id === id).title).join("; ");
  return [
    row.unsigned.length ? h("p", { class: "red" }, "It waits for a signed amendment, because an answer below changes the contract.") : null,
    row.since.length ? h("p", { class: "red" }, `This was closed after you approved the requirement: ${names(row.since)}. Read the launch test again.`) : null,
  ];
}

/** A smaller question: what is missing, the words to ask, and a way to send them. */
export function noteItem(note, room, on) {
  const entry = room.find(note.id);
  const done = note.decision ? { type: "question", item: note } : null;
  return h("li", {},
    entry ? h("a", { href: `#${note.id}`, onclick: (event) => { event.preventDefault(); on.jump(note.id); } }, unbroken(note.title)) : h("b", {}, unbroken(note.title)),
    done ? h("span", { class: stateOf(done) }, outcome(done)) : null,
    h("p", {}, unbroken(note.detail)),
    h("p", { class: "ask" }, h("b", {}, `Question for ${PEOPLE[note.ask]}. `), questionsIn(note.question).map((question) => h("span", {}, unbroken(question)))),
    copier("Copy the question", questionsIn(note.question).join("\n"), on.copy));
}

/** The lines a person took out, in their own words. */
function leftOut(row) {
  const out = row.lines.filter((line) => line.left_out);
  if (!out.length || row.decision?.action !== "change") return null;
  return h("section", { class: "more" }, h("h2", {}, `${plural(out.length, "line")} left out`),
    h("ul", { class: "links" }, out.map((line) => h("li", {}, unbroken(line.text)))),
    row.decision.note ? h("p", { class: "quiet" }, `Reason: ${row.decision.note}`) : null);
}

export function requirementView({ item }, state, room, on) {
  const { questions, notes } = aboutRow(item, room.view);
  const open = item.open.length;
  return [
    h("div", { class: "title" },
      h("p", { class: `kicker${item.trail === "contradicts" ? " red" : ""}` }, `${item.result}.`,
        open ? ` ${plural(open, "question is", "questions are")} open.` : null),
      h("h1", { tabindex: "-1" }, unbroken(item.text)), path(item, room.view), behindFork(item), warnings(item, room),
      questions.length ? h("section", { class: "asked", id: "asked" },
        h("h2", {}, questions.length === 1 ? "The question on it" : "The questions on it"), linksTo(questions.map((p) => room.find(p.id)), room)) : null),
    h("div", { class: "why" }, h("h2", {}, "Launch test"), h("p", { class: "test" }, unbroken(item.test)), facts(item, room)),
    h("div", { class: "pages" }, lineStage(item, state, room, on)),
    leftOut(item),
    notes.length ? h("section", { class: "more" }, h("h2", {}, notes.length === 1 ? "A smaller question on it" : "Smaller questions on it"),
      h("p", { class: "quiet" }, `No work waits for ${notes.length === 1 ? "it" : "them"}.`), h("ul", { class: "links notes" }, notes.map((note) => noteItem(note, room, on)))) : null,
  ];
}
