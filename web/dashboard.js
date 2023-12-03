// Dashboard: high-level intake + handoff metrics from GET /stats.
renderHeader("dashboard", "Dashboard", "Intake & handoff metrics");

function bars(title, obj) {
  const entries = Object.entries(obj || {});
  const max = Math.max(1, ...entries.map(([, n]) => n));
  if (!entries.length) return "";
  const rows = entries
    .sort((a, b) => b[1] - a[1])
    .map(([k, n]) => `
      <div class="bar-row">
        <span class="muted">${esc(k)}</span>
        <span class="bar track"><span class="bar" style="display:block;width:${(n / max) * 100}%"></span></span>
        <b>${n}</b>
      </div>`).join("");
  return `<div class="card"><b>${esc(title)}</b><div class="bars" style="margin-top:12px">${rows}</div></div>`;
}

async function load() {
  let s;
  try {
    s = await api("/stats");
  } catch (e) {
    document.getElementById("root").innerHTML =
      `<p class="muted" style="color:#fecaca">Could not load stats: ${esc(e.message)}</p>`;
    return;
  }
  const waiting = s.by_status?.waiting || 0;
  const claimed = s.by_status?.claimed || 0;
  const resolved = s.by_status?.resolved || 0;
  document.getElementById("root").innerHTML = `
    <div class="card">
      <div class="stats">
        <div class="stat"><div class="n">${s.sessions}</div><div class="l">Sessions</div></div>
        <div class="stat"><div class="n">${s.total}</div><div class="l">Handoffs</div></div>
        <div class="stat"><div class="n">${Math.round((s.handoff_rate || 0) * 100)}%</div><div class="l">Handoff rate</div></div>
        <div class="stat"><div class="n">${waiting}</div><div class="l">Waiting</div></div>
        <div class="stat"><div class="n">${claimed}</div><div class="l">Claimed</div></div>
        <div class="stat"><div class="n">${resolved}</div><div class="l">Resolved</div></div>
      </div>
    </div>
    ${bars("By matter", s.by_matter)}
    ${bars("By priority", s.by_priority)}
  `;
}

load();
setInterval(load, 5000);
