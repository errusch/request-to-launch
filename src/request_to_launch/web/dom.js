// Small helpers. Text always goes in as text, never as HTML.

export const $ = (id) => document.getElementById(id);

export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(props ?? {})) {
    if (value === null || value === undefined || value === false) continue;
    if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
    else if (name === "class") node.className = value;
    else if (name === "value") node.value = value;
    else if (name === "style") for (const [key, v] of Object.entries(value)) node.style.setProperty(key, v);
    else if (name in node && typeof value !== "string") node[name] = value;
    else node.setAttribute(name, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

const SVG = "http://www.w3.org/2000/svg";

export function s(tag, props = {}, ...children) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(props)) if (value !== null && value !== undefined) node.setAttribute(name, value);
  node.append(...children.flat(Infinity).filter(Boolean));
  return node;
}

/** Anything earlier is a year that is still being typed. */
export const FIRST_DAY = "2000-01-01";
/** Stops a year at four digits. */
export const LAST_DAY = "2099-12-31";

export const plural = (count, one, many = `${one}s`) => `${count} ${count === 1 ? one : many}`;

export const list = (words) =>
  words.length < 2 ? words.join("") : `${words.slice(0, -1).join(", ")} and ${words.at(-1)}`;

/** The start of a sentence, moved into the middle of one. Names and short forms keep their capitals. */
export const inside = (text) => (/^[A-Z][a-z]/.test(text) ? text[0].toLowerCase() + text.slice(1) : text).replace(/\.$/, "");

/** A button with the key that does the same. */
export const button = (label, onclick, { letter, main, name, ...props } = {}) =>
  h("button", { type: "button", class: `btn${main ? " main" : ""}`, "aria-keyshortcuts": letter, "aria-label": name, onclick, ...props },
    label, letter ? h("kbd", { "aria-hidden": "true" }, letter) : null);

export const link = (label, onclick, props = {}) => h("button", { type: "button", class: "link", onclick, ...props }, label);

const SAID_FOR = 2500;

/** A button that copies words and says so in its own label. ``copy`` answers whether the browser allowed it. */
export function copier(label, words, copy) {
  const node = button(label, async () => {
    if (!(await copy(words))) return;
    node.style.minWidth = `${node.offsetWidth}px`;
    node.textContent = "Copied";
    setTimeout(() => { node.textContent = label; }, SAID_FOR);
  });
  return node;
}
