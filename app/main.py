import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from .schemas import ChatTurn, BotReply
from . import store, intake, queue
from .classifier import classify
from .handoff import needs_handoff, handoff_payload
from .llm import generate

app = FastAPI(title="chatbot-handoff")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.post("/chat", response_model=BotReply)
def chat(turn: ChatTurn) -> BotReply:
    state = store.get(turn.session_id)
    lead = state["lead"]
    state["transcript"].append({"role": "user", "text": turn.message})

    slot = intake.next_slot(lead)
    if slot:
        lead = intake.fill(lead, slot, turn.message)
        state["lead"] = lead
        nxt = intake.next_slot(lead)
        if nxt:
            store.save(turn.session_id, state)
            return BotReply(reply=intake.PROMPTS[nxt], collected=lead)

    signals = classify(f"{lead.matter_type} {turn.message}")
    if needs_handoff(signals, lead):
        payload = handoff_payload(lead, signals)
        # Push the case onto the operator queue (once per session).
        if not state.get("handed_off"):
            queue.add({
                "session_id": turn.session_id,
                "lead": lead.model_dump(),
                "matter": payload["matter"],
                "priority": payload["priority"],
                "queue": payload["queue"],
                "last_message": turn.message,
            })
            state["handed_off"] = True
        store.save(turn.session_id, state)
        return BotReply(reply="Connecting you with a specialist now - they'll call you shortly.",
                        handoff=True, queue=payload["queue"], collected=lead)

    answer = generate(turn.message, fallback="Thanks - a member of our team will review and reply soon.")
    store.save(turn.session_id, state)
    return BotReply(reply=answer, collected=lead)


@app.get("/queue")
def queue_list():
    return queue.all_cases()


@app.post("/queue/{case_id}/claim")
def queue_claim(case_id: str, operator: str = "operator"):
    c = queue.claim(case_id, operator)
    if not c:
        return {"ok": False, "reason": "not found or already claimed"}
    return {"ok": True, "case": c}


@app.get("/health")
def health():
    return {"ok": True}


# Serve the chat widget at the root (operator console at /operator.html).
# API routes above are registered first, so they always take priority.
_web = os.path.join(os.path.dirname(__file__), "..", "web")
app.mount("/", StaticFiles(directory=_web, html=True), name="web")
