// Shared helpers for the operator/admin pages: nav, auth-aware fetch, escaping.

// Operator token (only needed when the server has OPERATOR_TOKEN set).
function opToken() {
  return localStorage.getItem("opToken") || "";
}
function setOpToken(t) {
  if (t) localStorage.setItem("opToken", t);
  else localStorage.removeItem("opToken");
}

async function api(path, opts = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
  const t = opToken();
  if (t) headers["X-Operator-Token"] = t;
  const res = await fetch(path, Object.assign({}, opts, { headers }));
  if (res.status === 401) {
    const t2 = prompt("Operator token required:");
    if (t2) {
      setOpToken(t2);
      return api(path, opts); // retry once with the new token
    }
    throw new Error("unauthorized");
  }
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.status === 204 ? null : res.json();
}

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"]/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

// Render the shared header + nav into the page. `active` is the current page id.
function renderHeader(active, title, subtitle) {
  const pages = [
    ["home", "Home", "home.html"],
    ["queue", "Queue", "operator.html"],
    ["conversations", "Conversations", "conversations.html"],
    ["dashboard", "Dashboard", "dashboard.html"],
    ["settings", "Settings", "settings.html"],
    ["chat", "Chat", "index.html"],
  ];
  const nav = pages
    .map(([id, label, href]) =>
      `<a href="${href}" class="${id === active ? "active" : ""}">${label}</a>`)
    .join("");
  document.body.insertAdjacentHTML("afterbegin", `
    <header>
      <div class="logo">⚖️</div>
      <div><strong>${esc(title)}</strong><div class="muted">${esc(subtitle || "")}</div></div>
      <nav>${nav}</nav>
    </header>`);
}
