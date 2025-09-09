from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# --- mock "genai" that fabricates tiny scaffolds ---

def mock_scaffold(prompt: str):
    p = prompt.lower()
    if "task" in p:
        return [
            {
                "path": "scaffold/index.html",
                "language": "html",
                "content": """<!doctype html><html><head><meta charset='utf-8'><title>Task Tracker</title>
<style>body{font-family:system-ui;margin:1rem}.task{display:flex;gap:.5rem}</style></head>
<body>
<h1>Task Tracker</h1>
<form id='new'><input id='t' placeholder='New task'><button>Add</button></form>
<div id='list'></div>
<script>
async function load(){ const r=await fetch('/api/tasks'); const d=await r.json(); render(d.tasks||[]); }
function render(tasks){ const root=document.getElementById('list'); root.innerHTML=''; tasks.forEach(x=>{const row=document.createElement('div');row.className='task';const cb=document.createElement('input');cb.type='checkbox';cb.checked=x.done;cb.onchange=()=>fetch('/api/tasks/'+x.id,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({done:cb.checked})}).then(load);const span=document.createElement('span');span.textContent=x.title;row.append(cb,span);root.append(row);}); }
new.addEventListener('submit',async(e)=>{e.preventDefault();const v=t.value.trim(); if(!v) return; await fetch('/api/tasks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:v})}); t.value=''; load();});
load();
</script>
</body></html>"""
            },
            {
                "path": "scaffold/backend_stub.py",
                "language": "python",
                "content": """# Minimal in-memory API shape (reference only)
# Real API served by this Flask app under /api/*
# Endpoints: GET /api/tasks, POST /api/tasks, PATCH /api/tasks/<id>
"""
            }
        ]
    # default: notes app
    return [
        {
            "path": "scaffold/index.html",
            "language": "html",
            "content": """<!doctype html><html><head><meta charset='utf-8'><title>Notes</title>
<style>body{font-family:system-ui;margin:1rem}</style></head>
<body>
<h1>Notes</h1>
<input id='note' placeholder='Type note'><button id='add'>Add</button>
<ul id='list'></ul>
<script>
const list=document.getElementById('list');
document.getElementById('add').onclick=()=>{const v=note.value.trim(); if(!v) return; const li=document.createElement('li'); li.textContent=v; list.append(li); note.value='';};
</script>
</body></html>"""
        }
    ]

# in-memory tasks for demo
_tasks = [
    {"id": 1, "title": "First task", "done": False},
    {"id": 2, "title": "Learn Flask", "done": True},
]

@app.post('/generate')
def generate():
    prompt = (request.get_json() or {}).get('prompt', '')
    files = mock_scaffold(prompt)
    return jsonify({"app_name": "demo-app", "files": files})

@app.get('/api/tasks')
def list_tasks():
    return jsonify({"tasks": _tasks})

@app.post('/api/tasks')
def add_task():
    data = request.get_json() or {}
    title = (data.get('title') or '').strip()
    if not title:
        return jsonify({"ok": False}), 400
    nid = (max([t['id'] for t in _tasks]) if _tasks else 0) + 1
    _tasks.append({"id": nid, "title": title, "done": False})
    return jsonify({"id": nid})

@app.patch('/api/tasks/<int:tid>')
def patch_task(tid):
    data = request.get_json() or {}
    for t in _tasks:
        if t['id'] == tid:
            t['done'] = bool(data.get('done'))
            return jsonify({"ok": True})
    return jsonify({"ok": False}), 404

@app.get('/health')
def health():
    return jsonify({"ok": True})

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8000, debug=True)
