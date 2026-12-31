const PAGES = ["rules", "decisions", "outcomes", "losses", "build"];

function pageFromHash() {
  const hash = (location.hash || "#rules").slice(1);
  return PAGES.includes(hash) ? hash : "rules";
}

function showPage(name) {
  for (const page of PAGES) {
    const section = document.getElementById(`page-${page}`);
    const link = document.querySelector(`.nav a[href="#${page}"]`);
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
  const paths = [`data/${name}`, `../data/${name}`];
  let lastError = null;
  for (const path of paths) {
    try {
      const response = await fetch(path, { cache: "no-store" });
      if (!response.ok) {
        lastError = new Error(`${path} ${response.status}`);
        continue;
      }
      return await response.json();
    } catch (error) {
      lastError = error;
    }
  }
  throw lastError || new Error(`Unable to load ${name}`);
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
      el("td", null, `${row.date} ${row.hour}`),
      el("td", null, row.symbol),
      el("td", null, row.status),
      el("td", null, row.skipped_by),
      el("td", { className: "reason" }, row.reason),
      el("td", { className: gradeClass(row.score) }, gradeLabel(row.score)),
      el("td", null, fmtPct(row.move_24h_pct)),
      el("td", null, fmtPrice(row.price_at_decision)),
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
      el("td", null, `${row.date} ${row.hour}`),
      el("td", null, row.symbol),
      el("td", null, row.status),
      el("td", null, row.outcome),
      el("td", null, fmtPct(row.move_pct)),
      el("td", null, fmtPct(row.best_pct)),
      el("td", null, fmtPct(row.worst_pct)),
      el("td", null, String(row.days)),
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
      el("td", null, `${row.date} ${row.hour}`),
      el("td", null, row.symbol),
      el("td", null, row.pattern),
      el("td", null, row.source),
      el("td", null, fmtPct(row.move_pct)),
      el("td", { className: "lesson" }, row.lesson),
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
    const heading = document.querySelector(`#page-${name} h1`);
    if (heading) heading.focus();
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
