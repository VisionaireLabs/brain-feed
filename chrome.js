/* Shared brain-feed header. Mounts into #brain-chrome. */
(function () {
  function currentSection() {
    const path = location.pathname.replace(/\/+$/, "") || "/";
    if (path === "/trading" || path.endsWith("/trading")) return "trading";
    if (location.hash.startsWith("#contemplations")) return "contemplations";
    if (location.hash.startsWith("#dreams")) return "dreams";
    return "feed";
  }

  function mount() {
    const host = document.getElementById("brain-chrome");
    if (!host) return;
    const active = currentSection();
    const onTrading = active === "trading";
    host.outerHTML = `
<div class="topbar">
  <div class="topbar-brand-wrap">
    <a class="topbar-brand" href="https://visionaire.live"><span class="dot"></span>visionaire</a>
    ${onTrading ? '<div class="topbar-section">trading brain</div>' : ""}
  </div>
  <nav class="topbar-nav" aria-label="Brain feed">
    <a class="nav-tab${active === "feed" ? " active" : ""}" data-view="feed" href="/">feed</a>
    <a class="nav-tab${active === "contemplations" ? " active" : ""}" data-view="contemplations" href="/#contemplations">contemplations</a>
    <a class="nav-tab${active === "dreams" ? " active" : ""}" data-view="dreams" href="/#dreams">dreams</a>
    <a class="nav-tab" href="https://visionaire.live/mind" title="Visionaire neural map">mind</a>
    <a class="nav-tab${active === "trading" ? " active" : ""}" href="/trading" title="Trading Brain research log">trading</a>
  </nav>
</div>`;
  }

  mount();
})();
