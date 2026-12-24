// The copy on the web works out decisions by itself. It has to end up where the real program does.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { finished, tried } from "../../src/request_to_launch/web/tryout.js";
import { copyTo, open, post, questionsOf, view } from "./deal.mjs";

/** Everything the page shows of an item. Who decided and when is not the same person and moment, so that is left out. */
const shown = ({ decision, ...rest }) => ({ ...rest, decision: decision && { ...decision, by: null, at: null } });
const shape = ({ rows, problems, counts, messages, events }) =>
  JSON.parse(JSON.stringify({ rows: rows.map(shown), problems: problems.map(shown), counts, messages, events }));

test("a copy ends up where the real program does", async (t) => {
  await open(t);
  const first = await view();
  const [one, two, three, four] = questionsOf(first);
  const touched = first.rows.find((row) => row.problems.includes(one.id));
  const other = first.rows.find((row) => row.id !== touched.id && row.problems.length);
  const answer = { text: "Yes.", by_role: "The vendor", date: "2026-12-20", where: "An email", changes_contract: true, signed_on: null };
  const steps = [
    ["decide", { id: one.id, action: "ask", changes: { question: "Is it included? Since when? Who pays for it?" } }],
    ["decide", { id: four.id, action: "ask" }],
    ["decide", { ids: first.rows.slice(0, 4).map(({ id }) => id), action: "approve" }],
    ["decide", { id: one.id, action: "answered", answer }],
    ["decide", { id: two.id, action: "settled", note: "It is on page 3." }],
    ["decide", { id: three.id, action: "not_a_problem", note: "Read twice." }],
    ["decide", { id: other.id, action: "change", changes: { text: "Shorter", owner: "both", accepted_by: null } }],
    ["decide", { id: touched.id, action: "leave_out", note: "Not ours" }],
    ["undo", { id: two.id }],
  ];
  let here = first;
  for (const [action, body] of steps) {
    const there = await post(action, body);
    here = tried(first, here, action, body);
    assert.deepEqual(shape(here), shape(there), `${action} ${body.id ?? body.ids}`);
  }
});

/** The page stops showing when an answer is needed as soon as it is there, so a copy does not bring that day along. */
const withoutNeed = ({ answer_by: _, ...item }) => item;

test("the copy of a finished launch shows what the real program shows", async (t) => {
  await open(t, { finished: true });
  const out = mkdtempSync(join(tmpdir(), "finished-"));
  t.after(() => rmSync(out, { recursive: true, force: true }));
  copyTo(out);
  const first = JSON.parse(readFileSync(join(out, "api", "deal"), "utf8"));
  assert.ok(first.rows.every(({ decision, passed }) => !decision && !passed), "the copy itself holds the deal before any decision");
  const there = await view();
  assert.ok(there.problems.every(({ decision }) => decision.action === "answered"));
  const [mine, theirs] = [finished(first), there].map((one) => shape({ ...one, problems: one.problems.map(withoutNeed) }));
  assert.deepEqual(mine, theirs);
});

/** One requirement with one smaller point on it, the point answered after the requirement was approved. */
function smallCopy() {
  const approved = { action: "change", by: "Analyst", at: "2025-09-02T09:00:00-05:00", note: "", changes: {}, answer: null };
  const answered = { ...approved, action: "answered", at: "2025-10-02T09:00:00-05:00" };
  return {
    deal: { title: "Small" }, events: {}, counts: {},
    rows: [{ id: "R01", problems: ["P01"], lines: [], disagrees: false, passed: null }],
    problems: [{ id: "P01", level: "note", kind: "vague", rows: ["R01"] }],
    made: { events: {}, decisions: { R01: approved, P01: answered }, rows: { R01: { passed: "September 23, 2025" } } },
  };
}

test("a copy counts a test only for the decision it was run on", () => {
  const first = smallCopy();
  const before = first.made.decisions.R01;
  const open = tried(first, finished(first), "undo", { id: "R01" });
  const anew = tried(first, open, "decide", { id: "R01", action: "approve" });
  assert.equal(anew.rows[0].passed ?? null, null);
  const back = tried(first, open, "decide", { id: "R01", action: before.action, made_at: before.at });
  assert.equal(back.rows[0].passed, "September 23, 2025");
});

test("a copy says nothing about a smaller point answered after the test passed", () => {
  assert.deepEqual(finished(smallCopy()).rows[0].since, []);
});
