# AI App Generator — Simple Edition (Design Doc)

**Goal**: Convert a plain‑English prompt into a tiny app scaffold and preview it in the browser. Keep stack *very* simple.

## Architecture (Simple)
```
User (Browser)
  └── Vanilla HTML + JS
       └── POST /generate { prompt }
            └── Flask API (Python)
                 └── mock_genai(prompt)  # returns JSON files

Flow: user → API → mock GenAI → files JSON → browser preview
```

## Components & Choices
- **Frontend**: Single `index.html`. Textarea + “Generate” button + file list + code/preview pane. No frameworks.
- **Backend**: Flask with one route `POST /generate` and demo REST endpoints `/api/tasks*`. CORS enabled for local dev.
- **AI Layer**: Mock function `mock_scaffold()` that inspects keywords (task/notes) and returns a tiny scaffold (<=2 files).
- **Persistence**: None. In‑memory demo only.
- **Preview**: If an HTML file is returned, render via sandboxed iframe using a Blob URL; always show code.

## Prompt Design
- Deterministic mock: keywords (e.g., “task”) map to a task tracker scaffold.
- Future (optional LLM):
  - System: “Return <=3 files as JSON files[{path,language,content}]. Prefer single HTML + small JS + one backend route.”
  - User: “Create a task tracker with login stub and a list UI.”

## Trade‑offs
- **Pros**: No build tools, easy to read, works offline, minimal dependencies.
- **Cons**: Not scalable, no database, limited security & preview sandboxing.
- **Scale Later**: add zip packaging, queue/worker for long generations, swap mock→LLM behind env flag.

## Example Prompts
- “Build me a task tracker app with login and a task list.”
- “Create a simple notes app with add‑only notes.”
- “Make a contact list with add and toggle favorite.”

## When to Stop (MVP Criteria)
- Backend returns JSON file list deterministically.
- Frontend displays files, allows selecting one, previews HTML, shows code.
- Demo API endpoints for the task app behave correctly (GET/POST/PATCH).
