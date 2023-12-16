// Settings page: edit the live classification / handoff rules + AI provider.
renderHeader("settings", "Settings", "Classification & handoff rules");

const splitList = (s) => s.split(",").map((x) => x.trim()).filter(Boolean);
const joinList = (a) => (a || []).join(", ");

// matters dict <-> "name: kw1, kw2" lines
function mattersToText(m) {
  return Object.entries(m || {}).map(([k, v]) => `${k}: ${joinList(v)}`).join("\n");
}
function textToMatters(t) {
  const out = {};
  t.split("\n").forEach((line) => {
    const i = line.indexOf(":");
    if (i === -1) return;
    const name = line.slice(0, i).trim();
    if (name) out[name] = splitList(line.slice(i + 1));
  });
  return out;
}

let current = {}; // last loaded settings (for provider model suggestions etc.)
// Whether the API-key input is being shown (no key yet, or "Change" clicked).
let editingKey = false;

function modelOptions(provider) {
  const models = (current.provider_models && current.provider_models[provider]) || [];
  return models.map((m) => `<option value="${esc(m)}"></option>`).join("");
}

function render(s) {
  current = s;
  const provider = s.llm_provider || "openai";
  document.getElementById("root").innerHTML = `
    <div class="card">
      <label>Urgent keywords</label>
      <input type="text" id="urgent" value="${esc(joinList(s.urgent_keywords))}" />
      <div class="hint">Comma-separated. A message matching any of these is escalated as high priority.</div>

      <label>High-value keywords</label>
      <input type="text" id="highValue" value="${esc(joinList(s.high_value_keywords))}" />
      <div class="hint">Comma-separated. Payment / contract / signature triggers a handoff.</div>

      <label>Matters (one per line — <code>name: kw1, kw2</code>)</label>
      <textarea id="matters" rows="6">${esc(mattersToText(s.matters))}</textarea>

      <label>Handoff queue</label>
      <input type="text" id="queue" value="${esc(s.handoff_queue)}" />

      <label class="toggle" style="margin-top:16px">
        <input type="checkbox" id="escalate" ${s.escalate_on_phone ? "checked" : ""} />
        Escalate any real matter once a phone number is collected
      </label>
    </div>

    <div class="card">
      <b>AI assistant</b>
      <div class="hint" style="margin-top:4px">
        When a key is set the chat replies with the AI; otherwise it sends the fallback reply below.
      </div>

      <label>Key type (provider)</label>
      <select id="provider">
        <option value="openai" ${provider === "openai" ? "selected" : ""}>OpenAI</option>
        <option value="anthropic" ${provider === "anthropic" ? "selected" : ""}>Anthropic (Claude)</option>
      </select>

      <label>Model</label>
      <input type="text" id="model" list="modelList" value="${esc(s.llm_model)}" />
      <datalist id="modelList">${modelOptions(provider)}</datalist>

      <label>API key
        <span class="muted" style="font-weight:400">
          ${s.llm_api_key_set ? `— set (${esc(s.llm_api_key_hint)})` : "— not set"}
        </span>
      </label>
      <div id="keyRow"></div>

      <label>LLM system prompt</label>
      <textarea id="prompt" rows="2">${esc(s.llm_system_prompt)}</textarea>

      <label>Fallback reply (used when the AI is unavailable)</label>
      <textarea id="fallback" rows="2">${esc(s.fallback_reply)}</textarea>
    </div>

    <div class="card">
      <div class="row">
        <span class="muted" id="msg"></span>
        <button id="save">Save changes</button>
      </div>
    </div>`;

  renderKeyRow();
  document.getElementById("save").addEventListener("click", save);
  document.getElementById("provider").addEventListener("change", onProviderChange);
}

function renderKeyRow() {
  const row = document.getElementById("keyRow");
  if (current.llm_api_key_set && !editingKey) {
    // Key already saved — offer Change / Remove instead of showing a field.
    row.innerHTML = `
      <button type="button" class="ghost" id="changeKey">Change key</button>
      <button type="button" class="ghost" id="removeKey">Remove key</button>`;
    document.getElementById("changeKey").addEventListener("click", () => {
      editingKey = true;
      renderKeyRow();
    });
    document.getElementById("removeKey").addEventListener("click", removeKey);
  } else {
    row.innerHTML = `
      <input type="password" id="apiKey" autocomplete="off"
             placeholder="${current.llm_api_key_set ? "enter a new key" : "paste your API key"}" />
      ${current.llm_api_key_set
        ? `<div class="hint"><a class="link" href="#" id="cancelKey">cancel</a> — leave blank to keep the current key</div>`
        : ""}`;
    const cancel = document.getElementById("cancelKey");
    if (cancel) cancel.addEventListener("click", (e) => {
      e.preventDefault();
      editingKey = false;
      renderKeyRow();
    });
  }
}

function onProviderChange() {
  const provider = document.getElementById("provider").value;
  // Refresh model suggestions and default the model to this provider's first.
  document.getElementById("modelList").innerHTML = modelOptions(provider);
  const models = (current.provider_models && current.provider_models[provider]) || [];
  if (models.length) document.getElementById("model").value = models[0];
}

async function removeKey() {
  if (!confirm("Remove the saved API key? The chat will use the fallback reply until a new key is set.")) return;
  try {
    render(await api("/settings", { method: "PUT", body: JSON.stringify({ llm_api_key: "" }) }));
    document.getElementById("msg").textContent = "API key removed ✓";
  } catch (e) {
    document.getElementById("msg").textContent = "Remove failed: " + e.message;
  }
}

async function save() {
  const body = {
    urgent_keywords: splitList(document.getElementById("urgent").value),
    high_value_keywords: splitList(document.getElementById("highValue").value),
    matters: textToMatters(document.getElementById("matters").value),
    handoff_queue: document.getElementById("queue").value.trim(),
    escalate_on_phone: document.getElementById("escalate").checked,
    llm_provider: document.getElementById("provider").value,
    llm_model: document.getElementById("model").value.trim(),
    llm_system_prompt: document.getElementById("prompt").value.trim(),
    fallback_reply: document.getElementById("fallback").value.trim(),
  };
  // Only send the key when the field is shown and the operator typed one.
  const keyInput = document.getElementById("apiKey");
  if (keyInput && keyInput.value.trim()) body.llm_api_key = keyInput.value.trim();

  const msg = document.getElementById("msg");
  try {
    editingKey = false;
    render(await api("/settings", { method: "PUT", body: JSON.stringify(body) }));
    document.getElementById("msg").textContent = "Saved ✓";
  } catch (e) {
    msg.textContent = "Save failed: " + e.message;
  }
}

(async () => {
  try {
    render(await api("/settings"));
  } catch (e) {
    document.getElementById("root").innerHTML =
      `<p class="muted" style="color:#fecaca">Could not load settings: ${esc(e.message)}</p>`;
  }
})();
