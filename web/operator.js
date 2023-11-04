// Operator console: shows handed-off cases and lets a human claim them.
async function load() {
  const cases = await (await fetch("/queue")).json();
  const list = document.getElementById("list");
  if (!cases.length) {
    list.innerHTML = '<p class="muted" style="color:#cdd6e6">No handoffs yet. They appear here when the bot escalates a case.</p>';
    return;
  }
  list.innerHTML = cases.map((c) => `
    <div class="case">
      <div class="row">
        <div>
          <b>${esc(c.lead?.name || "Unknown")}</b>
          <span class="muted">${esc(c.lead?.phone || "")}</span>
        </div>
        <div>
          <span class="badge ${c.priority === "high" ? "high" : "claimed"}">${esc(c.priority || "normal")}</span>
          <span class="badge ${c.status}">${esc(c.status)}</span>
        </div>
      </div>
      <div>
        <span class="tag">matter: ${esc(c.matter || "general")}</span>
        <span class="tag">queue: ${esc(c.queue || "")}</span>
      </div>
      <p class="muted">"${esc(c.last_message || "")}"</p>
      <div class="row">
        <span class="muted">${new Date(c.created_at).toLocaleString()}${c.operator ? " · claimed by " + esc(c.operator) : ""}</span>
        ${c.status === "waiting" ? `<button data-id="${esc(c.id)}">Claim</button>` : ""}
      </div>
    </div>`).join("");

  list.querySelectorAll("button[data-id]").forEach((b) =>
    b.addEventListener("click", async () => {
      await fetch(`/queue/${encodeURIComponent(b.dataset.id)}/claim?operator=me`, { method: "POST" });
      load();
    }));
}

function esc(s) { return String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])); }

load();
setInterval(load, 4000);
