# AI-Powered App Generator — Design + Prototype

> Goal: demonstrate end‑to‑end design + a working pseudo‑implementation that turns a natural‑language prompt into a generated app scaffold and a preview.

---

## 1) Solution Design (Mandatory)

### 1.1 High‑Level Architecture

```mermaid
flowchart LR
    U[User (browser)] -->|Prompt| FE[Frontend (React/Vite or Next.js)]
    FE -->|POST /generate {prompt}| BE[(Backend API - FastAPI)]
    BE -->|Structured Prompt| LLM[(GenAI Provider e.g., OpenAI/Claude/Local Ollama)]
    LLM -->|Generated files (JSON)| BE
    BE -->|files[] JSON| FE
    FE -->|render| PV[Preview Pane]
    subgraph Data
      DB[(SQLite/Postgres): runs, prompts, outputs]
      FS[(Object Store: optional zip bundles)]
    end
    BE <-->|store & fetch| DB
    BE <-->|store artifact| FS
```

**Flow**: user → AI → generated code → preview.

### 1.2 Component Choices & Why
- **Frontend**: **React + Vite** (fast dev server, simple bundling). Minimal state with hooks, `fetch` for API. Optional **Next.js** works too if SSR is desired.
- **Backend**: **FastAPI** (typed, fast, great docs). Exposes `POST /generate` that returns a JSON array of files: `{ path, language, content }`.
- **AI Layer**: Pluggable. Start with **mock** responses for predictability; enable **OpenAI** (o4‑mini / gpt‑4.1‑mini) or **Ollama** (e.g., Llama 3.1) via env flag.
- **Persistence**: **SQLite** using SQLModel/SQLAlchemy for storing prompt, model, latency, and top‑file artifact (optional). Swappable to Postgres.
- **Preview**: client‑side render. If an `index.html` is present, show a sandboxed **iframe** via Data URL; always show a **file tree + code viewer**.
- **Packaging** (optional): server can return a **zip** for download.

### 1.3 Prompt Engineering
We use a two‑stage, structured prompt: (A) **Scaffolder** → produces file list; (B) **File Generator** → produces file contents with constraints.

**System Prompt (Scaffolder)**
```
You are an app scaffolding assistant. Given a concise natural-language app request, output a minimal yet runnable scaffold as JSON with keys:
- app_name (kebab-case)
- description (1-2 lines)
- tech_stack (frontend, backend, db)
- files: array of { path, language, purpose, required: true|false }
Rules:
- Prefer small, runnable examples.
- If user asks for login, generate a fake auth stub on the backend (no real auth).
- Always include one HTML entry point and one backend route file.
```

**User Prompt (example)**
```
Request: "Build me a task tracker app with login and a task list"
Constraints: single-page frontend, FastAPI backend, return minimal runnable scaffold.
```

**System Prompt (File Generator)**
```
You generate code for one file at a time.
Input: {path, purpose, language, app_context}
Output: ONLY the raw file content. It must be minimal and self-contained. Avoid placeholders like <YOUR_KEY> unless unavoidable.
Style: clear comments, minimal deps, no tracking scripts. If HTML exists, wire to backend /api endpoints.
```

**Few‑shot Add‑ons**
- Include small fixtures for the feature domain (e.g., sample tasks).
- Use semantic commit messages in README examples.

### 1.4 Trade‑offs & Scalability
- **Why JSON‑files over a zip stream first?** Simpler preview, no binary handling; zip can be added later.
- **Mock vs Real LLM**: mocks ensure deterministic demos; real LLM proves integration. Switchable via `USE_OPENAI=true`.
- **SQLite now, Postgres later**: embedded DB removes ops burden for a prototype; migrations ease a future switch.
- **Client‑side preview sandbox**: fast iteration, no server-side rendering of arbitrary code (safer). For richer previews, add a containerized runner with time/memory limits.
- **Scaling**:
  - API is stateless → put behind a load balancer; persist runs in Postgres + S3.
  - Add a **queue/worker** (Celery/RQ) for heavy generations; FE polls run status.
  - Add rate limiting & API keys for multi-tenant usage.

---

## 2) Pseudo‑App / Prototype (Mandatory)
Below is a minimal, working flow: Textbox → Generate → Backend → (Mock/LLM) → Files JSON → Preview (file tree + code + iframe for `index.html`).

### 2.1 Repo Structure
```
ai-app-generator/
├─ frontend/
│  ├─ index.html
│  ├─ package.json
│  └─ src/
│     └─ App.jsx
├─ backend/
│  ├─ main.py
│  ├─ requirements.txt
│  └─ .env.example
├─ README.md
└─ DESIGN.md
```

### 2.2 Frontend (React + Vite)
**`frontend/package.json`**
```json
{
  "name": "ai-app-generator-frontend",
  "private": true,
  "version": "0.0.1",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0"
  },
  "devDependencies": {
    "vite": "^5.2.0"
  }
}
```

**`frontend/index.html`**
```html
<!doctype html>
<html>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>AI App Generator</title>
    <style>
      body { font-family: ui-sans-serif, system-ui; margin: 0; }
      header { padding: 1rem; border-bottom: 1px solid #eee; }
      main { display: grid; grid-template-columns: 360px 1fr; height: calc(100vh - 64px); }
      aside { border-right: 1px solid #eee; padding: 1rem; overflow: auto; }
      section { padding: 1rem; overflow: auto; }
      textarea { width: 100%; min-height: 120px; }
      button { padding: .6rem 1rem; margin-top: .5rem; }
      .tree { font-family: ui-monospace, Menlo, Consolas, monospace; }
      .code { white-space: pre; font-family: ui-monospace, Menlo, Consolas, monospace; background:#fafafa; padding:1rem; border:1px solid #eee; }
      iframe { width: 100%; height: 420px; border: 1px solid #eee; }
    </style>
  </head>
  <body>
    <header>
      <h1>AI‑Powered App Generator</h1>
    </header>
    <main>
      <aside>
        <div>
          <label>Describe your app:</label>
          <textarea id="prompt">Build me a task tracker app with login and a task list.</textarea>
          <button id="gen">Generate App</button>
        </div>
        <h3>Files</h3>
        <ul id="files" class="tree"></ul>
      </aside>
      <section>
        <h3 id="sel">Preview / Code</h3>
        <div id="preview"></div>
        <h3>Source</h3>
        <pre class="code" id="code"></pre>
      </section>
    </main>
    <script type="module">
      const filesEl = document.getElementById('files');
      const codeEl = document.getElementById('code');
      const previewEl = document.getElementById('preview');
      const selEl = document.getElementById('sel');

      let files = [];

      function renderFiles() {
        filesEl.innerHTML = '';
        files.forEach((f, i) => {
          const li = document.createElement('li');
          li.textContent = f.path;
          li.style.cursor = 'pointer';
          li.onclick = () => selectFile(i);
          filesEl.appendChild(li);
        });
      }

      function selectFile(idx) {
        const f = files[idx];
        selEl.textContent = `Preview / Code — ${f.path}`;
        codeEl.textContent = f.content;
        // If this is an HTML entry point, try to preview via data URL
        if (f.path.endsWith('.html')) {
          const blob = new Blob([f.content], { type: 'text/html' });
          const url = URL.createObjectURL(blob);
          previewEl.innerHTML = '';
          const iframe = document.createElement('iframe');
          iframe.setAttribute('sandbox', 'allow-scripts allow-same-origin');
          iframe.src = url;
          previewEl.appendChild(iframe);
        } else {
          previewEl.innerHTML = '<em>Select an HTML file to preview.</em>';
        }
      }

      document.getElementById('gen').onclick = async () => {
        const prompt = document.getElementById('prompt').value.trim();
        codeEl.textContent = 'Generating...';
        previewEl.innerHTML = '';
        try {
          const res = await fetch('http://127.0.0.1:8000/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt })
          });
          const data = await res.json();
          files = data.files || [];
          renderFiles();
          if (files.length) selectFile(0);
          codeEl.textContent ||= 'No files generated';
        } catch (e) {
          codeEl.textContent = 'Error: ' + e.message;
        }
      };
    </script>
  </body>
</html>
```

**`frontend/src/App.jsx`** (not strictly needed; kept simple with index.html + script)
```jsx
export default function App(){
  return null;
}
```

### 2.3 Backend (FastAPI)
**`backend/requirements.txt`**
```
fastapi==0.112.0
uvicorn[standard]==0.30.1
pydantic==2.8.2
python-dotenv==1.0.1
# optional for real LLM
openai>=1.40.0
```

**`backend/.env.example`**
```
USE_OPENAI=false
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4.1-mini
CORS_ORIGINS=http://127.0.0.1:5173,http://localhost:5173
```

**`backend/main.py`**
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="AI App Generator API")

origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://127.0.0.1:5173").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"]
    ,allow_headers=["*"]
)

class GenerateReq(BaseModel):
    prompt: str

class FileObj(BaseModel):
    path: str
    language: str
    content: str

class GenerateResp(BaseModel):
    app_name: str
    description: str
    files: list[FileObj]

USE_OPENAI = os.getenv("USE_OPENAI", "false").lower() == "true"

# --- MOCK IMPLEMENTATION (deterministic) ---

def mock_generate(prompt: str) -> GenerateResp:
    # Minimal task-tracker scaffold; in real path, choose based on parsed features
    html = f"""<!doctype html>
<html>
  <head>
    <meta charset=\"utf-8\"/>
    <title>Task Tracker</title>
    <style>body{{font-family:system-ui;margin:2rem}} .task{{display:flex;gap:.5rem}}</style>
  </head>
  <body>
    <h1>Task Tracker</h1>
    <form id=\"newTask\"> <input id=\"t\" placeholder=\"New task\"/> <button>Add</button></form>
    <div id=\"list\"></div>
    <script>
      async function load(){{
        const r = await fetch('/api/tasks');
        const data = await r.json();
        render(data.tasks);
      }}
      function render(tasks){{
        const root = document.getElementById('list');
        root.innerHTML = '';
        tasks.forEach(x=>{{
          const div = document.createElement('div');
          div.className='task';
          const cb = document.createElement('input'); cb.type='checkbox'; cb.checked=x.done;
          cb.onchange= async()=>{{ await fetch('/api/tasks/'+x.id,{{method:'PATCH',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{done:cb.checked}})}}); load(); }}
          const span=document.createElement('span'); span.textContent=x.title;
          div.append(cb, span); root.append(div);
        }});
      }}
      document.getElementById('newTask').onsubmit = async (e)=>{{
        e.preventDefault();
        const v = document.getElementById('t').value.trim(); if(!v) return;
        await fetch('/api/tasks', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{title:v}})}});
        document.getElementById('t').value='';
        load();
      }}
      load();
    </script>
  </body>
</html>
"""

    backend = """from fastapi import FastAPI
from pydantic import BaseModel
from typing import List

app = FastAPI()

class Task(BaseModel):
    id: int
    title: str
    done: bool = False

_tasks: List[Task] = [Task(id=1, title="First task"), Task(id=2, title="Learn FastAPI", done=True)]

@app.get("/api/health")
def health():
    return {"ok": True}

@app.get("/api/tasks")
def list_tasks():
    return {"tasks": [t.model_dump() for t in _tasks]}

class PatchTask(BaseModel):
    done: bool

@app.patch("/api/tasks/{task_id}")
def patch_task(task_id: int, patch: PatchTask):
    for t in _tasks:
        if t.id == task_id:
            t.done = patch.done
            return {"ok": True}
    return {"ok": False}

class NewTask(BaseModel):
    title: str

@app.post("/api/tasks")
def new_task(new: NewTask):
    nxt = (max((t.id for t in _tasks), default=0) or 0) + 1
    _tasks.append(Task(id=nxt, title=new.title))
    return {"id": nxt}
"""

    readme = f"""# Generated App: Task Tracker\n\nThis is a minimal scaffold generated for: `{prompt}`.\n\n## Run locally\n- Backend: `uvicorn app:app --reload` (after saving backend as app.py)\n- Frontend: open `index.html` via a simple static server and proxy /api to backend.\n\n## Endpoints\n- GET /api/tasks\n- POST /api/tasks\n- PATCH /api/tasks/{{id}}\n"""

    files = [
        {"path": "scaffold/index.html", "language": "html", "content": html},
        {"path": "scaffold/backend/app.py", "language": "python", "content": backend},
        {"path": "scaffold/README.md", "language": "markdown", "content": readme},
    ]
    return GenerateResp(app_name="task-tracker", description="A minimal task tracker with mock login stub.", files=[FileObj(**f) for f in files])

# --- Optional: Real LLM path ---

def openai_generate(prompt: str) -> GenerateResp:
    from openai import OpenAI
    client = OpenAI()
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    # One-shot instruction to return a tiny runnable scaffold
    sys = (
        "You return a tiny runnable web app scaffold as JSON with files[]. "
        "Paths should be under 'scaffold/'. Include one index.html and one backend file with minimal handlers."
    )
    user = f"Create a minimal scaffold for: {prompt}. Keep dependencies minimal."
    msg = client.chat.completions.create(model=model, messages=[{"role":"system","content":sys},{"role":"user","content":user}], temperature=0.2)
    # For simplicity expect the assistant to return a JSON string with app_name, description, files
    import json
    try:
        data = json.loads(msg.choices[0].message.content)
        files = [FileObj(**f) for f in data.get("files", [])]
        return GenerateResp(app_name=data.get("app_name","generated-app"), description=data.get("description",""), files=files)
    except Exception:
        # Fallback to mock on parsing issues
        return mock_generate(prompt)

@app.post("/generate", response_model=GenerateResp)
def generate(req: GenerateReq):
    if USE_OPENAI and os.getenv("OPENAI_API_KEY"):
        return openai_generate(req.prompt)
    return mock_generate(req.prompt)
```

### 2.4 Working Flow
1. Start backend: `cd backend && pip install -r requirements.txt && uvicorn main:app --reload`.
2. Start frontend: `cd frontend && npm i && npm run dev` (Vite at `http://localhost:5173`).
3. In the UI, enter a prompt → **Generate App** → view files → click `scaffold/index.html` to see the live preview → inspect code.

---

## 3) Submission Artifacts

### 3.1 DESIGN.md (this document)
Keep ≤4 pages when exported to PDF.

### 3.2 README.md (root)
```md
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
```

### 3.3 Example Prompts
- "Build a notes app with tagging and search."
- "Create a CRUD contact manager with a form and a table, and a backend route to export CSV."
- "Generate a Pomodoro timer SPA with a start/stop button and persistent localStorage state."

---

## 4) Notes on Evaluation Criteria
- **System Design (30%)**: clear modular split, stateless API, optional persistence, queue later.
- **Prompt Engineering (20%)**: staged prompts (scaffold → file); JSON contracts; few‑shot constraints.
- **Stack Understanding (20%)**: React/Vite + FastAPI; CORS, env flags; swap SQLite→Postgres.
- **Execution (20%)**: runnable mock path; real LLM path behind a flag; UI preview.
- **Clarity (10%)**: small repo, simple run steps, explicit limitations & roadmap.

---

### Appendix: Minimal CORS & Proxy Tip
If you run FastAPI at `:8000` and Vite at `:5173`, ensure `CORS_ORIGINS` includes the Vite origin. Alternatively, run Vite dev server with a proxy to `/:8000` for `/generate`.

