// Talks to the small server on this computer. Every reply is the whole page, so nothing gets out of step.
// A copy on the web has no server behind it. There a decision stays in this window.

import { finished, tried } from "./tryout.js";

const STOPPED = "Launch has stopped on this computer, so nothing was saved. Start it again in the terminal, then try once more.";

async function read(address, options) {
  const reply = await fetch(address, options).catch(() => { throw new Error(STOPPED); });
  const data = await reply.json().catch(() => ({ error: "The page got an answer it could not read" }));
  if (!reply.ok) throw Object.assign(new Error(data.error ?? "That did not save"), { isBehind: Boolean(data.behind) });
  return data;
}

let [first, now] = [null, null]; // only in a copy: the deal as it came, and as it stands in this window

export async function load() {
  const view = await read("api/deal");
  if (!view.is_copy) return view;
  [first, now] = [view, view.made ? finished(view) : view];
  return now;
}

/** Only in the copy of a finished launch: the deal as it was before anybody had decided anything. */
export function atTheStart() {
  now = first;
  return now;
}

export const words = async (doc, page) => (await read(`words/${doc}-${page}`)).text;

export async function save(action, body) {
  if (first) {
    now = tried(first, now, action, body);
    return now;
  }
  return read(`api/${action}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Launch": "1" },
    body: JSON.stringify(body),
  });
}
