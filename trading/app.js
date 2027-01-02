const PAGES = ["rules", "decisions", "outcomes", "losses", "build"];

function pageFromHash() {
  const hash = (location.hash || "#rules").slice(1);
  return PAGES.includes(hash) ? hash : "rules";
}

function showPage(name) {
  for (const page of PAGES) {
    const section = document.getElementById(`page-${page}`);
    const link = document.querySelector(`.log-nav a[href="#${page}"]`);
    const active = page === name;
    section.hidden = !active;
    if (active) {
      link.setAttribute("aria-current", "page");
      document.title = `${link.textContent} · Trading Brain research log`;
    } else {
      link.removeAttribute("aria-current");
    }
  }
}

async function loadJson(name) {
  const response = await fetch(`data/${name}`, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`data/${name} ${response.status}`);
  }
  return response.json();
}

function fmtPct(value) {
  if (value === null || value === undefined) return "—";
  const number = Number(value);
  const sign = number > 0 ? "+" : "";
  return `${sign}${number.toFixed(2)}%`;
}

function fmtPrice(value) {
  if (value === null || value === undefined) return "—";
  return Number(value).toLocaleString("en-US", { maximumFractionDigits: 6 });
}

function gradeClass(score) {
  if (!score) return "grade-pending";
  return `grade-${String(score).replaceAll(" ", "-")}`;
}

function gradeLabel(score) {
  return score || "ungraded";
}

function el(tag, attrs, text) {
  const node = document.createElement(tag);
  if (attrs) {
    for (const [key, value] of Object.entries(attrs)) {
      if (key === "className") node.className = value;
      else node.setAttribute(key, value);
    }
  }
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderDecisions(rows) {
  const body = document.getElementById("decisions-body");
  const empty = document.getElementById("decisions-empty");
  body.replaceChildren();
  if (!rows.length) {
    empty.hidden = false;
    return;
  }
  empty.hidden = true;
  for (const row of rows) {
    const tr = document.createElement("tr");
    tr.append(
      el("td", { "data-label": "When (Brisbane)" }, `${row.date} ${row.hour}`),
      el("td", { "data-label": "Symbol" }, row.symbol),
      el("td", { "data-label": "Status" }, row.status),
      el("td", { "data-label": "Skipped by" }, row.skipped_by),
      el("td", { className: "reason", "data-label": "Reason" }, row.reason),
      el("td", { className: gradeClass(row.score), "data-label": "Grade" }, gradeLabel(row.score)),
      el("td", { "data-label": "24h move" }, fmtPct(row.move_24h_pct)),
      el("td", { "data-label": "Price at decision" }, fmtPrice(row.price_at_decision)),
    );
    body.append(tr);
  }
}

function countOutcomes(rows, status) {
  const subset = rows.filter((row) => row.status === status);
  return {
    total: subset.length,
    hitTarget: subset.filter((row) => row.outcome === "hit target").length,
    hitStop: subset.filter((row) => row.outcome === "hit stop").length,
    open: subset.filter((row) => row.outcome === "open").length,
    unknown: subset.filter((row) => row.outcome === "unknown").length,
  };
}

function fillCounts(id, counts) {
  const root = document.getElementById(id);
  root.replaceChildren();
  const entries = [
    ["Hit target", counts.hitTarget],
    ["Hit stop", counts.hitStop],
    ["Still open", counts.open],
    ["Unknown", counts.unknown],
    ["Setups followed", counts.total],
  ];
  for (const [label, value] of entries) {
    const row = el("div", { className: "count-row" });
    row.append(el("span", null, label), el("span", null, String(value)));
    root.append(row);
  }
}

function renderOutcomes(rows) {
  fillCounts("counts-skip", countOutcomes(rows, "skip"));
  fillCounts("counts-flagged", countOutcomes(rows, "flagged"));
  const body = document.getElementById("outcomes-body");
  body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement("tr");
    tr.append(
      el("td", { "data-label": "When (Brisbane)" }, `${row.date} ${row.hour}`),
      el("td", { "data-label": "Symbol" }, row.symbol),
      el("td", { "data-label": "Status" }, row.status),
      el("td", { "data-label": "Outcome" }, row.outcome),
      el("td", { "data-label": "Move" }, fmtPct(row.move_pct)),
      el("td", { "data-label": "Best" }, fmtPct(row.best_pct)),
      el("td", { "data-label": "Worst" }, fmtPct(row.worst_pct)),
      el("td", { "data-label": "Days held" }, row.days === null || row.days === undefined ? "—" : String(row.days)),
    );
    body.append(tr);
  }
}

function renderLosses(rows) {
  const list = document.getElementById("pattern-list");
  const body = document.getElementById("losses-body");
  list.replaceChildren();
  body.replaceChildren();
  const counts = new Map();
  for (const row of rows) {
    const key = `${row.pattern} · ${row.source}`;
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  for (const [label, count] of counts) {
    const item = document.createElement("li");
    item.append(el("strong", null, String(count)), document.createTextNode(` ${label}`));
    list.append(item);
  }
  for (const row of rows) {
    const tr = document.createElement("tr");
    tr.append(
      el("td", { "data-label": "When (Brisbane)" }, `${row.date} ${row.hour}`),
      el("td", { "data-label": "Symbol" }, row.symbol),
      el("td", { "data-label": "Pattern" }, row.pattern),
      el("td", { "data-label": "Source" }, row.source),
      el("td", { "data-label": "Move" }, fmtPct(row.move_pct)),
      el("td", { className: "lesson", "data-label": "Lesson" }, row.lesson),
    );
    body.append(tr);
  }
}

async function boot() {
  const status = document.getElementById("load-status");
  showPage(pageFromHash());
  window.addEventListener("hashchange", () => {
    const name = pageFromHash();
    showPage(name);
    // Do not move focus on tab change: Safari draws a focus rectangle around the heading after a tap.
  });
  try {
    const [skips, outcomes, losses] = await Promise.all([
      loadJson("skips.json"),
      loadJson("outcomes.json"),
      loadJson("losses.json"),
    ]);
    renderDecisions(skips);
    renderOutcomes(outcomes);
    renderLosses(losses);
    status.hidden = false;
    status.textContent = `${skips.length} decisions, ${outcomes.length} paper outcomes, ${losses.length} loss records.`;
  } catch (error) {
    status.hidden = false;
    status.textContent = "Published data could not be loaded.";
  }
}

boot();
