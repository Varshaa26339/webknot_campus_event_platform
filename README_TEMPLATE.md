# Campus Event Reporting Prototype (FastAPI + SQLite)

> **Important:** Please rewrite this README in *your own words* before submission to meet the assignment requirement. Use this as a starting checklist, not final text.

## Quickstart
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app:app --reload
# open http://127.0.0.1:8000/docs
```

## What This Does
- Create colleges, students, and events
- Register students, mark attendance, collect feedback
- Generate reports:
  - Event popularity (registrations)
  - Event report (attendance %, avg feedback)
  - Student participation
  - Top N active students
  - Filter by event type

## Sample Endpoints (requests.http has full examples)
- `POST /colleges`, `POST /students`, `POST /events`
- `POST /events/{id}/register`
- `POST /events/{id}/attendance`
- `POST /events/{id}/feedback`
- `GET /reports/event-popularity`
- `GET /reports/event/{id}`
- `GET /reports/student-participation`
- `GET /reports/top-active?limit=3`
- `GET /reports/filter?event_type=Workshop`

## Notes
- SQLite file `events.db` is created next to `app.py` on first run.
- See `DESIGN_DOC.md` for assumptions, schema, and workflows.
- Add authentication and stricter constraints for production.
