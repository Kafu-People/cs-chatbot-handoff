// Front-end for the intake chatbot. Talks to POST /chat.
const sessionId = "web-" + Math.random().toString(36).slice(2, 10);
const log = document.getElementById("log");
const handoff = document.getElementById("handoff");

function bubble(text, who) {
  const el = document.createElement("div");
  el.className = `bubble ${who}`;
  el.textContent = text;
  log.appendChild(el);
  log.scrollTop = log.scrollHeight;
}

async function send(message) {
  bubble(message, "user");
  const res = await fetch("/chat", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  const data = await res.json();
  bubble(data.reply, "bot");
  if (data.handoff) {
    handoff.hidden = false;
    document.getElementById("status").textContent = "with an agent";
  }
}

document.getElementById("composer").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = document.getElementById("msg");
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  send(text);
});

// greet on load
bubble("Hello, I'm an attorney with the firm. I can answer your legal questions — to start, may I have your full name?", "bot");
