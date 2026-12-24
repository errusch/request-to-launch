// Where the person is: the button that holds the focus, what is really on the screen, and which window is open.

import { $ } from "./dom.js";

const WINDOWS = ["small", "whole", "index"]; // the one on top first
const AREAS = "#main, #dock, #bar, #slot, #index, #small, #whole";

// The focus

/** Enough to find a control again after it was drawn anew. A line keeps its name when it has been seen. */
function signOf(node) {
  const area = node?.closest?.(AREAS);
  if (!area || node === area) return null;
  const name = node.dataset.form ?? node.id ?? "";
  const said = (node.getAttribute("aria-label") ?? node.name ?? "") || node.textContent;
  return { area: area.id, sign: [name, node.getAttribute("href") ?? "", said.replace(/, (not )?seen.*$/, "")].join("|") };
}

const again = (sign) => sign && [...$(sign.area).querySelectorAll("a, button, input, summary, [tabindex]")]
  .find((node) => !node.disabled && node.offsetParent && signOf(node)?.sign === sign.sign);

/** Draws something anew and gives the focus back to the same control, or to the nearest sensible one. */
export function keepPlace(work, nearest = () => null) {
  const before = document.activeElement;
  const sign = signOf(before);
  work();
  if (sign && !before.isConnected) (again(sign) ?? nearest())?.focus({ preventScroll: true });
}

// The screen

const isStuck = (node) => getComputedStyle(node).position === "sticky";

/** The part of the window that neither the top nor the decision covers. */
const covered = () => ({ over: isStuck($("top")) ? $("top").offsetHeight : 0, under: isStuck($("dock")) ? $("dock").offsetHeight : 0 });

/** Whether at least half of it can be read, or it fills half of the free part of the screen. */
function isOnScreen(node) {
  const { over, under } = covered();
  const { top, bottom, height } = node.getBoundingClientRect();
  const free = innerHeight - over - under;
  return height > 0 && Math.min(bottom, innerHeight - under) - Math.max(top, over) >= Math.min(height, free) / 2;
}

/** The pages of the line that is shown. One of them on the screen is enough. */
export const isLineOnScreen = () => !openWindow() && [...$("main").querySelectorAll(".lines .cut")].some(isOnScreen);

let watcher = null;
const STEPS = Array.from({ length: 21 }, (_, i) => i / 20);

/** Calls ``look`` whenever more or less of a page of the line comes on the screen. */
export function watchPages(look) {
  watcher?.disconnect();
  const { over, under } = covered();
  watcher = new IntersectionObserver(look, { rootMargin: `-${over}px 0px -${under}px 0px`, threshold: STEPS });
  for (const cut of $("main").querySelectorAll(".lines .cut")) watcher.observe(cut);
}

/** Keeps the sizes of what covers the page, so nothing ever scrolls to a place behind it. */
export function watchCovers(changed) {
  const measure = new ResizeObserver(() => {
    const { over, under } = covered();
    document.documentElement.style.setProperty("--over", `${over && over + 12}px`);
    document.documentElement.style.setProperty("--under", `${under && under + 12}px`);
    changed();
  });
  for (const node of [$("top"), $("dock")]) measure.observe(node);
}

/** Brings the decision on the screen when it does not stay there by itself. */
export function showDock(node, block = "nearest") {
  if (!isStuck($("dock"))) node.scrollIntoView({ block });
}

// The windows

export const openWindow = () => WINDOWS.map($).find((dialog) => dialog.open) ?? null;
const openers = new Map();
const mark = () => history.pushState({ isWindow: true }, "", location.href);

let isGoingBack = false;
/** Takes the step out again. Two windows can close at the same moment, and two steps back would leave the page. */
function unmark() {
  if (isGoingBack || !history.state?.isWindow) return;
  isGoingBack = true;
  addEventListener("popstate", () => { isGoingBack = false; }, { once: true });
  history.back();
}

/** Opens a window with ``draw``. It gets its own step in the history, so Back closes it. */
export function inWindow(draw) {
  const [opener, below] = [signOf(document.activeElement), openWindow()];
  draw();
  openers.set(openWindow(), opener);
  if (!below) mark();
}

/** One Escape closes one window. A browser can take two windows at once, so the upper one is closed here. */
export function closeUpper() {
  const [upper, lower] = WINDOWS.map($).filter((dialog) => dialog.open);
  if (lower) upper.close();
  return Boolean(lower);
}

/** Back was pressed. Returns whether a window took it. */
export function closeByBack() {
  const dialog = openWindow();
  if (!dialog) return false;
  dialog.close();
  if (openWindow()) mark();
  return true;
}

/** Closing a window takes its step out of the history and gives the focus back to the button that opened it. */
export function listenToWindows(closed) {
  for (const dialog of WINDOWS.map($)) {
    dialog.addEventListener("close", () => {
      if (!openWindow()) unmark();
      if (document.activeElement === document.body) again(openers.get(dialog))?.focus({ preventScroll: true });
      closed();
    });
  }
}
