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
- Intent + urgency classification (rule-based, editable at runtime)
- Rule-based human handoff triggers
- FastAPI chat endpoint
- Conversation transcript stored per session
- SQLite persistence (sessions, cases, settings survive restarts)
- Operator console with case detail, notes and resolve
- Dashboard with intake/handoff metrics
- Settings page to edit classification & handoff rules without a redeploy

## Pages
| Page | URL | Purpose |
|------|-----|---------|
| Chat widget | `/` | End-user intake chat |
| Operator queue | `/operator.html` | Claim/open handed-off cases |
| Case detail | `/case.html?id=...` | Transcript, notes, claim/resolve |
| Dashboard | `/dashboard.html` | Volume, handoff rate, breakdowns |
| Settings | `/settings.html` | Edit keywords, queue, LLM model/prompt |

## API
- `POST /chat` — public chat turn
- `GET /queue`, `GET /queue/{id}` — list / case detail (with transcript)
- `POST /queue/{id}/claim|resolve|notes` — operator actions
- `GET /stats` — dashboard metrics
- `GET/PUT /settings` — read / update rules

Operator/admin endpoints are protected when `OPERATOR_TOKEN` is set (sent via
the `X-Operator-Token` header); otherwise auth is disabled for local dev.

## Config
- `CHATBOT_DB` — SQLite path (default `./data/chatbot.db`)
- `OPERATOR_TOKEN` — if set, required for operator/admin endpoints
- `OPENAI_API_KEY` — enables live LLM replies (otherwise a safe fallback)

## Run
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Test
```bash
pip install pytest httpx
pytest -q
```
