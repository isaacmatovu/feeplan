import { SCHOOL_SITES } from "./js/schools.js";
import { buildPlan, band, SECTIONS } from "./js/plan.js";

const KEY = "feeplan-v1";
let data = { children: [], money: { saved: 0, monthly: 0 } };
try { data = JSON.parse(localStorage.getItem(KEY)) || data; } catch { /* storage unavailable */ }
const fees = {};
const loading = Promise.all(Object.entries(SCHOOL_SITES).map(async ([id, site]) => {
  try {
    const response = await fetch(`${site.origin}/fees.json`);
    if (response.ok) fees[id] = await response.json();
  } catch { /* shown as unavailable */ }
}));

const ugx = (n) => `UGX ${n.toLocaleString("en-UG")}`;
function today() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function save() {
  try { localStorage.setItem(KEY, JSON.stringify(data)); } catch { /* keep in memory */ }
  render();
}

function getState() {
  const known = data.children.filter((c) => fees[c.school]);
  return {
    schools: Object.entries(SCHOOL_SITES).map(([id, s]) => ({ id, name: s.name, available: Boolean(fees[id]) })),
    ...data,
    notPlanned: data.children.filter((c) => !fees[c.school]).map((c) => c.name),
    plan: buildPlan(known, data.money, fees, today()),
  };
}

async function ready() { await loading; return getState(); }

async function addChild({ name, school, cls, section }) {
  await loading;
  name = String(name).trim();
  if (!name) return { ok: false, reason: "Give a first name or nickname." };
  if (!fees[school]) return { ok: false, reason: "That school's fees could not be loaded." };
  if (!SECTIONS.includes(section) || fees[school].tuition[section]?.[band(cls)] === undefined) {
    return { ok: false, reason: `${fees[school].name} has no ${section} place for ${cls}.` };
  }
  // Same name replaces the entry, so a correction does not count a child twice.
  data.children = [...data.children.filter((c) => c.name.toLowerCase() !== name.toLowerCase()), { name, school, cls, section }];
  save();
  return getState();
}

async function setMoney({ saved, monthly }) {
  await loading;
  if (![saved, monthly].every((n) => Number.isInteger(n) && n >= 0)) return { ok: false, reason: "Amounts must be whole numbers of shillings, zero or more." };
  data.money = { saved, monthly };
  save();
  return getState();
}

function clearPlan() {
  data = { children: [], money: { saved: 0, monthly: 0 } };
  save();
  return { ok: true };
}

function render() {
  if (typeof document === "undefined") return;
  const state = getState();
  const list = document.querySelector("#children");
  list.replaceChildren(...data.children.map((c) =>
    el("li", "", `${c.name} · ${c.cls} ${c.section} · ${SCHOOL_SITES[c.school]?.name}`)));
  const box = document.querySelector("#plan");
  box.replaceChildren();
  if (state.notPlanned.length) box.append(el("p", "warn", `Fees not loaded for: ${state.notPlanned.join(", ")}.`));
  const { plan } = state;
  if (!plan.children.length) {
    box.append(el("p", "empty", "Add a child and your plan appears here."));
    return;
  }
  const status = el("p", plan.shortfall ? "status short" : "status ok",
    plan.shortfall ? `You are short by ${ugx(plan.shortfall)}` : "You are on track to cover next term");
  const tiles = el("div", "tiles");
  tiles.append(tile("Term total", ugx(plan.total)), tile("Saved now", ugx(plan.saved)), tile("Added monthly", ugx(plan.monthly)));
  const timeline = el("ol", "timeline");
  for (const p of plan.payments) {
    const item = el("li", p.shortfall ? "short" : "ok");
    const bar = el("progress");
    bar.max = p.totalDueByThen;
    bar.value = Math.min(p.availableByThen, p.totalDueByThen);
    bar.setAttribute("aria-label", `Money ready by ${niceDate(p.date)}`);
    item.append(
      el("strong", "", niceDate(p.date)),
      el("span", "amount", `Pay ${ugx(p.amount)}`),
      bar,
      el("small", "", p.shortfall ? `Short by ${ugx(p.shortfall)}` : "Covered"),
    );
    timeline.append(item);
  }
  const breakdown = el("ul", "breakdown");
  for (const c of plan.children) {
    breakdown.append(el("li", "", `${c.name}: tuition ${ugx(c.tuition)} + requirements ${ugx(c.requirements)}`));
  }
  box.append(status, tiles, timeline, breakdown);
}

function el(tag, className = "", text = "") {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function tile(label, value) {
  const node = el("div", "tile");
  node.append(el("small", "", label), el("strong", "", value));
  return node;
}

function niceDate(iso) {
  return new Date(`${iso}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
}

export const App = { page: { getState, ready, addChild, setMoney, clearPlan } };

if (typeof document !== "undefined") {
  const money = document.querySelector("#money-form");
  money.saved.value = data.money.saved;
  money.monthly.value = data.money.monthly;
  const report = (result) => { document.querySelector("#error").textContent = result.ok === false ? result.reason : ""; };
  document.querySelector("#child-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    report(await addChild(Object.fromEntries(new FormData(event.target))));
  });
  money.addEventListener("submit", async (event) => {
    event.preventDefault();
    report(await setMoney({ saved: Number(money.saved.value), monthly: Number(money.monthly.value) }));
  });
  document.querySelector("#clear").addEventListener("click", () => {
    if (confirm("Delete the children and amounts saved in this browser?")) clearPlan();
  });
  for (const button of document.querySelectorAll("[data-prompt]")) {
    button.addEventListener("click", () => {
      const input = document.querySelector("#ns-input");
      if (!input) return;
      input.value = button.dataset.prompt;
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.focus();
      input.scrollIntoView({ block: "center" });
    });
  }
  render();
  loading.then(render);
}
