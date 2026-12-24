// Starts the page, keeps its state and sends every decision to the server at once.

import { atTheStart, load, save } from "./api.js";
import { checkSizes, phone } from "./crop.js";
import { drawDock, unseen } from "./dock.js";
import { $, h, plural } from "./dom.js";
import { endView, pauseView } from "./end.js";
import { entriesOf, groupsOf, isFinished, isNote, isOpen, linesOf, nameOf, nextOpen, nextUndo, noteEntry, outcome, questionsIn } from "./entries.js";
import { draftsOf, dropDraft, hasDrafts } from "./forms.js";
import { listenToKeys } from "./keys.js";
import { drawIndex, openIndex } from "./list.js";
import { drawNews } from "./news.js";
import { closeByBack, inWindow, isLineOnScreen, keepPlace, listenToWindows, openWindow, showDock, watchCovers, watchPages } from "./places.js";
import { questionView } from "./question.js";
import { lineStage, requirementView } from "./requirement.js";
import { openDates, openKeys } from "./small.js";
import { drawBar, drawRun, drawSlot } from "./top.js";
import { openWhole } from "./whole.js";

const [PAUSE, END] = ["next", "end"];
const CALM = { trouble: null, isBehind: false, asking: null };
const EMPTY = { ...CALM, line: 0, form: null, isSure: false, receipt: null };
const saved = (name, fallback) => { try { return localStorage.getItem(name) ?? fallback; } catch { return fallback; } };
const keep = (name, value) => { try { localStorage.setItem(name, value); } catch { /* A private window keeps nothing. */ } };

let state = Object.freeze({
  ...EMPTY, view: null, entries: [], groups: [], id: null, seen: [], done: [], undone: {}, writing: {}, lines: {}, isStart: true,
  isHidingDone: saved("launch.hide", "no") === "yes", keysOn: saved("launch.keys", "yes") === "yes",
});
let isDeciding = false;
let turn = Promise.resolve();

function set(changes) {
  const entries = changes.view ? entriesOf(changes.view) : state.entries;
  state = Object.freeze({ ...state, entries, groups: groupsOf(entries), ...changes });
}

const find = (id) => state.entries.find((entry) => entry.id === id) ?? (state.view && id ? noteEntry(state.view, id) : null);
const current = () => find(state.id);

const room = Object.freeze({
  get view() { return state.view; },
  find, go: (id) => on.go(id),
  label: (doc) => state.view.deal.documents.find((paper) => paper.role === doc).label,
  open: (strip) => on.whole(strip),
});

// Drawing

/** A line counts as seen once a page of it was really on the screen. */
function see() {
  const entry = current();
  const line = entry?.type === "requirement" ? linesOf(entry.item)[state.line] : null;
  if (!line || state.seen.includes(line.id) || !isLineOnScreen()) return;
  set({ seen: [...state.seen, line.id] });
  const dot = $("main").querySelectorAll(".dots .dot")[state.line];
  dot?.classList.add("seen");
  dot?.setAttribute("aria-label", `Line ${state.line + 1}, seen`);
  drawFoot();
}

function mainView() {
  const entry = current();
  if (!entry) return (state.id === PAUSE ? pauseView : endView)(state, room, on);
  return h("article", { class: `stage ${entry.type}` }, entry.type === "question" ? questionView(entry, room) : requirementView(entry, state, room, on));
}

/** What went wrong is said next to the choices, so the top only says it when it has the place to itself. */
const drawTop = () => {
  const calm = { ...state, trouble: null };
  drawBar($("bar"), calm, on);
  drawRun($("run"), calm, on);
  drawSlot($("slot"), calm, on);
  $("skip").hidden = !current();
};
const sayNews = () => drawNews(state, openWindow(), on);
const inDock = () => $("dock").querySelector(".note") ?? $("dock").querySelector("button");
const drawFoot = () => keepPlace(() => {
  drawDock($("dock"), state, current(), on);
  sayNews();
}, inDock);

/** Draws everything again. An open form, the focus and the place on the page stay as they are. */
function draw() {
  set({ line: lineAt(state.id, state.line) });
  keepPlace(() => {
    drawTop();
    $("main").replaceChildren(mainView());
  }, () => $("main").querySelector("h1"));
  drawFoot();
  checkSizes($("main"));
  look();
}

function look() {
  watchPages(see);
  see();
}

/** The page, and the list when it is open over it. */
const drawAll = () => keepPlace(() => {
  draw();
  if ($("index").open) drawIndex($("index"), state, room, on);
  sayNews();
}, () => openWindow()?.querySelector("#find"));

/** A new item: start at its top, say its name and move the cut-outs in. */
function arrive() {
  drawTop();
  $("main").replaceChildren(mainView());
  drawFoot();
  checkSizes($("main"));
  scrollTo(0, 0);
  $("main").firstElementChild.classList.add("arrive");
  $("main").querySelector("h1").focus({ preventScroll: true });
  document.title = `${current() ? nameOf(current()) : $("main").querySelector("h1").textContent}. ${state.view.deal.title}`;
  look();
}

// Moving

/** The line to show. An item can have fewer of them after a decision. */
const lineAt = (id, at = 0) => (find(id)?.type === "requirement" ? Math.min(at, linesOf(find(id).item).length - 1) : 0);

/** Goes to an item. A form that was left there half written is still open, and so is the line. */
function show(id, changes = {}, { replace = false } = {}) {
  const lines = { ...state.lines, [state.id]: state.line };
  const writing = draftsOf(id).includes(state.writing[id]) ? state.writing[id] : null;
  set({ ...EMPTY, lines, line: lineAt(id, lines[id]), form: writing, ...changes, id });
  if (location.hash !== `#${id}` || history.state?.isWindow) history[replace || history.state?.isWindow ? "replaceState" : "pushState"](null, "", `#${id}`);
  arrive();
}

/** The two stops between items only fit when everything before them is decided. */
function fitting(id) {
  if (find(id)) return id;
  const open = nextOpen(state.entries, null);
  if (id === PAUSE && open?.type === "requirement") return PAUSE;
  return open?.id ?? END;
}

/** Where to go after a decision. The last question is followed by a short stop. */
function afterwards(entry) {
  if (isNote(entry)) return entry.id;
  const next = nextOpen(state.entries, entry.id);
  if (!next) return END;
  const hasQuestions = state.entries.some((one) => one.type === "question" && isOpen(one));
  return entry.type === "question" && !hasQuestions ? PAUSE : next.id;
}

// Saving

const drawn = () => new Promise((done) => { requestAnimationFrame(() => requestAnimationFrame(done)); });

/** Runs one piece of work and shows what went wrong with it. Returns whether it was saved. */
async function run(work) {
  try {
    await work();
    return true;
  } catch (error) {
    set({ trouble: error.message, isBehind: Boolean(error.isBehind), asking: null });
    sayNews().scrollIntoView({ block: "nearest" });
    return false;
  } finally {
    await drawn();
  }
}

/** Saves wait for each other, so none is lost. */
function inTurn(work) {
  turn = turn.then(() => run(work));
  return turn;
}

/** Nothing else can be decided until the last decision is on the screen. */
async function send(work) {
  if (isDeciding) return false;
  isDeciding = true;
  return inTurn(work).finally(() => { isDeciding = false; });
}

/** Sends one step with the number of the last save this page has seen, and keeps what comes back. */
async function put(action, body) {
  set({ view: await save(action, { ...body, saves: state.view.saves }), ...CALM, isStart: false });
}

const remember = (entries) => [...state.done, entries.map(({ id, item }) => ({ id, before: item.decision }))];

function decide(choice) {
  const [entry, form] = [current(), state.form];
  return send(() => decideOn(entry, choice, form));
}

async function decideOn(entry, choice, form) {
  const done = remember([entry]);
  await put("decide", { id: entry.id, ...choice });
  if (form) dropDraft(entry.id, form);
  set({ done, form: null });
  const now = find(entry.id);
  const copy = choice.action === "ask" ? questionsIn(now.item.question).join("\n") : null;
  show(afterwards(entry), { receipt: { done: `${outcome(now)}.`, about: nameOf(now), undo: true, copy } });
}

/** Approves several at once. Lines that were never on the screen are asked about first, as for a single one. */
function approveAll(entries, isSure = false) {
  const lines = entries.reduce((sum, { item }) => sum + unseen(item, state.seen), 0);
  if (lines && !isSure) {
    set({ ...CALM, asking: { lines, entries } });
    const bar = sayNews();
    bar.focus({ preventScroll: true });
    return bar.scrollIntoView({ block: "nearest" });
  }
  return send(async () => {
    const done = remember(entries);
    await put("decide", { ids: entries.map(({ id }) => id), action: "approve" });
    set({ done });
    stay(nextOpen(state.entries, state.id)?.id ?? END, { done: "Approved.", about: `${plural(entries.length, "requirement")} at once`, undo: true });
  });
}

/** Says what was done. With the list open the list stays, else the page goes to ``id``. */
function stay(id, receipt) {
  if (!$("index").open) return show(id, { receipt });
  set({ receipt, id: fitting(state.id) });
  return drawAll();
}

/** Puts every item of a step back as it was: open again, or with its earlier decision and the day it was made. */
const takeBack = (steps, done) => send(async () => {
  const undone = Object.fromEntries(steps.filter(({ id }) => find(id)?.item.decision).map(({ id }) => [id, find(id).item.decision]));
  const fresh = steps.filter(({ id, before }) => !before && find(id)?.item.decision).map(({ id }) => id);
  if (fresh.length) await put("undo", { ids: fresh });
  for (const { id, before } of steps.filter((step) => step.before)) {
    const { action, note, changes, answer, at } = before;
    await put("decide", { id, action, note, changes, answer, made_at: at });
  }
  set({ done, undone: { ...state.undone, ...undone } });
  const about = `${steps.length === 1 ? "" : `${plural(steps.length, "requirement")} open again.`}${nextUndo(done.at(-1), state.entries)}`;
  stay(steps[0].id, { done: "Taken back.", about, undo: done.length > 0 });
});

const undo = () => state.done.length && takeBack(state.done.at(-1), state.done.slice(0, -1));
/** Opens a decision again. It counts as a step, so Undo brings the decision back. */
const reopen = () => takeBack([{ id: state.id, before: null }], remember([current()]));

/** Gets what other windows have saved. An item they decided shows their decision, and typed words are kept. */
const refresh = () => send(async () => {
  const before = current()?.item.decision?.at;
  const view = await load();
  set({ view, ...CALM });
  if (current()?.item.decision?.at !== before) set({ form: null });
  drawAll();
  if ($("small").open) on.dates();
});

// What the buttons do

function approve(isSure) {
  if (isSure || !unseen(current().item, state.seen)) return decide({ action: "approve" });
  set({ isSure: true });
  drawFoot();
  $("dock").querySelector(".note").focus({ preventScroll: true });
  return showDock($("dock"));
}

function notYet() {
  const isBulk = Boolean(state.asking);
  set({ isSure: false, asking: null });
  drawFoot();
  (isBulk ? openWindow()?.querySelector("#find") ?? $("main").querySelector("h1") : $("dock").querySelector(".choices button")).focus({ preventScroll: true });
}

function openForm(form, field) {
  set({ form, isSure: false, writing: { ...state.writing, [state.id]: form } });
  drawFoot();
  $("dock").scrollTop = 0; // the form before it may have been scrolled
  $("dock").querySelector(field ? `[name="${field}"]` : "textarea, input, select").focus({ preventScroll: true });
  showDock($("dock").querySelector(".form header"), "start");
}

/** Closes the form. Words that were typed wait there for the next time. */
function closeForm() {
  const { form } = state;
  set({ form: null, trouble: null, writing: { ...state.writing, [state.id]: null } });
  drawFoot();
  $("dock").querySelector(`[data-form="${form}"]`)?.focus({ preventScroll: true });
}

function startOver() {
  dropDraft(state.id, state.form);
  $("dock").replaceChildren();
  openForm(state.form);
}

function showLine(at) {
  const { item } = current();
  if (at < 0 || at >= linesOf(item).length) return;
  set({ line: at, isSure: false });
  keepPlace(() => $("main").querySelector(".lines").replaceWith(lineStage(item, state, room, on)), () => $("main").querySelector(".dots [aria-current]"));
  checkSizes($("main"));
  if (!isLineOnScreen()) $("main").querySelector(".lines").scrollIntoView({ block: "start" });
  drawFoot();
  look();
}

async function copy(words) {
  try {
    await navigator.clipboard.writeText(words);
    $("said").textContent = "Copied.";
    return true;
  } catch {
    set({ trouble: "The browser did not allow copying. Allow it for this page, then try again." });
    sayNews();
    return false;
  }
}

const on = Object.freeze({
  decide, approve, approveAll, notYet, copy, undo, reopen, refresh, startOver,
  go: (id) => show(id),
  jump(id) {
    $("index").close();
    show(id);
  },
  /** Only in a copy: takes every decision of the launch record out, so a visitor can make them. */
  begin() {
    $("index").close();
    set({ view: atTheStart(), seen: [], done: [], undone: {}, writing: {}, lines: {}, isStart: true });
    show(state.entries[0].id);
  },
  step(by) {
    const at = state.entries.findIndex((entry) => entry.id === state.id);
    const next = at < 0 ? (by < 0 ? state.entries.findLast((entry) => entry.type === "question" || state.id === END) : nextOpen(state.entries, null)) : state.entries[at + by];
    if (next) show(next.id);
  },
  form: openForm, cancel: closeForm, line: showLine,
  dismiss() {
    set({ ...CALM });
    sayNews();
    (openWindow()?.querySelector("header button:last-of-type") ?? $("dock").querySelector("textarea, input, button") ?? $("all")).focus({ preventScroll: true });
  },
  index: () => inWindow(() => openIndex($("index"), state, room, on)),
  whole: (strip) => inWindow(() => openWhole($("whole"), strip, room)),
  dates: () => ($("small").open ? openDates($("small"), state.view, on) : inWindow(() => openDates($("small"), state.view, on))),
  keys: () => inWindow(() => openKeys($("small"), state.keysOn, setKeys)),
  marks: () => inWindow(() => openKeys($("small"), state.keysOn, setKeys, "marks")),
  hideDone(isHidingDone) {
    set({ isHidingDone });
    keep("launch.hide", isHidingDone ? "yes" : "no");
  },
  /** Returns the dates as they are saved now, so the window never shows one that was not saved. */
  async date(event, date) {
    await inTurn(async () => {
      await put("event", { event, date });
      drawAll();
    });
    return state.view;
  },
});

function setKeys(keysOn) {
  set({ keysOn });
  keep("launch.keys", keysOn ? "yes" : "no");
  document.body.classList.toggle("no-keys", !keysOn);
}

// Starting

function listen() {
  listenToKeys(() => state, on);
  addEventListener("popstate", () => {
    if (closeByBack() && openWindow()) return;
    const id = location.hash.slice(1);
    if (id !== state.id && (find(id) || [PAUSE, END].includes(id))) show(fitting(id), {}, { replace: true });
  });
  addEventListener("resize", () => checkSizes($("main")));
  addEventListener("beforeunload", (event) => hasDrafts() && event.preventDefault());
  listenToWindows(() => {
    set({ ...CALM });
    sayNews();
    see();
  });
  phone.addEventListener("change", draw);
  $("skip").addEventListener("click", (event) => {
    event.preventDefault();
    $("dock").querySelector("textarea, input, select, button")?.focus();
  });
  watchCovers(look);
}

async function start() {
  try {
    const view = await load();
    set({ view });
    setKeys(state.keysOn);
    const [asked, open] = [location.hash.slice(1), state.entries.find(isOpen)];
    const isOver = isFinished(state.entries);
    set({ isStart: isOver || state.entries.every(isOpen) });
    listen();
    show(find(asked) || [PAUSE, END].includes(asked) ? fitting(asked) : open?.id ?? (isOver ? state.entries[0].id : END), {}, { replace: true });
  } catch (error) {
    $("main").replaceChildren(h("p", { class: "between", role: "alert" }, `The page could not load. ${error.message}`));
  }
}

start();
