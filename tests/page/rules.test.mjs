// The rules behind the page, tested without a browser. Run with: node --test tests/page/rules.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";

globalThis.matchMedia = () => ({ matches: false });
globalThis.document = { createElement: () => { throw new Error("The rules do not draw."); } };
const WEB = "../../src/request_to_launch/web";
const { aboutRow, cleanOnes, entriesOf, groupsOf, leftToDo, linesOf, nextOpen, outcome, stagesOf } = await import(`${WEB}/entries.js`);
const { braced, isProse, part } = await import(`${WEB}/crop.js`);
const { unseen } = await import(`${WEB}/dock.js`);
const { dueFrom } = await import(`${WEB}/forms.js`);
const { across, clash } = await import(`${WEB}/sides.js`);
const { shape, short, spoken } = await import(`${WEB}/trail.js`);

const stops = (asked, promised, signed) => ({ asked, promised, signed });
const line = (id, trail, changes = {}) => ({ id, trail, stops: stops([1], [2], [3]), problems: [], ...changes });
const row = (id, readyBy = "testing", changes = {}) => ({ id, text: id, ready_by: readyBy, trail: "kept", lines: [line(`${id}.1`, "kept")], problems: [], clean: true, decision: null, ...changes });
const problem = (id, level, changes = {}) => ({ id, title: id, level, kind: "conflict", ask: "vendor", rows: [], strips: [], decision: null, ...changes });
const strip = (doc, page, quote, changes = {}) => ({ doc, page, quote, marks: [[0.2, 0.3, 0.6, 0.32]], money: [], top: 0.28, bottom: 0.4, near: [0.29, 0.34], sides: [0.12, 0.88], tall: 1.3, ...changes });
const YES = { asked: "yes", promised: "yes" };

test("questions come first, then every requirement", () => {
  const entries = entriesOf({ problems: [problem("P2", "before_launch"), problem("P1", "before_work"), problem("P3", "note")], rows: [row("R1", "go_live"), row("R2", "work_start")] });
  assert.deepEqual(groupsOf(entries).map((g) => [g.id, g.entries.map((e) => e.id)]), [["before_work", ["P1"]], ["before_launch", ["P2"]], ["rows", ["R1", "R2"]]]);
  assert.deepEqual(stagesOf(entries.filter((e) => e.type === "requirement")).map((g) => [g.id, g.entries.map((e) => e.id)]), [["work_start", ["R2"]], ["go_live", ["R1"]]]);
});

test("the next open one is looked for ahead, then from the top", () => {
  const entries = entriesOf({ problems: [], rows: [row("R1"), row("R2", "testing", { decision: { action: "approve" } }), row("R3")] });
  assert.equal(nextOpen(entries, "R1").id, "R3");
  assert.equal(nextOpen(entries, "R3").id, "R1");
  assert.equal(nextOpen(entries.filter((e) => e.id === "R2"), "R2"), null);
});

test("only clean requirements without a decision can be approved together", () => {
  const entries = entriesOf({ problems: [], rows: [row("R1"), row("R2", "testing", { clean: false }), row("R3", "testing", { decision: { action: "approve" } })] });
  assert.deepEqual(cleanOnes(entries).map((e) => e.id), ["R1"]);
});

test("the two strongest pages face each other, in the order the reading gave them", () => {
  const [offer, rule, next, other] = [strip("proposal", 14, "Year 2"), strip("contract", 14, "shall not exceed the unit prices"),
    strip("contract", 14, "extra work"), strip("contract", 61, "Software Licensing")];
  const facing = (...strips) => [across(strips).a, across(strips).b].map(([one]) => `${one.doc} ${one.page}`);
  assert.deepEqual(facing(offer, rule, other), ["proposal 14", "contract 14"], "the same number in two documents is two pages");
  assert.deepEqual(facing(rule, next, other), ["contract 14", "contract 61"], "another page is worth more than the same one again");
  assert.deepEqual(facing(rule, next), ["contract 14", "contract 14"]);
  assert.deepEqual(across([rule, next, other, offer]).rest, [next, offer]);
  assert.deepEqual(across([rule]).b, []);
});

test("the line that needs the most care comes first, and one left out is not shown", () => {
  const lines = [line("a", "kept"), line("b", "contradicts", { left_out: true }), line("c", "changed"), line("d", "promised_only")];
  assert.deepEqual(linesOf({ lines }).map((one) => one.id), ["d", "c", "a"]);
  assert.equal(unseen({ lines }, ["d"]), 2);
});

test("a question with pages that disagree is named first, and notes stand apart", () => {
  const view = { problems: [problem("P1", "before_work", { kind: "price" }), problem("P2", "before_launch"), problem("P3", "note")] };
  const { questions, notes } = aboutRow({ problems: ["P1", "P2", "P3"] }, view);
  assert.deepEqual([questions.map((p) => p.id), notes.map((p) => p.id)], [["P2", "P1"], ["P3"]]);
});

test("what is left is said in plain words", () => {
  const [open, asked, done] = [null, { action: "ask" }, { action: "settled" }].map((decision, i) => ({ id: `P${i}`, item: problem(`P${i}`, "before_work", { decision }) }));
  assert.equal(leftToDo([open, asked, done]), "1 to decide, 1 waiting");
  assert.equal(leftToDo([asked, done]), "All decided, 1 answer to come");
  assert.equal(leftToDo([done]), "All decided");
  const [passed, out, approved] = [["approve", "January 16, 2026"], ["leave_out", null], ["approve", null]].map(([action, day], i) =>
    ({ id: `R${i}`, type: "requirement", item: { decision: { action }, passed: day } }));
  assert.equal(leftToDo([done, passed, out]), "All 1 passed");
  assert.equal(leftToDo([done, passed, approved]), "All decided");
  assert.deepEqual([outcome(passed), outcome(approved)], ["Passed on January 16, 2026", "Approved"]);
  assert.deepEqual([outcome(open), outcome(asked), outcome(done)], [null, "Waiting for the vendor", "Settled"]);
});

test("pages that say different things face each other, and a page that repeats one side joins it", () => {
  const [included, again, charged, asked] = [strip("contract", 759, "Technical Support included in license"), strip("contract", 760, "System Support included in license"),
    strip("contract", 761, "Year 2 Maintenance charged"), strip("request", 945, "Technical Support")];
  const { a, b, rest } = clash([included, again, charged, asked]);
  assert.deepEqual([a, b, rest].map((side) => side.map((x) => x.page)), [[759, 760], [761], [945]]);
});

test("two documents with the same page number can still disagree", () => {
  const { a, b } = clash([strip("contract", 5, "Support included in license"), strip("proposal", 5, "Maintenance charged every year")]);
  assert.deepEqual([a, b].map((side) => side.map((x) => x.doc)), [["contract"], ["proposal"]]);
});

test("a cut-out always holds every marked word, on a phone and on a desk", () => {
  const wide = strip("contract", 1, "x", { marks: [[0.05, 0.3, 0.3, 0.32], [0.7, 0.3, 0.97, 0.32]] });
  for (const isPhone of [true, false]) {
    for (const one of [wide, strip("contract", 1, "x")]) {
      const { x, width } = part(one, isPhone);
      assert.ok(x >= 0 && x + width <= 1.0001, "the cut-out stays on the page");
      for (const [left, , right] of one.marks) assert.ok(left >= x && right <= x + width + 1e-9, "a mark is cut off");
    }
  }
});

test("one bracket goes around rows that touch, and amounts win over words", () => {
  const near = strip("contract", 1, "x", { marks: [[0.1, 0.3, 0.2, 0.31], [0.1, 0.32, 0.2, 0.33], [0.1, 0.6, 0.2, 0.61]] });
  assert.deepEqual(braced(near), [[0.3, 0.33], [0.6, 0.61]]);
  assert.deepEqual(braced({ ...near, money: [[0.7, 0.4, 0.8, 0.42]] }), [[0.4, 0.42]]);
  assert.equal(isProse(near), true);
  assert.equal(isProse(strip("contract", 1, "x", { marks: [[0.1, 0.3, 0.2, 0.31], [0.5, 0.3, 0.6, 0.31]] })), false);
});

test("a line outside the contract ends in a ring when the document counts, and in a bar when it does not", () => {
  const only = line("a", "promised_only", { stops: stops([], [769], []) });
  assert.equal(shape(only, YES).ends, "ring");
  assert.equal(shape(only, {}).ends, "bar");
  assert.equal(shape(line("a", "partly"), YES).branch, "ring");
  assert.equal(shape(line("a", "partly"), { asked: "yes" }).branch, "bar");
  assert.deepEqual(shape(line("a", "kept"), YES), { present: [0, 1, 2], fork: null, ends: null, branch: null, changed: false });
});

test("page numbers stay short, and the trail can be read aloud", () => {
  assert.deepEqual([short([]), short([4]), short([4, 5]), short([4, 5, 6])], ["none", "p. 4", "p. 4, 5", "3 pages"]);
  assert.equal(spoken({ result: "Terms changed", stops: stops([4], [], [7, 8]) }), "Terms changed. Asked for on page 4. Promised: no page found. In the contract on pages 7 and 8.");
  assert.equal(spoken({ result: "In the contract", stops: { signed: [7] } }), "In the contract. In the contract on page 7.");
});

test("a new due date is a plan date or a number of days after a plan event", () => {
  assert.deepEqual(dueFrom("date", "2027-01-25"), { kind: "planned", date: "2027-01-25" });
  assert.deepEqual(dueFrom("kickoff", "10"), { kind: "from_event", event: "kickoff", days: 10 });
});
