// A whole page of the documents, opened at the marked words of one cut-out, with the pages before and after it.

import { words } from "./api.js";
import { address, marksOn } from "./crop.js";
import { button, h } from "./dom.js";

const ALL = { x: 0, top: 0, width: 1, height: 1 };

const BESIDE = 16; // px of paper to the left of the first words

/** The first marked words in the middle, and the left-most ones at the edge when the page is wider than the window. */
function toMarks(scroller, strip) {
  const boxes = [...strip.marks, ...strip.money];
  const { offsetWidth: width, offsetHeight: height } = scroller.querySelector(".sheet-whole");
  const [first, left] = [boxes.toSorted((a, b) => a[1] - b[1])[0], Math.min(...boxes.map((box) => box[0]))];
  const middle = first ? ((first[1] + first[3]) / 2) * height - scroller.clientHeight / 2 : 0;
  scroller.scrollTo({ left: boxes.length ? left * width - BESIDE : 0, top: middle });
}

/** The words of the page as text, for a screen reader or for copying. */
async function showWords(place, { doc, page }) {
  place.replaceChildren(h("p", { class: "quiet" }, "Reading the page."));
  const text = await words(doc, page).catch((error) => error.message);
  place.replaceChildren(h("pre", {}, text.trim() || "This page has no words the computer can read."));
}

export function openWhole(dialog, { doc, page: first, marks = [], money = [] }, room) {
  const paper = room.view.deal.documents.find((one) => one.role === doc);
  const last = paper.first_page + paper.pages - 1;
  let [page, isText] = [first, false];
  const scroller = h("div", { class: "scroller", tabindex: "0", role: "region", "aria-label": "The page" });
  const title = h("h2", { id: "whole-title", "aria-live": "polite" });
  const turn = (by) => { page += by; show(); };
  const [back, next] = [button("Page back", () => turn(-1)), button("Next page", () => turn(1))];
  const kind = button("Read as text", () => { isText = !isText; show(); });

  function show() {
    const strip = { doc, page, ...(page === first ? { marks, money } : { marks: [], money: [] }) };
    const name = `${paper.label}, page ${page}`;
    title.textContent = name;
    [back.disabled, next.disabled] = [page <= paper.first_page, page >= last];
    if (document.activeElement === document.body) scroller.focus({ preventScroll: true });
    kind.textContent = isText ? "Show the picture" : "Read as text";
    if (isText) return showWords(scroller, strip);
    const picture = h("img", { src: address(strip), alt: `All of ${name}. Use Read as text to hear its words.` });
    scroller.replaceChildren(h("div", { class: "sheet-whole" }, picture, marksOn(strip, ALL)));
    const settle = () => picture.isConnected && toMarks(scroller, strip);
    return picture.decode().then(settle, settle);
  }

  dialog.replaceChildren(h("header", {}, title, back, next, kind, button("Close", () => dialog.close())), scroller);
  dialog.showModal();
  show();
  scroller.focus({ preventScroll: true });
}
