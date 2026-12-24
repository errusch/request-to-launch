// A question on the main stage: what is wrong on the left, why it matters on the right, the pages below.

import { h } from "./dom.js";
import { hangsOn, isClosed, kindOf, nameOf, outcome, stateOf, unbroken } from "./entries.js";
import { across, clash, pairs, spread } from "./sides.js";

function sumOf({ sum }, isClash) {
  if (!sum) return null;
  return [
    h("p", { class: `sum num${isClash ? " red" : ""}` }, `${sum.parts.join(" + ")} = `, h("b", {}, sum.total)),
    sum.working.length ? h("p", { class: "quiet num" }, `${sum.working.join(". ")}.`) : null,
  ];
}

/** When the answer is needed, until it is there. A day that has passed is said, because the answer is late then. */
export function neededBy(item) {
  const { words, over } = item.answer_by;
  if (!words || isClosed(item)) return null;
  return h("span", { class: over ? "red" : null }, unbroken(`Answer needed by ${words}.${over ? " That day has passed." : ""}`));
}

function holdsUp(item) {
  const jump = (event) => {
    event.preventDefault();
    document.getElementById("holds").scrollIntoView({ block: "start" });
    document.querySelector("#holds h2").focus({ preventScroll: true });
  };
  return h("p", { class: "facts" }, item.rows.length ? h("a", { href: "#holds", class: "ink", onclick: jump }, hangsOn(item)) : hangsOn(item), " ", neededBy(item));
}

/** A list of other decisions, each with what was decided about it. ``isPlain`` leaves out what the heading already says. */
export function linksTo(entries, room, isPlain = false) {
  return h("ul", { class: "links" }, entries.map((entry) => {
    const answer = entry.item.decision?.answer?.text;
    return h("li", {}, h("a", { href: `#${entry.id}`, onclick: (event) => { event.preventDefault(); room.go(entry.id); } }, unbroken(nameOf(entry))),
      outcome(entry) && !isPlain ? h("span", { class: stateOf(entry) }, outcome(entry)) : null,
      answer ? h("p", { class: "quiet" }, answer) : null);
  }));
}

function evidence(item, room) {
  if (!item.strips.length) return h("p", { class: "absent" }, "No page in the documents covers this.");
  const isClash = item.kind === "conflict";
  const { a, b, rest } = (isClash ? clash : across)(item.strips);
  return [
    spread(a, b, room, { isClash: isClash && b.length > 0, brace: Boolean(item.sum) }),
    rest.length ? h("section", { class: "more" }, h("h2", {}, "Other pages on this"), pairs(rest, room)) : null,
  ];
}

export function questionView({ item }, room) {
  const isClash = item.kind === "conflict";
  return [
    h("div", { class: "title" },
      h("p", { class: `kicker${isClash ? " red" : ""}` }, kindOf(item)),
      h("h1", { tabindex: "-1" }, unbroken(item.title)), sumOf(item, isClash), holdsUp(item)),
    h("p", { class: "why" }, unbroken(item.detail)),
    h("div", { class: "pages" }, evidence(item, room)),
    item.rows.length ? h("section", { class: "more", id: "holds" }, h("h2", { tabindex: "-1" }, "The requirements it is about"),
      linksTo(item.rows.map(room.find), room)) : null,
    item.check_reason ? h("details", { class: "more" }, h("summary", {}, "How this was checked"), h("p", {}, item.check_reason)) : null,
  ];
}

