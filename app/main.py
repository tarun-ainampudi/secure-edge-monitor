import json
import os
import threading
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from database import (
    EventRecord,
    delete_event,
    get_event,
    get_events,
    get_latest_events,
    get_stats,
    init_db,
    insert_event,
    update_event_ack,
)
from event_handler import INVALID_ROW_FILE, LOG_DIR, EventHandler
from file_observer import FileObserver
from models import Event

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

event_handler = EventHandler()
observer = FileObserver(LOG_DIR)


@asynccontextmanager
async def lifespan(app):
    init_db()
    os.makedirs(LOG_DIR, exist_ok=True)
    # Run the file watcher in the background
    threading.Thread(
        target=observer.listen,
        args=(event_handler.handle_file_events,),
        daemon=True,
    ).start()
    yield
    observer.stop()


app = FastAPI(title="Edge Monitor", lifespan=lifespan)


# ---------- Helpers ----------
def to_dict(row):
    """Convert a SQLAlchemy row (ORM entity or plain columns) to a dict."""
    first = row[0]
    if isinstance(first, EventRecord):
        return {c.name: getattr(first, c.name) for c in EventRecord.__table__.columns}
    return dict(row._mapping)


def read_dead_letters():
    if not os.path.exists(INVALID_ROW_FILE):
        return []
    with open(INVALID_ROW_FILE, "r") as file:
        return [json.loads(line) for line in file if line.strip()]


# ---------- Schemas ----------
class AckRequest(BaseModel):
    notes: str = ""


class DiagnosticsRequest(BaseModel):
    question: str


# ---------- Health & Stats ----------
@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/stats")
def stats():
    db_stats = get_stats()
    dead_letters = read_dead_letters()
    reasons = Counter(item["reason"] for item in dead_letters)
    return {
        "status": "ok",
        "total_events": sum(db_stats["severity"].values()),
        "severity": db_stats["severity"],
        "acknowledged": db_stats["acknowledgement"].get(True, 0),
        "unacknowledged": db_stats["acknowledgement"].get(False, 0),
        "dead_letter": {"total": len(dead_letters), "reasons": dict(reasons)},
    }


# ---------- Events ----------
@app.post("/api/v1/events")
def ingest_events(payload: dict | list[dict]):
    events = payload if isinstance(payload, list) else [payload]
    result = {"inserted": 0, "duplicates": 0, "rejected": 0}

    for item in events:
        obj, reason = Event.validate_event(json.dumps(item))
        if reason:
            event_handler.write_invalid_line(json.dumps(item), reason)
            result["rejected"] += 1
        elif insert_event(obj):
            result["inserted"] += 1
        else:
            result["duplicates"] += 1
    return result


@app.get("/api/v1/events")
def list_events(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    device_id: str | None = None,
    severity: str | None = None,
    acknowledged: bool | None = None,
):
    rows = get_events(limit, offset, device_id, severity, acknowledged)
    return {"limit": limit, "offset": offset, "events": [to_dict(r) for r in rows]}


@app.get("/api/v1/events/latest")
def latest_events():
    return [to_dict(r) for r in get_latest_events()]


@app.get("/api/v1/events/{event_id}")
def read_event(event_id: str):
    rows = get_event(event_id)
    if not rows:
        raise HTTPException(status_code=404, detail="Event not found")
    return to_dict(rows[0])


@app.patch("/api/v1/events/{event_id}/ack")
def acknowledge_event(event_id: str, body: AckRequest):
    if not update_event_ack(event_id, body.notes):
        raise HTTPException(status_code=404, detail="Event not found")
    return {"event_id": event_id, "acknowledged": True}


@app.delete("/api/v1/events/{event_id}")
def remove_event(event_id: str):
    if not delete_event(event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    return {"event_id": event_id, "deleted": True}


# ---------- Dead letters ----------
@app.get("/api/v1/dead-letters")
def dead_letters(limit: int = Query(50, ge=1, le=500)):
    return read_dead_letters()[-limit:][::-1]


# ---------- Diagnostics (agent not implemented yet) ----------
@app.post("/api/v1/diagnostics/query")
def diagnostics_query(body: DiagnosticsRequest):
    # Expected response once implemented:
    # {root_cause_hypothesis, cited_event_ids, recommended_actions, security_alerts}
    raise HTTPException(
        status_code=501, detail="Diagnostics agent is not implemented yet"
    )


# Must be last so it doesn't shadow the API routes
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
