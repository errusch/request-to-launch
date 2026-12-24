// The small forms a decision can need: a reason, an answer that came back, new words for a question, or a change.

import { button, FIRST_DAY, h, LAST_DAY, link } from "./dom.js";
import { PEOPLE, STAGES } from "./entries.js";

const MOST_DAYS = 3650; // ten years. A larger number is a date typed into the wrong box

const today = () => new Date().toLocaleDateString("en-CA");
const value = (form, name) => (form.elements[name]?.value ?? "").trim();

/** A box with its name above it. What is wrong with it is said right below. */
function field(label, control, hint) {
  if (hint) control.setAttribute("aria-describedby", `hint-${control.name}`);
  return h("div", { class: "field" }, h("label", {}, h("span", {}, label), control), hint ? h("small", { id: `hint-${control.name}` }, hint) : null);
}
const area = (name, text, rows = 2) => h("textarea", { name, rows, value: text ?? "" });
const line = (name, text, props = {}) => h("input", { name, type: "text", value: text ?? "", ...props });
const when = (name, given) => h("input", { type: "date", name, min: FIRST_DAY, max: LAST_DAY, value: given ?? "" });
const pick = (name, chosen, options) => h("select", { name },
  options.map(([key, label]) => h("option", { value: key, selected: key === chosen }, label)));

/** A date without its year, or a number of days that is no whole number. */
function halfTyped(form) {
  const odd = [...form.querySelectorAll("input:invalid")].find((one) => one.offsetParent);
  if (!odd) return null;
  if (odd.type !== "date") return { missing: odd.name, says: "Write a whole number of days." };
  return { missing: odd.name, says: odd.validity.badInput ? "Check the date. A part of it is missing." : "Check the year." };
}

/** Marks the box that is wrong and says why right under it. */
function refuse(form, wrong, { missing, says }) {
  const found = form.elements[missing];
  const control = found instanceof RadioNodeList ? found[0] : found;
  wrong.textContent = says;
  control.closest(".field, fieldset").append(wrong);
  control.setAttribute("aria-invalid", "true");
  control.setAttribute("aria-describedby", "wrong");
  control.focus({ preventScroll: true });
  wrong.scrollIntoView({ block: "center" });
}

function forgive(form, wrong) {
  wrong.textContent = "";
  for (const old of form.querySelectorAll("[aria-invalid]")) {
    old.removeAttribute("aria-invalid");
    if (document.getElementById(`hint-${old.name}`)) old.setAttribute("aria-describedby", `hint-${old.name}`);
    else old.removeAttribute("aria-describedby");
  }
}

/** Enter in a box only saves a form that approves nothing. In a list of choices it opens the list. */
function onEnter(event, approves) {
  if (event.key !== "Enter" || event.target.matches("textarea, button")) return;
  const isList = event.target.matches("select");
  if (isList || approves) event.preventDefault();
  if (isList && !event.repeat) event.target.showPicker?.();
}

/** ``read`` returns what to save, or which field is missing something and what. */
function wrap({ title, save, fields, read, approves = false }, on) {
  const wrong = h("p", { class: "wrong", role: "alert", id: "wrong" });
  const over = link("Start over", on.startOver, { hidden: true });
  const form = h("form", { class: "form", novalidate: true, "aria-labelledby": "form-title" },
    h("header", {}, h("h2", { id: "form-title" }, title), over), h("div", { class: "fields" }, fields),
    h("div", { class: "foot" }, h("p", { class: "quiet" }),
      h("div", { class: "choices" }, h("button", { type: "submit", class: "btn main" }, save), button("Cancel", on.cancel))));
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    forgive(form, wrong);
    const found = halfTyped(form) ?? read(form);
    return found.choice ? on.decide(found.choice) : refuse(form, wrong, found);
  });
  form.addEventListener("keydown", (event) => onEnter(event, approves));
  form.addEventListener("input", ({ target }) => {
    over.hidden = false;
    if (target.closest(".field, fieldset")?.contains(wrong)) forgive(form, wrong);
  });
  return form;
}

// A reason, new words, an answer

const REASONS = {
  settled: ["What settled it?", "Mark as settled", "For example: finance confirmed the yearly price on a call."],
  not_a_problem: ["Why is it not a problem?", "Save", "For example: page 720 already gives the date."],
  leave_out: ["Why leave it out of the plan?", "Leave it out", "For example: the customer withdrew this request."],
};

function reasonForm(action, item, before) {
  const [title, save, hint] = REASONS[action];
  return {
    title, save, fields: [field("Reason", area("note", before?.action === action ? before.note : ""), hint)],
    read(form) {
      const note = value(form, "note");
      return note ? { choice: { action, note } } : { missing: "note", says: "Add a short reason first." };
    },
  };
}

const rewordForm = (item, before) => ({
  title: `Question for ${PEOPLE[item.ask]}`, save: "Ask it this way", fields: [field("Your words", area("question", before?.changes.question ?? item.question, 4))],
  read(form) {
    const question = value(form, "question");
    if (!question) return { missing: "question", says: "Write the question first." };
    return { choice: { action: "ask", changes: question === item.question ? {} : { question } } };
  },
});

/** An amendment only counts once both sides signed it, so the date is asked for as soon as the box is checked. */
function amendment(given) {
  const signed = field("Signed on", when("signed_on", given?.signed_on), "Leave it empty until both sides have signed. Until then the plan waits.");
  signed.hidden = !given?.changes_contract;
  const box = h("input", { type: "checkbox", name: "changes_contract", checked: given?.changes_contract ?? false, onchange: () => { signed.hidden = !box.checked; } });
  return [h("label", { class: "check" }, box, h("span", {}, "This changes the contract, so it needs a signed amendment")), signed];
}

const ROLES = { customer: "Customer project manager", vendor: "Vendor project manager", sales: "Sales manager", finance: "Finance manager", legal: "Contract lawyer" };

function answerForm({ ask, decision }, before) {
  const given = before?.answer;
  return {
    title: decision?.answer ? "Change the answer" : "Record the answer", save: "Save the answer",
    fields: [
      field(`What did ${PEOPLE[ask]} say?`, area("text", given?.text, 4)),
      h("div", { class: "column" },
        field("Who answered", line("by_role", given?.by_role, { placeholder: ROLES[ask] }), "A role, not a name."),
        field("Date of the answer", when("date", given?.date ?? today()))),
      h("div", { class: "column" },
        field("Where is it written down?", line("where", given?.where, { placeholder: "Email or meeting notes" })), amendment(given)),
    ],
    read(form) {
      const [text, by_role, date, where] = ["text", "by_role", "date", "where"].map((name) => value(form, name));
      if (!text) return { missing: "text", says: "Write down the answer first." };
      if (!by_role) return { missing: "by_role", says: "Add who answered. A role is enough." };
      if (!date) return { missing: "date", says: "Add the date of the answer." };
      if (!where) return { missing: "where", says: "Add where it is written down." };
      const changes_contract = form.elements.changes_contract.checked;
      const signed_on = (changes_contract && value(form, "signed_on")) || null;
      return { choice: { action: "answered", changes: before?.changes ?? {}, answer: { text, by_role, date, where, changes_contract, signed_on } } };
    },
  };
}

// A change to a requirement

const EVENTS = [["date", "On a date"], ["kickoff", "Days after kickoff"],
  ["work_start", "Days after work starts"], ["testing", "Days after testing starts"], ["go_live", "Days after go-live"]];

const COUNT = "How many calendar days";

/** Turns the date part of the form into a due rule. */
export function dueFrom(kind, amount) {
  if (kind === "date") return { kind: "planned", date: amount };
  return { kind: "from_event", event: kind, days: Number(amount) };
}

/** The date part of the form. ``given`` is the rule a person set before, if there is one. */
function dueFields(given) {
  const [isDate, isCount] = [given?.kind === "planned", given?.kind === "from_event"];
  const input = isCount ? h("input", { type: "number", name: "due_value", value: String(given.days ?? 0) }) : when("due_value", given?.date);
  const amount = field(isCount ? COUNT : "Which date", input);
  amount.hidden = !isDate && !isCount;
  const kind = pick("due_kind", isDate ? "date" : isCount ? given.event : "", [["", given ? "What the documents say" : "Keep it as it is"], ...EVENTS]);
  kind.addEventListener("change", () => {
    const type = kind.value === "date" ? "date" : "number";
    amount.hidden = !kind.value;
    amount.querySelector("span").textContent = type === "date" ? "Which date" : COUNT;
    if (input.type === type) return;
    Object.assign(input, { type, value: "" });
    for (const [name, limit] of [["min", FIRST_DAY], ["max", LAST_DAY]]) if (type === "date") input.setAttribute(name, limit); else input.removeAttribute(name);
  });
  return h("div", { class: "pair" }, field("Due", kind), amount);
}

/** One checkbox for each line. Taking one out asks for the reason. */
function lineTicks(row, before) {
  if (row.lines.length < 2) return null;
  const out = before?.changes.without ?? [];
  const reason = field("Why leave those lines out?", area("note", before?.note));
  const boxes = row.lines.map((one) => h("input", { type: "checkbox", name: "line", value: one.id, checked: !out.includes(one.id) }));
  const update = () => { reason.hidden = boxes.every((box) => box.checked); };
  update();
  return [h("fieldset", { class: "checks", onchange: update }, h("legend", {}, "Lines it covers"),
    row.lines.map((one, i) => h("label", { class: "check" }, boxes[i], h("span", {}, one.text)))), reason];
}

const WORDS = ["text", "test", "evidence", "owner", "owner_role", "accepted_by", "needs", "ready_by", "start"];

/** Everything that differs from the documents: what was changed before and still stands, and what is new. A copy never asks for the due date, so it stays. */
function changesIn(row, form) {
  const earlier = Object.entries(row.decision?.changes ?? {}).filter(([name]) => WORDS.includes(name) || (name === "due" && !form.elements.due_kind));
  const asked = WORDS.filter((name) => form.elements[name]);
  const changed = asked.map((name) => [name, value(form, name) || null]).filter(([name, now]) => now !== (row[name] ?? null));
  const without = [...form.querySelectorAll('input[name="line"]:not(:checked)')].map((box) => box.value);
  const kind = value(form, "due_kind");
  return { ...Object.fromEntries([...earlier, ...changed]), ...(kind ? { due: dueFrom(kind, value(form, "due_value")) } : {}), ...(without.length ? { without } : {}) };
}

/** What is missing or cannot be right in the change form, or null. */
function wrongIn(row, form, changes) {
  const [note, kind, amount] = [value(form, "note"), value(form, "due_kind"), value(form, "due_value")];
  const empty = ["text", "test"].find((name) => changes[name] === null);
  if (empty) return { missing: empty, says: "The requirement and its test cannot be empty." };
  if (changes.evidence === null) return { missing: "evidence", says: "Say what proof to keep." };
  if (kind && !amount) return { missing: "due_value", says: kind === "date" ? "Pick the date." : "Write the number of days." };
  if (kind && kind !== "date" && Math.abs(Number(amount)) > MOST_DAYS) return { missing: "due_value", says: 'That is too many days. To set a day, choose "On a date".' };
  if (changes.without?.length === row.lines.length) return { missing: "line", says: "That is every line. Use Leave out for the whole requirement." };
  if (changes.without && !note) return { missing: "note", says: "Add a short reason for the lines you leave out." };
  return null;
}

/** A copy on the web has no program behind it that could work out a date or put fewer lines together, so it does not ask for them. */
function changeForm(row, before, isCopy) {
  const now = { ...row, ...Object.fromEntries(Object.entries(before?.changes ?? {}).filter(([name]) => WORDS.includes(name))) };
  return {
    title: "Change it, then approve", save: "Save and approve", approves: true,
    fields: [
      h("div", { class: "column" }, field("Requirement", area("text", now.text), row.disagrees ? "Its pages disagree. Write down which page is right." : null),
        field("Launch test", area("test", now.test, 5), "Say what has to happen for this to pass."), field("Proof to keep", area("evidence", now.evidence))),
      h("div", { class: "column" },
        h("div", { class: "pair" }, field("Who delivers it", pick("owner", now.owner, [["vendor", "Vendor"], ["customer", "Customer"], ["both", "Both sides"]])),
          field("Role", line("owner_role", now.owner_role))),
        field("Who signs off", line("accepted_by", now.accepted_by), "A role, not a name."),
        field("Needed from the customer first", area("needs", now.needs)),
        isCopy ? null : [h("div", { class: "pair" }, field("Stage", pick("ready_by", now.ready_by, STAGES)), field("Work on it starts", when("start", now.start))),
          dueFields(before?.changes.due)]),
      row.lines.length > 1 && !isCopy ? h("div", { class: "column" }, lineTicks(row, before)) : null,
    ],
    read(form) {
      const changes = changesIn(row, form);
      const wrong = wrongIn(row, form, changes);
      if (wrong) return wrong;
      return { choice: Object.keys(changes).length ? { action: "change", changes, note: changes.without ? value(form, "note") : "" } : { action: "approve" } };
    },
  };
}

// Words that are not saved yet

const drafts = new Map();
const keyOf = (id, name) => `${id} ${name}`;
const wordsIn = (form) => JSON.stringify([...form.elements].map((one) => (one.type === "checkbox" ? one.checked : one.value)));

/** The forms of an item that hold words nobody has saved. */
export const draftsOf = (id) => [...drafts].filter(([key, { form, first }]) => key.startsWith(`${id} `) && wordsIn(form) !== first).map(([key]) => key.split(" ")[1]);
export const hasDrafts = () => [...drafts.keys()].some((key) => draftsOf(key.split(" ")[0]).length);
export const dropDraft = (id, name) => drafts.delete(keyOf(id, name));

/** The form with the words somebody typed into it before, or a new one with the words of ``before``, the last decision. */
export function formFor(name, item, before, on, isCopy) {
  const key = keyOf(item.id, name);
  if (!draftsOf(item.id).includes(name)) {
    const forms = { answer: answerForm, change: changeForm, reword: rewordForm };
    const form = wrap(name in REASONS ? reasonForm(name, item, before) : forms[name](item, before, isCopy), on);
    drafts.set(key, { form, first: wordsIn(form) });
  }
  return drafts.get(key).form;
}
