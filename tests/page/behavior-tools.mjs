// What several test files share.

import { isAt, open } from "./deal.mjs";

/** A page whose deal was changed on its way to the browser, for states this deal does not have. */
export async function openWith(t, change, options) {
  const page = await open(t, options);
  await page.route("**/api/deal", async (route) => route.fulfill({ json: change(await (await route.fetch()).json()) }));
  await page.reload();
  await page.waitForSelector("h1");
  return page;
}

export const frames = (page) => page.evaluate(() => new Promise((done) => { requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(done))); }));
export const focused = (page) => page.evaluate(() => { const one = document.activeElement; return `${one.tagName} ${one.name || one.getAttribute("aria-label") || one.textContent}`; });
export const inSight = (page, selector) => page.locator(selector).first().evaluate((node) => {
  const { top, bottom } = node.getBoundingClientRect();
  return top >= -1 && bottom <= innerHeight + 1;
});
export const go = async (page, id) => { await page.evaluate((to) => { location.hash = to; }, id); await isAt(page, id); await frames(page); };
export const longest = ({ rows }) => rows.toSorted((a, b) => b.lines.length - a.lines.length)[0];
export const ANSWER = { text: "Support is included for all three years.", by_role: "Vendor account manager", date: "2026-12-20", where: "Email of December 20", changes_contract: true, signed_on: null };
export const stopSaving = (page) => page.route("**/api/{decide,event,undo}", (route) => route.abort());
