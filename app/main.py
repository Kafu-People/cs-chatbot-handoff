import os
from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from .schemas import ChatTurn, BotReply, NoteRequest, ResolveRequest
from . import store, intake, queue
from .classifier import classify
from .handoff import needs_handoff, handoff_payload
from .llm import generate
from .settings import SettingsPatch, get_settings, update_settings, public_view
from .auth import require_operator

app = FastAPI(title="chatbot-handoff")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.post("/chat", response_model=BotReply)
def chat(turn: ChatTurn) -> BotReply:
    state = store.get(turn.session_id)
    lead = state["lead"]
    state["transcript"].append({"role": "user", "text": turn.message})

    def reply(text: str, **kw) -> BotReply:
        state["transcript"].append({"role": "bot", "text": text})
        store.save(turn.session_id, state)
        return BotReply(reply=text, collected=state["lead"], **kw)

    slot = intake.next_slot(lead)
    if slot:
        lead = intake.fill(lead, slot, turn.message)
        state["lead"] = lead
        nxt = intake.next_slot(lead)
        if nxt:
            return reply(intake.PROMPTS[nxt])

    settings = get_settings()
    signals = classify(f"{lead.matter_type} {turn.message}", settings)
    # Tag the saved conversation with its category; keep the first real (non-general) matter.
    matter = signals.get("matter")
    if matter and matter != "general":
        state["category"] = matter
    elif not state.get("category"):
        state["category"] = "general"
    if needs_handoff(signals, lead, settings):
        payload = handoff_payload(lead, signals, settings)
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
        return reply("Connecting you with a specialist now - they'll call you shortly.",
                     handoff=True, queue=payload["queue"])

    answer = generate(turn.message, fallback=settings.fallback_reply, settings=settings)
    return reply(answer)


# ---- Operator queue (protected) -------------------------------------------

@app.get("/queue", dependencies=[Depends(require_operator)])
def queue_list():
    return queue.all_cases()


@app.get("/queue/{case_id}", dependencies=[Depends(require_operator)])
def queue_detail(case_id: str):
    case = queue.get(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="case not found")
    # Attach the live conversation transcript for the operator.
    case["transcript"] = store.transcript(case["session_id"]) if case.get("session_id") else []
    return case


@app.post("/queue/{case_id}/claim", dependencies=[Depends(require_operator)])
def queue_claim(case_id: str, operator: str = "operator"):
    c = queue.claim(case_id, operator)
    if not c:
        return {"ok": False, "reason": "not found or already claimed"}
    return {"ok": True, "case": c}


@app.post("/queue/{case_id}/resolve", dependencies=[Depends(require_operator)])
def queue_resolve(case_id: str, body: ResolveRequest = ResolveRequest()):
    c = queue.resolve(case_id, body.operator)
    if not c:
        return {"ok": False, "reason": "not found or already resolved"}
    return {"ok": True, "case": c}


@app.post("/queue/{case_id}/notes", dependencies=[Depends(require_operator)])
def queue_add_note(case_id: str, body: NoteRequest):
    c = queue.add_note(case_id, body.author, body.text)
    if not c:
        raise HTTPException(status_code=404, detail="case not found")
    return {"ok": True, "case": c}


# ---- Saved chat histories, by category (protected) ------------------------

@app.get("/categories", dependencies=[Depends(require_operator)])
def categories():
    return store.category_counts()


@app.get("/conversations", dependencies=[Depends(require_operator)])
def conversations(category: str | None = None):
    return store.list_conversations(category)


@app.get("/conversations/{session_id}", dependencies=[Depends(require_operator)])
def conversation_detail(session_id: str):
    state = store.get(session_id)
    if not state["transcript"]:
        raise HTTPException(status_code=404, detail="conversation not found")
    return {
        "session_id": session_id,
        "category": state["category"] or "general",
        "lead": state["lead"].model_dump(),
        "handed_off": state["handed_off"],
        "transcript": state["transcript"],
    }


@app.delete("/conversations/{session_id}", dependencies=[Depends(require_operator)])
def conversation_delete(session_id: str):
    if not store.delete(session_id):
        raise HTTPException(status_code=404, detail="conversation not found")
    return {"ok": True}


# ---- Dashboard + settings (protected) -------------------------------------

@app.get("/stats", dependencies=[Depends(require_operator)])
def stats():
    s = queue.stats()
    sessions = store.count()
    s["sessions"] = sessions
    s["handoff_rate"] = round(s["total"] / sessions, 3) if sessions else 0.0
    return s


@app.get("/settings", dependencies=[Depends(require_operator)])
def settings_get():
    return public_view(get_settings())


@app.put("/settings", dependencies=[Depends(require_operator)])
def settings_put(patch: SettingsPatch):
    return public_view(update_settings(patch))


@app.get("/health")
def health():
    return {"ok": True}


# Serve the chat widget at the root (operator console at /operator.html).
# API routes above are registered first, so they always take priority.
_web = os.path.join(os.path.dirname(__file__), "..", "web")
app.mount("/", StaticFiles(directory=_web, html=True), name="web")
