// Saved chat histories, organized by category. Click a row to read the transcript.
renderHeader("conversations", "Conversations", "Saved chat history by category");

const CATEGORY_ICON = {
  family: "👪", immigration: "🛂", property: "🏠",
  employment: "💼", general: "💬",
};

let active = ""; // "" = all categories

function transcriptHtml(turns) {
  if (!turns || !turns.length) return '<p class="muted">No messages.</p>';
  return turns.map((t) => `
    <div class="chat-line ${t.role === "user" ? "user" : "bot"}">
      <div class="chat-bubble">${esc(t.text)}</div>
    </div>`).join("");
}

async function toggle(row, sessionId) {
  const open = row.nextElementSibling && row.nextElementSibling.classList.contains("xpand");
  // close any other open panel
  document.querySelectorAll(".xpand").forEach((el) => el.remove());
  if (open) return;
  const panel = document.createElement("div");
  panel.className = "xpand";
  panel.innerHTML = '<p class="muted">Loading transcript…</p>';
  row.after(panel);
  try {
    const d = await api(`/conversations/${encodeURIComponent(sessionId)}`);
    panel.innerHTML = transcriptHtml(d.transcript);
  } catch (e) {
    panel.innerHTML = `<p class="muted" style="color:#b91c1c">Could not load: ${esc(e.message)}</p>`;
  }
}

function convoRow(c) {
  const badges = [`<span class="badge ${c.handed_off ? "high" : "normal"}">${c.handed_off ? "handed off" : "bot"}</span>`];
  return `
    <div class="case" style="margin-bottom:10px">
      <div class="row" data-id="${esc(c.session_id)}" style="cursor:pointer">
        <div>
          <b>${esc(c.name)}</b>
          <span class="muted">${esc(c.phone || "")}</span>
          <div class="muted">"${esc((c.last_message || "").slice(0, 80))}"</div>
        </div>
        <div style="text-align:right">
          <span class="tag">${CATEGORY_ICON[c.category] || "💬"} ${esc(c.category)}</span>
          ${badges.join("")}
          <button class="ghost" data-del="${esc(c.session_id)}" title="Delete conversation">Delete</button>
          <div class="muted">${c.messages} msgs · ${new Date(c.updated_at).toLocaleString()}</div>
        </div>
      </div>
    </div>`;
}

async function remove(sessionId) {
  if (!confirm("Delete this conversation? This can't be undone.")) return;
  try {
    await api(`/conversations/${encodeURIComponent(sessionId)}`, { method: "DELETE" });
    load();
  } catch (e) {
    alert("Could not delete: " + e.message);
  }
}

async function load() {
  let counts, convos;
  try {
    [counts, convos] = await Promise.all([
      api("/categories"),
      api("/conversations" + (active ? "?category=" + encodeURIComponent(active) : "")),
    ]);
  } catch (e) {
    document.getElementById("root").innerHTML =
      `<p class="muted" style="color:#fecaca">Could not load conversations: ${esc(e.message)}</p>`;
    return;
  }
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  const chip = (cat, n, label) =>
    `<button class="cat ${active === cat ? "on" : ""}" data-cat="${esc(cat)}">
       ${cat ? (CATEGORY_ICON[cat] || "💬") + " " : ""}${esc(label)} <b>${n}</b></button>`;
  const chips = [chip("", total, "All")]
    .concat(Object.entries(counts).map(([c, n]) => chip(c, n, c)))
    .join("");

  const list = convos.length
    ? convos.map(convoRow).join("")
    : '<p class="muted" style="color:#cdd6e6">No saved conversations in this category yet.</p>';

  document.getElementById("root").innerHTML = `
    <div class="cats">${chips}</div>
    <div id="list">${list}</div>`;

  document.querySelectorAll(".cat").forEach((b) =>
    b.addEventListener("click", () => { active = b.dataset.cat; load(); }));
  document.querySelectorAll("[data-id]").forEach((r) =>
    r.addEventListener("click", () => toggle(r.closest(".case"), r.dataset.id)));
  document.querySelectorAll("[data-del]").forEach((b) =>
    b.addEventListener("click", (e) => { e.stopPropagation(); remove(b.dataset.del); }));
}

load();
