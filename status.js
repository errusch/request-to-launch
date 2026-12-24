// The status of a launch, one Friday at a time. A week shows only what was known on its last day.
// What changes from week to week fits on one screen, so the launch can be played there. The details are below it.

import { brief, long } from "./days.js";
import { $, button, h } from "./dom.js";
import { map } from "./statusmap.js";
import { detail, lead } from "./statusparts.js";

const PACE = 850; // milliseconds a week stays while the launch plays
const LONGER = 1900; // a week with a new status needs time to be read
const EMPTY = "This deal has no launch record yet.";

let [view, at, shown, clock] = [null, 0, null, null];

const week = () => view.weeks[at];
const isLast = () => at === view.weeks.length - 1;
/** The week in the address, or the newest one. */
const asked = () => {
  const found = view.weeks.findIndex(({ ends }) => ends === location.hash.slice(1));
  return found < 0 ? view.weeks.length - 1 : found;
};

/** Words that make room on a small screen. A screen reader still says them. */
const words = (said) => h("span", { class: "words" }, said);

// The line with the buttons stays while the rest is drawn anew, so a button keeps the focus while the launch plays.
const [stands, date, briefly] = [h("span"), h("b"), h("b", { class: "phone" })];
const back = button(words("Previous week"), () => step(-1), { id: "back" });
const on = button(words("Next week"), () => step(1), { id: "on" });
const player = button("", () => play(), { id: "play", main: true });
const page = h("div");

function heading() {
  const { ends, state } = week();
  stands.className = `state ${state}`;
  stands.textContent = view.states[state];
  date.textContent = long(ends);
  const [day, year] = brief(ends).split(", ");
  briefly.replaceChildren(day, h("span", { class: "full" }, `, ${year}`));
  const held = document.activeElement;
  [back.disabled, on.disabled] = [at === 0, isLast()];
  if (held === back && back.disabled) on.focus();
  if (held === on && on.disabled) back.focus();
  player.replaceChildren(clock ? "Pause" : "Play", clock ? "" : words(isLast() ? " all weeks" : " from here"));
  player.toggleAttribute("data-on", Boolean(clock));
}

function draw() {
  const isListOpen = document.querySelector(".listing")?.open ?? false;
  heading();
  page.replaceChildren(h("div", { class: "screen" }, lead(view, at, shown ?? at), map(view, at, go)), detail(view, at, isListOpen));
  shown = at;
  document.title = `${view.states[week().state]}, week ending ${long(week().ends)}. ${view.title}`;
}

/** Shows a week. The address follows, so a week can be sent as a link. */
function show(next) {
  at = next;
  history.replaceState(null, "", `#${week().ends}`);
  draw();
}

function go(next) {
  stop();
  show(next);
  $("said").textContent = `Week ending ${long(week().ends)}. ${view.states[week().state]}. ${week().headline}`;
}

function step(by) {
  if (view.weeks[at + by]) go(at + by);
}

function stop() {
  clearTimeout(clock);
  clock = null;
}

/** Shows this week for a while, then goes on to the next one until the last is there. */
function run() {
  clock = setTimeout(() => {
    at += 1;
    if (isLast()) stop();
    else run();
    show(at);
  }, week().state === view.weeks[at - 1]?.state ? PACE : LONGER);
}

/** Plays the launch from this week, or from the first one when it is over. The map comes back into view for it. */
function play() {
  if (clock) {
    stop();
    return draw();
  }
  if (isLast()) at = 0;
  run();
  scrollTo({ top: 0 });
  return show(at);
}

function listen() {
  addEventListener("hashchange", () => asked() !== at && go(asked()));
  addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.key === "ArrowLeft") step(-1);
    if (event.key === "ArrowRight") step(1);
  });
}

async function start() {
  const reply = await fetch("api/launch").catch(() => null);
  if (!reply?.ok) return $("main").replaceChildren(h("p", { class: "nothing" }, EMPTY, " ", h("a", { href: "./" }, "Open its requirements")));
  view = await reply.json();
  $("bar").replaceChildren(h("p", {}, h("b", {}, view.title), " ", h("span", {}, view.customer, view.label ? ` · ${view.label}` : null)), h("a", { href: "./" }, "Requirements", words(" and their pages")));
  at = asked();
  draw();
  $("main").replaceChildren(h("nav", { class: "weeks", "aria-label": "Weeks" },
    h("p", {}, stands, h("span", { class: "wide" }, "Week ending ", date), briefly), back, on, player), page);
  return listen();
}

start();
