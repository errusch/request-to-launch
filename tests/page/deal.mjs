// Opens the real page on a copy of a real deal. Each test file gets its own server and its own copy.
// DEAL is the folder to copy, PLAYWRIGHT_CORE the folder of playwright-core, CHROME the browser, SHOTS a folder for pictures.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before } from "node:test";

const ROOT = join(import.meta.dirname, "..", "..");
const DEAL = process.env.DEAL ?? join(ROOT, "deals", "cooper-city");
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_CORE ?? "playwright-core");
const PORT = await freePort();
const URL = `http://localhost:${PORT}/`;
const { SHOTS } = process.env;
const DECISIONS = "decisions.json";
const folder = mkdtempSync(join(tmpdir(), "review-"));
let browser;
let server;

/** A port nobody uses. A fixed one can belong to another program, and then the tests wait for an answer that never comes. */
function freePort() {
  return new Promise((done) => {
    const probe = createServer().listen(0, "127.0.0.1", () => {
      const { port } = probe.address();
      probe.close(() => done(port));
    });
  });
}

const PYTHON = join(ROOT, ".venv", "bin", "python");
const command = (...words) => [PYTHON, ["-m", "request_to_launch.cli", ...words], { env: { ...process.env, PYTHONPATH: join(ROOT, "src") }, stdio: "ignore" }];

/** Writes the copy for a web address into this folder. */
export const copyTo = (out) => execFileSync(...command("copy", DEAL, out));

async function start() {
  server = spawn(...command("review", folder, "--port", String(PORT), "--as", "Tester"));
  for (let i = 0; i < 100; i += 1) {
    if (await fetch(URL).then((reply) => reply.ok, () => false)) return;
    await new Promise((done) => setTimeout(done, 100));
  }
  throw new Error("The server did not start.");
}

before(async () => {
  for (const name of ["deal.json", "findings.json", "history.json", "scans.json", "pages", "pdf"]) {
    if (existsSync(join(DEAL, name))) cpSync(join(DEAL, name), join(folder, name), { recursive: true });
  }
  [browser] = await Promise.all([chromium.launch({ executablePath: process.env.CHROME, headless: true }), start()]);
});
after(async () => {
  await browser?.close();
  server?.kill();
  rmSync(folder, { recursive: true, force: true });
});

export const saved = () => (existsSync(join(folder, DECISIONS)) ? JSON.parse(readFileSync(join(folder, DECISIONS), "utf8")) : { items: {}, events: {} });
export const view = () => fetch(`${URL}api/deal`).then((reply) => reply.json());
export const questionsOf = ({ problems }) => problems.filter((p) => p.level !== "note");

/** Saves a decision without the page, to get to a later moment quickly. */
export async function post(action, body) {
  const reply = await fetch(`${URL}api/${action}`, { method: "POST", headers: { "Content-Type": "application/json", "X-Launch": "1" }, body: JSON.stringify(body) });
  assert.equal(reply.status, 200, await reply.clone().text());
  return reply.json();
}

/** Nothing decided yet, or everything the launch record says when nobody has decided anything in this folder. */
function reset(isFinished) {
  if (isFinished) rmSync(join(folder, DECISIONS), { force: true });
  else writeFileSync(join(folder, DECISIONS), JSON.stringify({ events: {}, items: {} }));
}

/** A fresh page with nothing decided yet. Anything the browser complains about fails the test. */
export async function open(t, { path = "", width = 1440, height = 900, at = "", keep = false, finished = false, motion = "reduce", expected = /^$/ } = {}) {
  if (!keep) reset(finished);
  const context = await browser.newContext({ viewport: { width, height }, reducedMotion: motion, permissions: ["clipboard-read", "clipboard-write"], hasTouch: width < 900 });
  const page = await context.newPage();
  const wrong = [];
  page.on("pageerror", (error) => wrong.push(error.message));
  page.on("console", (message) => message.type() === "error" && !expected.test(message.text()) && wrong.push(message.text()));
  page.setDefaultTimeout(5000);
  await page.goto(`${URL}${path}${at ? `#${at}` : ""}`);
  await page.waitForSelector("h1");
  await page.evaluate(() => document.fonts.ready);
  t.after(async () => {
    await context.close();
    assert.deepEqual(wrong, []);
  });
  return page;
}

/** Waits until the page takes the next decision, then presses a key. */
export async function press(page, key) {
  await page.evaluate(() => new Promise((done) => { requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(done))); }));
  await page.keyboard.press(key);
}

export async function shot(page, name) {
  if (!SHOTS) return;
  mkdirSync(SHOTS, { recursive: true });
  await page.waitForTimeout(150);
  await page.screenshot({ path: join(SHOTS, `${name}.png`) });
}

export const text = (page, selector) => page.locator(selector).first().innerText();
export const choice = (page, name) => page.locator("#dock").getByRole("button", { name, exact: typeof name === "string" });
export const told = (page, words) => page.locator(".slot.receipt", { hasText: words }).waitFor();
export async function reload(page, at) {
  if (at !== undefined) await page.goto(`${URL}${at ? `#${at}` : ""}`);
  await page.reload();
  await page.waitForSelector("h1");
}

/** Waits until something has been written to the decisions file. */
export async function until(isTrue) {
  for (let i = 0; i < 50; i += 1) {
    if (isTrue(saved())) return;
    await new Promise((done) => setTimeout(done, 60));
  }
  assert.fail(`This never happened: ${isTrue}. The file holds ${JSON.stringify(saved().events)}`);
}
export const isAt = (page, id) => page.waitForFunction((want) => location.hash === `#${want}`, id);
