from pydantic import BaseModel
from typing import Optional


class ChatTurn(BaseModel):
    session_id: str
    message: str


class Lead(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    matter_type: Optional[str] = None


class BotReply(BaseModel):
    reply: str
    handoff: bool = False
    queue: Optional[str] = None
    collected: Lead = Lead()


class NoteRequest(BaseModel):
    text: str
    author: str = "operator"


class ResolveRequest(BaseModel):
    operator: Optional[str] = None
