# AI-Powered App Generator

A tiny demo that turns a natural-language request into a minimal app scaffold and previews it.

## Run
- Backend: `cd backend && pip install -r requirements.txt && uvicorn main:app --reload`
- Frontend: `cd frontend && npm i && npm run dev`

## Env (optional)
- Copy `backend/.env.example` → `.env`. Set `USE_OPENAI=true` and `OPENAI_API_KEY=...` to use a real model.

## Example Prompt
> Build me a task tracker app with login and a task list.

## Example Output (files)
- `scaffold/index.html` — SPA UI that calls `/api/*`
- `scaffold/backend/app.py` — FastAPI in-memory task API
- `scaffold/README.md` — usage

## Limitations
- Preview is sandboxed and only runs static HTML/JS (no bundling).
- No persistent DB; tasks are in memory.
- Real LLM generation is naive; no guardrails.

## Next Steps
- Package artifacts as a zip and enable download.
- Add job queue + status polling for large generations.
- Add templates for common app types (CRUD, auth stubs, dashboards).
- Add security hardening + content sanitization for previews.