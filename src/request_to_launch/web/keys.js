// The keyboard, and clicks that come twice. ``now`` gives the state of the page, ``on`` what its buttons do.

import { closeUpper, openWindow } from "./places.js";

const ARROWS = { ArrowLeft: -1, ArrowRight: 1 };

/** A key presses the button that carries it, so keys and buttons can never disagree. */
function press(event, state, on) {
  if (event.repeat && event.key === "Enter" && event.target.closest("button")) event.preventDefault(); // holding it presses once
  if (event.key === "Escape" && closeUpper()) event.preventDefault();
  if (event.repeat || event.metaKey || event.ctrlKey || event.altKey || openWindow()) return;
  if (event.key === "Escape" && state.form) return on.cancel();
  if (event.key === "Escape" && (state.isSure || state.asking)) return on.notYet();
  if (!state.keysOn || event.target.closest("input, textarea, select")) return;
  const key = event.key.length === 1 ? event.key.toUpperCase() : event.key;
  const wanted = [...document.querySelectorAll(`[aria-keyshortcuts="${CSS.escape(key)}"]`)].find((one) => !one.disabled && one.offsetParent);
  const isArrow = key in ARROWS && !state.form; // small windows have no button for them
  if (!wanted && !isArrow && key !== "U") return;
  event.preventDefault();
  if (wanted) wanted.click();
  else if (isArrow) on.step(ARROWS[key]);
  else on.undo();
}

/** The second click of a double click does nothing, so it never presses a button that has just appeared. */
function clickOnce(event) {
  if (event.detail < 2 || !event.target.closest(".choices, .news")) return;
  event.preventDefault();
  event.stopPropagation();
}

export function listenToKeys(now, on) {
  addEventListener("keydown", (event) => press(event, now(), on));
  document.addEventListener("click", clickOnce, true);
}
