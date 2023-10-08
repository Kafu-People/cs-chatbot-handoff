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
