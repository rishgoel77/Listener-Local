from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
from datetime import date, datetime

from transcription_service import TranscriptionService
from db import init_db, get_connection, get_or_create_day_id
from summariser import generate_summary_and_actions_stub


app = FastAPI(title="Listener Daily Transcription API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")


class EntryCreate(BaseModel):
    day: date
    timestamp: datetime
    text: str


class Entry(BaseModel):
    id: int
    day: date
    timestamp: datetime
    text: str


class Tag(BaseModel):
    id: int
    name: str


class SummaryRequest(BaseModel):
    day: date
    use_recent_context: bool = True


class SummaryResponse(BaseModel):
    day: date
    summary_text: str
    action_items: List[str]


recording_active: bool = False
adhoc_active: bool = False
adhoc_chunks: List[str] = []


def _handle_transcript(day: date, timestamp: datetime, text: str):
    if recording_active:
        with get_connection() as conn:
            day_id = get_or_create_day_id(conn, day.isoformat())
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO entry(day_id, timestamp, raw_text) VALUES (?, ?, ?)",
                (day_id, timestamp.isoformat(), text),
            )
            conn.commit()

    if adhoc_active:
        adhoc_chunks.append(text)


transcription_service = TranscriptionService(on_transcript=_handle_transcript)


@app.post("/recording/start")
def start_recording():
    global recording_active
    recording_active = True
    transcription_service.start()
    return {"status": "recording_started"}


@app.post("/recording/stop")
def stop_recording():
    global recording_active
    recording_active = False
    transcription_service.stop(flush_final=True)
    return {"status": "recording_stopped"}


@app.post("/adhoc/start")
def start_adhoc():
    global adhoc_active, adhoc_chunks, recording_active
    recording_active = False
    adhoc_chunks = []
    adhoc_active = True
    transcription_service.start()
    return {"status": "adhoc_started"}


@app.post("/adhoc/stop")
def stop_adhoc():
    global adhoc_active
    adhoc_active = False
    transcription_service.stop(flush_final=True)
    transcript = " ".join(adhoc_chunks).strip()
    return {"status": "adhoc_stopped", "transcript": transcript}


@app.post("/adhoc/reset")
def reset_adhoc():
    global adhoc_chunks, adhoc_active
    adhoc_chunks = []
    adhoc_active = False
    return {"status": "adhoc_reset"}


@app.get("/adhoc/text")
def get_adhoc_text():
    return {
        "active": adhoc_active,
        "transcript": " ".join(adhoc_chunks).strip(),
    }


@app.get("/entries", response_model=List[Entry])
def list_entries(day: Optional[date] = None):
    with get_connection() as conn:
        cur = conn.cursor()
        if day is None:
            cur.execute(
                "SELECT e.id, d.date, e.timestamp, e.raw_text "
                "FROM entry e JOIN day d ON e.day_id = d.id "
                "ORDER BY e.timestamp"
            )
        else:
            cur.execute(
                "SELECT e.id, d.date, e.timestamp, e.raw_text "
                "FROM entry e JOIN day d ON e.day_id = d.id "
                "WHERE d.date = ? ORDER BY e.timestamp",
                (day.isoformat(),),
            )
        rows = cur.fetchall()
    return [
        Entry(
            id=row[0],
            day=date.fromisoformat(row[1]),
            timestamp=datetime.fromisoformat(row[2]),
            text=row[3],
        )
        for row in rows
    ]


@app.post("/entries", response_model=Entry)
def create_entry(payload: EntryCreate):
    with get_connection() as conn:
        day_id = get_or_create_day_id(conn, payload.day.isoformat())
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO entry(day_id, timestamp, raw_text) VALUES (?, ?, ?)",
            (day_id, payload.timestamp.isoformat(), payload.text),
        )
        conn.commit()
        entry_id = cur.lastrowid
    return Entry(
        id=entry_id,
        day=payload.day,
        timestamp=payload.timestamp,
        text=payload.text,
    )


@app.post("/summarise", response_model=SummaryResponse)
def summarise_day(payload: SummaryRequest):
    summary, action_items = generate_summary_and_actions_stub(
        payload.day, payload.use_recent_context
    )
    return SummaryResponse(day=payload.day, summary_text=summary, action_items=action_items)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/tags", response_model=List[Tag])
def list_tags():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name FROM tag ORDER BY name")
        rows = cur.fetchall()
    return [Tag(id=r[0], name=r[1]) for r in rows]


@app.post("/tags", response_model=Tag)
def create_tag(name: str):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("INSERT OR IGNORE INTO tag(name) VALUES (?)", (name,))
        conn.commit()
        cur.execute("SELECT id, name FROM tag WHERE name = ?", (name,))
        row = cur.fetchone()
    return Tag(id=row[0], name=row[1])


@app.get("/")
def root():
    return FileResponse("static/index.html")


if __name__ == "__main__":
    import uvicorn

    init_db()
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)

