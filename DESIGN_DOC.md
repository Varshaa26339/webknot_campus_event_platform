# Design Document — Campus Event Reporting (Prototype)

## Scope
A minimal event reporting system for a campus platform with Admin (web) and Student (mobile) contexts. We focus on core tracking: event creation, registration, attendance, and feedback. Reports summarize popularity, participation, and satisfaction.

## Data to Track
- Event creation (title, type, time, capacity, college)
- Student registration (per event, timestamp)
- Attendance (present/absent, timestamp)
- Feedback (rating 1–5, optional comment)

## Database Schema (ER sketch)
```
College (id, name, code[unique])
  ├─< Student (id, college_id, name, email, roll_no)
  └─< Event (id, college_id, title, event_type, starts_at, ends_at, location, capacity)
        ├─< Registration (id, event_id, student_id, registered_at)
        ├─< Attendance (id, event_id, student_id, present, marked_at)
        └─< Feedback (id, event_id, student_id, rating, comment, submitted_at)
```
Notes:
- **College.code** is unique to support multi‑tenant separation.
- **Event IDs** are globally unique by default (SQLite autoincrement); a composite natural key `(college_id, title, starts_at)` could be added if needed.

## API Design (selected)
- `POST /colleges` — create college
- `POST /students` — create student
- `POST /events` — create event
- `POST /events/{id}/register` — register student
- `POST /events/{id}/attendance` — mark attendance
- `POST /events/{id}/feedback` — submit feedback
- `GET /reports/event-popularity` — registrations/event
- `GET /reports/event/{id}` — attendance %, avg feedback
- `GET /reports/student-participation` — events attended by student
- `GET /reports/top-active?limit=3` — Top N active students
- `GET /reports/filter?event_type=Workshop` — filter by type
- `GET /reports/sql-samples` — reference SQL queries

Swagger UI: `/docs`

## Workflows
### Registration → Attendance → Reporting
1. Admin creates college, students, and events.
2. Student registers for event (`/register`).
3. On event day, staff marks attendance (`/attendance`).
4. After event, student submits feedback (`/feedback`).
5. Reports aggregate registrations, attendance %, and ratings.

## Assumptions & Edge Cases
- Duplicate registration blocked at API.
- Capacity enforced if provided.
- Attendance can be recorded without prior registration (kept flexible for demo).
- Missing feedback tolerated; average computed only when available.
- Cancellations: mark by removing event or adding `status` in a real system.
- **Scale** (~50 colleges × 500 students × 20 events/semester) fits comfortably in SQLite for prototype; production would use Postgres/MySQL with indices on foreign keys and `(event_id, student_id)` pairs.

## Multi‑Tenant Strategy
- **Option A (chosen):** Single database with `college_id` on all tenant-owned tables. Pros: simpler ops, shared reporting possible. Cons: need row‑level filters.
- **Option B:** Separate DB per college. Pros: stronger isolation. Cons: operational overhead.
- Event IDs can remain globally unique; business keys can include `college_id` to avoid collisions in integrations.

## Indices (production hardening)
- Unique index on `(event_id, student_id)` for Registration, Attendance, Feedback (to prevent duplicates).
- Indexes on foreign keys: `student.college_id`, `event.college_id`, etc.

## Security & Auth (out of scope for prototype)
- Add JWT auth, per‑college RBAC in a real system.

## UI Mockups (wireframe idea)
- **Admin Web:** Events list (table with counts), Create Event form, Reports dashboard (cards for Registrations, Attendance %, Avg Rating).
- **Student Mobile:** Browse events (cards by date/type), Event detail (Register/Check‑in), Feedback form.

## Testing & Seed
- Provide a small seed script or use `/requests.http` file to simulate flows.
