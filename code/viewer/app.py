"""Read-only viewer over data/sessions/, data/registry.sqlite, and data/autoresearch_runs/."""
import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from code.registry.store import CodelistStore

BASE = Path(__file__).parent
DATA = Path("data")

app = FastAPI()
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")


def _load_sessions() -> list[dict]:
    sessions = []
    for p in sorted((DATA / "sessions").glob("*.json")):
        sessions.append(json.loads(p.read_text()))
    return sessions


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request, "sessions.html", {"sessions": _load_sessions()}
    )


@app.get("/session/{session_id}", response_class=HTMLResponse)
def session(request: Request, session_id: str):
    data = json.loads((DATA / "sessions" / f"{session_id}.json").read_text())
    return templates.TemplateResponse(request, "session_detail.html", {"s": data})


@app.get("/registry", response_class=HTMLResponse)
def registry(request: Request):
    db = DATA / "registry.sqlite"
    codelists = []
    if db.exists():
        codelists = CodelistStore(db_path=db).list_all()
    return templates.TemplateResponse(request, "registry.html", {"codelists": codelists})


@app.get("/autoresearch/{run_id}", response_class=HTMLResponse)
def autoresearch(request: Request, run_id: str):
    run_dir = DATA / "autoresearch_runs" / run_id
    summary = json.loads((run_dir / "summary.json").read_text())
    tsv = (run_dir / "iterations.tsv").read_text()
    return templates.TemplateResponse(
        request,
        "autoresearch_detail.html",
        {"summary": summary, "tsv": tsv, "run_id": run_id},
    )
