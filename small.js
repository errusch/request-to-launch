// The two small windows: the plan dates and the keys.

import { button, FIRST_DAY, h, LAST_DAY } from "./dom.js";
import { marksKey } from "./trail.js";

const DATES = [["kickoff", "Kickoff"], ["work_start", "Work starts"], ["testing", "Testing starts"], ["go_live", "Go-live"]];
const KEYS = [["A", "Ask the question, or approve the requirement"], ["R", "Record the answer"], ["S", "Settled"], ["N", "Not a problem"],
  ["C", "Change it"], ["L", "Leave it out"], ["O", "Open it again"], ["U", "Undo the last decision"], ["J and K", "Next line, previous line"],
  ["Left and right", "Back, next"], ["/", "See all"]];

const open = (dialog, title, ...inside) => {
  dialog.replaceChildren(h("header", {}, h("h2", { id: "small-title" }, title), button("Close", () => dialog.close())), ...inside);
  if (!dialog.open) dialog.showModal();
};

/** Dates only a person can set. The fields stay as they are while saving, so nobody loses their place.
 *  A browser reports a date after every digit, so each one waits for the one before and a half-typed year is left alone. */
export function openDates(dialog, view, on) {
  const wrong = h("p", { class: "wrong", role: "alert" }, view.events_warning);
  let turn = Promise.resolve();
  const save = ({ target }) => {
    if (!target.validity.valid) return;
    const { name, value } = target;
    turn = turn.then(() => on.date(name, value || null)).then((now) => {
      if (target.value === value) target.value = now.events[name] ?? "";
      wrong.textContent = now.events_warning ?? "";
    });
  };
  open(dialog, "Plan dates",
    h("p", { class: "quiet" }, "You set these dates, and the plan counts its due dates from them."),
    h("div", { class: "four" }, DATES.map(([name, label]) => h("label", { class: "field" }, h("span", {}, label),
      h("input", { type: "date", min: FIRST_DAY, max: LAST_DAY, name, value: view.events[name] ?? "", onchange: save })))), wrong);
}

/** ``at`` names the part to start at. */
export function openKeys(dialog, areOn, setKeys, at = null) {
  const box = h("input", { type: "checkbox", checked: areOn, onchange: () => setKeys(box.checked) });
  open(dialog, "Keys", h("label", { class: "check" }, box, h("span", {}, "Use single keys on this page")),
    h("dl", { class: "keys" }, KEYS.map(([key, does]) => [h("dt", {}, h("kbd", {}, key)), h("dd", {}, does)])),
    h("h3", { id: "marks" }, "What the marks mean"), marksKey());
  if (at) document.getElementById(at).scrollIntoView({ block: "start" });
}
