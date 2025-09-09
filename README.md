# AI App Generator — Simple

Vanilla HTML/JS frontend + Flask backend. The backend has a mocked "GenAI" that returns tiny scaffolds.

## How to run
1) Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py  # serves http://127.0.0.1:8000
```
2) Frontend
- Open `frontend/index.html` directly in your browser **or** use any static server.

> The generated HTML calls `/api/*` on `127.0.0.1:8000`, so keep the backend running.

## Example input / output
**Input prompt:**
```
Build me a task tracker app with login and a task list.
```
**API output (truncated):**
```json
{
  "app_name": "demo-app",
  "files": [
    {"path": "scaffold/index.html", "language": "html", "content": "<!doctype html>..."}
  ]
}
```
The UI lists returned files. If you click `scaffold/index.html`, it renders in a sandboxed iframe. The page then calls the demo API:
- `GET /api/tasks` — list tasks
- `POST /api/tasks` — add task
- `PATCH /api/tasks/<id>` — toggle done

## Limitations
- Mocked intelligence (no real LLM). No persistence.
- Minimal error handling and security; preview is sandboxed but not bulletproof.

## Next steps (if more time)
- Add real LLM generation behind an env flag.
- Return a zip download of the scaffold.
- Templates for common app types (CRUD, dashboard, auth stub).
- Add rate limiting and request logging.
