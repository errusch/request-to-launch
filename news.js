// What went wrong, or what a person has to confirm first. It stands next to the buttons that were pressed.

import { button, h, plural } from "./dom.js";

function troubleBar({ trouble, isBehind }, on) {
  return h("div", { class: "news slot trouble", role: "alert" }, h("p", {}, trouble),
    h("div", { class: "ways-on" }, isBehind ? button("Load the decisions", on.refresh) : null, button("Dismiss", on.dismiss)));
}

const askBar = ({ asking: { lines, entries } }, on) => h("div", { class: "news asks", tabindex: "-1" },
  h("p", {}, h("b", {}, `${plural(lines, "line")} of these ${plural(entries.length, "requirement")} ${lines === 1 ? "has" : "have"} not been shown yet.`), " Approve them anyway?"),
  h("div", { class: "ways-on" }, button("Approve anyway", () => on.approveAll(entries, true)), button("Not yet", on.notYet)));

const doneBar = ({ receipt }, on) => h("div", { class: "news done", role: "status" }, h("p", {}, h("b", {}, `${receipt.done} `), receipt.about),
  receipt.undo ? h("div", { class: "ways-on" }, button("Undo", on.undo)) : null);

/** Puts the message where the person is working: in the open window, above the choices, or below the last button. */
export function drawNews(state, dialog, on) {
  for (const old of document.querySelectorAll(".news")) old.remove();
  const inList = dialog?.id === "index" && state.receipt;
  const bar = state.trouble ? troubleBar(state, on) : state.asking ? askBar(state, on) : inList ? doneBar(state, on) : null;
  if (!bar) return null;
  const dock = document.getElementById("dock");
  if (dialog) dialog.querySelector("header").after(bar);
  else if (!dock.hidden) dock.querySelector(".choices").before(bar);
  else document.querySelector("#main .what").append(bar);
  return bar;
}
