// The copy for a web address, served the way a plain web host does it: files only, no program behind them.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { extname, join, normalize } from "node:path";
import { after, before, test } from "node:test";

const ROOT = join(import.meta.dirname, "..", "..");
const DEAL = process.env.DEAL ?? join(ROOT, "deals", "cooper-city");
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_CORE ?? "playwright-core");
const KINDS = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".webp": "image/webp", ".woff2": "font/woff2" };
const out = mkdtempSync(join(tmpdir(), "copy-"));
const asked = [];
let browser;
let server;
let home;

function answer(request, reply) {
  asked.push(`${request.method} ${request.url}`);
  const path = join(out, normalize(decodeURI(request.url.split("?")[0])).replace(/^\/example/, ""));
  const file = existsSync(path) && statSync(path).isDirectory() ? join(path, "index.html") : path;
  if (request.method !== "GET" || !existsSync(file)) return reply.writeHead(request.method === "GET" ? 404 : 405).end();
  return reply.writeHead(200, { "Content-Type": KINDS[extname(file)] ?? "application/octet-stream" }).end(readFileSync(file));
}

before(async () => {
  execFileSync(join(ROOT, ".venv", "bin", "python"), ["-m", "request_to_launch.cli", "copy", DEAL, out], { env: { ...process.env, PYTHONPATH: join(ROOT, "src") } });
  server = createServer(answer);
  await new Promise((done) => { server.listen(0, "127.0.0.1", done); });
  home = `http://127.0.0.1:${server.address().port}/example/`;
  browser = await chromium.launch({ executablePath: process.env.CHROME, headless: true });
});
after(async () => {
  await browser?.close();
  server?.close();
  rmSync(out, { recursive: true, force: true });
});

const deal = () => JSON.parse(readFileSync(join(out, "api", "deal"), "utf8"));
const left = (page) => page.locator("#bar .left").innerText();

/** Opens the copy. ``change`` can set the deal to another moment. */
async function visit(t, change = null, width = 1440) {
  const context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  const page = await context.newPage();
  const wrong = [];
  page.on("pageerror", (error) => wrong.push(error.message));
  page.on("console", (message) => message.type() === "error" && wrong.push(message.text()));
  page.setDefaultTimeout(5000);
  if (change) await page.route("**/api/deal", (route) => route.fulfill({ json: change(deal()) }));
  await page.goto(home);
  await page.waitForSelector("h1");
  t.after(async () => { await context.close(); assert.deepEqual(wrong, []); });
  return page;
}

/** A deal nobody has kept a launch record for. */
const unlaunched = ({ made, ...rest }) => ({ ...rest, record: null });

test("the copy of a finished launch opens finished, and a visitor can make every decision again", async (t) => {
  const page = await visit(t);
  const { problems, rows, record } = deal();
  const title = await page.locator("h1").innerText();
  assert.equal(await left(page), `All ${rows.length} passed`);
  assert.match(await page.locator("#slot").innerText(), new RegExp(`Live since ${record.live}\\.`));
  assert.match(await page.locator("#bar").innerText(), /Try it here\. Nothing is saved\./);
  await page.locator("#bar").getByRole("button", { name: "Start from the beginning" }).click();
  await page.locator("#bar .left", { hasText: "to decide" }).waitFor();
  assert.equal(await left(page), `${problems.filter(({ level }) => level !== "note").length + rows.length} to decide`);
  assert.equal(await page.locator("h1").innerText(), title);
  assert.equal(await page.getByRole("button", { name: "Start from the beginning" }).count(), 0, "it is there already");
  const said = await page.locator("body").innerText();
  assert.ok(!["Live since", record.about, record.label].some((words) => said.includes(words)), "nothing of the launch record is left");
  await page.keyboard.press("a");
  await page.locator(".slot.receipt", { hasText: "Waiting for" }).waitFor();
  assert.notEqual(await page.locator("h1").innerText(), title);
  await page.goto(home);
  await page.reload();
  await page.waitForSelector("h1");
  assert.equal(await left(page), `All ${rows.length} passed`, "a reload brings the finished launch back");
  assert.deepEqual(asked.filter((line) => !line.startsWith("GET")), []);
});

test("in the copy, Undo after opening a passed requirement again brings back that it passed", async (t) => {
  const page = await visit(t);
  const { rows, made } = deal();
  const { id } = rows.at(-1);
  const { passed } = made.rows[id];
  await page.goto(`${home}#${id}`);
  await page.locator(".path", { hasText: `The test passed on ${passed}.` }).waitFor();
  await page.locator("#dock").getByRole("button", { name: "Open it again", exact: true }).click();
  await page.locator(".slot.receipt", { hasText: "Taken back" }).waitFor();
  assert.equal(await left(page), "1 to decide");
  await page.locator("#slot").getByRole("button", { name: "Undo" }).click();
  await page.locator(".path", { hasText: `The test passed on ${passed}.` }).waitFor();
  assert.equal(await left(page), `All ${rows.length} passed`);
});

test("on a phone the way back to the beginning is in the list", async (t) => {
  const page = await visit(t, null, 390);
  await page.getByRole("button", { name: "See all" }).click();
  await page.locator("#index").getByRole("button", { name: "Start from the beginning" }).click();
  await page.locator("#index").waitFor({ state: "hidden" });
  assert.match(await page.locator("#slot").innerText(), /Try it here\. Nothing is saved\./);
});

test("the copy of a deal without a launch record starts with nothing decided", async (t) => {
  const page = await visit(t, unlaunched);
  assert.match(await left(page), /to decide$/);
  for (const name of ["Weekly status", "Start from the beginning"]) assert.equal(await page.getByText(name).count(), 0, name);
});

test("a copy shows whole pages and their words", async (t) => {
  const page = await visit(t);
  await page.getByRole("button", { name: /See the whole page/ }).first().click();
  const picture = page.locator("#whole img").first();
  await picture.waitFor();
  await page.waitForFunction(() => document.querySelector("#whole img").naturalWidth > 500);
  await page.getByRole("button", { name: "Read as text" }).click();
  await page.waitForFunction(() => document.querySelector("#whole pre")?.innerText.length > 100);
});

test("the last screen of a copy says that nothing was sent", async (t) => {
  const made = (action) => ({ action, by: "Visitor", at: "2026-12-23T08:00:00Z", note: "", changes: {}, answer: null });
  const page = await visit(t, (given) => ({ ...unlaunched(given), rows: given.rows.map((row) => ({ ...row, decision: made("approve") })),
    problems: given.problems.map((item) => ({ ...item, decision: made("settled") })) }));
  const said = await page.locator("#main").innerText();
  assert.match(said, /On your own computer, the tool puts the plan in Jira/);
  assert.doesNotMatch(said, /in the terminal|plan date/i);
});

test("a copy asks only for what it can work out: no plan date, no stage, no due date, no lines to take out", async (t) => {
  const page = await visit(t);
  assert.equal(await page.getByRole("button", { name: "Plan dates" }).count(), 0);
  const { id } = deal().rows.find(({ lines }) => lines.length > 2);
  await page.goto(`${home}#${id}`);
  await page.locator(".facts").waitFor();
  const before = await page.locator(".facts").innerText();
  await page.keyboard.press("c");
  await page.locator('[name="text"]').fill("Shorter words");
  for (const name of ["ready_by", "due_kind", "line"]) assert.equal(await page.locator(`#dock [name="${name}"]`).count(), 0, name);
  await page.getByRole("button", { name: "Save and approve" }).click();
  await page.locator(".slot.receipt").waitFor();
  await page.goto(`${home}#${id}`);
  await page.locator("h1", { hasText: "Shorter words" }).waitFor();
  assert.equal(await page.locator(".facts").innerText(), before, "the dates of the launch record stay");
  assert.match(await page.locator(".path").innerText(), /not run yet/, "the test that passed was for the words before");
});
