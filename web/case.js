// Case detail: full transcript, notes, and claim/resolve actions.
renderHeader("queue", "Case detail", "Transcript · notes · actions");

const caseId = new URLSearchParams(location.search).get("id");

function transcriptHtml(turns) {
  if (!turns || !turns.length) return '<p class="muted">No transcript.</p>';
  return turns.map((t) => `
    <div class="chat-line ${t.role === "user" ? "user" : "bot"}">
      <div class="chat-bubble">${esc(t.text)}</div>
    </div>`).join("");
}

function notesHtml(notes) {
  if (!notes || !notes.length) return '<p class="muted">No notes yet.</p>';
  return notes.map((n) => `
    <div style="margin:8px 0">
      <div>${esc(n.text)}</div>
      <div class="muted">${esc(n.author)} · ${new Date(n.at).toLocaleString()}</div>
    </div>`).join("");
}

function render(c) {
  const actions = [];
  if (c.status === "waiting") actions.push(`<button data-act="claim">Claim</button>`);
  if (c.status !== "resolved") actions.push(`<button data-act="resolve">Mark resolved</button>`);

  document.getElementById("root").innerHTML = `
    <p><a class="link" href="operator.html">← Back to queue</a></p>
    <div class="card">
      <div class="row">
        <div><b>${esc(c.lead?.name || "Unknown")}</b> <span class="muted">${esc(c.lead?.phone || "")}</span></div>
        <div>
          <span class="badge ${c.priority === "high" ? "high" : "normal"}">${esc(c.priority || "normal")}</span>
          <span class="badge ${esc(c.status)}">${esc(c.status)}</span>
        </div>
      </div>
      <div>
        <span class="tag">matter: ${esc(c.matter || "general")}</span>
        <span class="tag">queue: ${esc(c.queue || "")}</span>
        <span class="tag">id: ${esc(c.id)}</span>
      </div>
      <p class="muted">Created ${new Date(c.created_at).toLocaleString()}${c.operator ? " · " + esc(c.operator) : ""}</p>
      <div class="row">${actions.join(" ") || '<span class="muted">No actions available.</span>'}</div>
    </div>

    <div class="card">
      <b>Transcript</b>
      <div style="margin-top:10px">${transcriptHtml(c.transcript)}</div>
    </div>

    <div class="card">
      <b>Operator notes</b>
      <div style="margin-top:8px">${notesHtml(c.notes)}</div>
      <label>Add a note</label>
      <textarea id="note" placeholder="Internal note…"></textarea>
      <div class="row" style="margin-top:10px">
        <span class="muted" id="msg"></span>
        <button data-act="note">Add note</button>
      </div>
    </div>`;

  document.querySelectorAll("[data-act]").forEach((b) =>
    b.addEventListener("click", () => act(b.dataset.act)));
}

async function act(kind) {
  try {
    if (kind === "claim") {
      await api(`/queue/${encodeURIComponent(caseId)}/claim?operator=me`, { method: "POST" });
    } else if (kind === "resolve") {
      await api(`/queue/${encodeURIComponent(caseId)}/resolve`, {
        method: "POST", body: JSON.stringify({ operator: "me" }),
      });
    } else if (kind === "note") {
      const text = document.getElementById("note").value.trim();
      if (!text) return;
      await api(`/queue/${encodeURIComponent(caseId)}/notes`, {
        method: "POST", body: JSON.stringify({ text, author: "me" }),
      });
    }
    load();
  } catch (e) {
    const m = document.getElementById("msg");
    if (m) m.textContent = "Action failed: " + e.message;
  }
}

async function load() {
  if (!caseId) {
    document.getElementById("root").innerHTML = '<p class="muted" style="color:#fecaca">No case id.</p>';
    return;
  }
  try {
    render(await api(`/queue/${encodeURIComponent(caseId)}`));
  } catch (e) {
    document.getElementById("root").innerHTML =
      `<p class="muted" style="color:#fecaca">Could not load case: ${esc(e.message)}</p>`;
  }
}

load();
