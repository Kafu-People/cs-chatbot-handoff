# chatbot-handoff

An AI intake chatbot that collects a user's details, classifies the request,
answers routine questions, and **hands off urgent / high-value / payment /
contract** matters to a human operator.

Designed for legal-service screening: the bot screens, humans handle anything
sensitive.

## Flow
```
user message -> collect fields -> classify intent + urgency
             -> answer FAQ  OR  hand off to human queue
```

## Features
- Slot-filling intake (name, phone, matter type)
- Intent + urgency classification (LLM with rule-based fallback)
- Rule-based human handoff triggers
- FastAPI chat endpoint
- Conversation transcript stored per session

## Run
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
