from datetime import date, datetime
from typing import List, Tuple

from db import get_connection, get_or_create_day_id


def get_day_entries_text(day: date) -> List[str]:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT e.raw_text FROM entry e JOIN day d ON e.day_id = d.id "
            "WHERE d.date = ? ORDER BY e.timestamp",
            (day.isoformat(),),
        )
        return [row[0] for row in cur.fetchall()]


def save_summary_and_actions(
    day: date, summary_text: str, action_items: List[str], context_used: str
) -> None:
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        day_id = get_or_create_day_id(conn, day.isoformat())
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO summary(day_id, generated_at, summary_text, context_used) "
            "VALUES (?, ?, ?, ?)",
            (day_id, now, summary_text, context_used),
        )
        for desc in action_items:
            cur.execute(
                "INSERT INTO action_item(day_id, description, status) VALUES (?, ?, ?)",
                (day_id, desc, "open"),
            )
        conn.commit()


def generate_summary_and_actions_stub(day: date, use_recent_context: bool) -> Tuple[str, List[str]]:
    texts = get_day_entries_text(day)
    summary = f"Stub summary for {day}. Entries count: {len(texts)}."
    actions: List[str] = []
    if texts:
        actions.append("Review today's transcript and refine this stub summary.")
    context_used = "today_only"
    if use_recent_context:
        context_used = "today_plus_recent"
    save_summary_and_actions(day, summary, actions, context_used)
    return summary, actions

