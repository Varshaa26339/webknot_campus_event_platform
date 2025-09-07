from typing import Optional, List
from datetime import datetime
from fastapi import FastAPI, HTTPException, Depends, Query
from sqlmodel import Field, SQLModel, Session, create_engine, select, Relationship
from pydantic import BaseModel, conint

DATABASE_URL = "sqlite:///events.db"
engine = create_engine(DATABASE_URL, echo=False)

app = FastAPI(title="Campus Event Reporting Prototype", version="1.0.0")

class College(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    code: str  # short unique code per college
    students: List["Student"] = Relationship(back_populates="college")
    events: List["Event"] = Relationship(back_populates="college")


class Student(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    college_id: int = Field(foreign_key="college.id")
    name: str
    email: str
    roll_no: str
    college: Optional[College] = Relationship(back_populates="students")
    registrations: List["Registration"] = Relationship(back_populates="student")
    attendances: List["Attendance"] = Relationship(back_populates="student")
    feedbacks: List["Feedback"] = Relationship(back_populates="student")


class Event(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    college_id: int = Field(foreign_key="college.id")
    title: str
    event_type: str  # Workshop/Fest/Seminar/Hackathon
    starts_at: datetime
    ends_at: datetime
    location: str
    capacity: Optional[int] = None
    college: Optional[College] = Relationship(back_populates="events")
    registrations: List["Registration"] = Relationship(back_populates="event")
    attendances: List["Attendance"] = Relationship(back_populates="event")
    feedbacks: List["Feedback"] = Relationship(back_populates="event")


class Registration(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id")
    student_id: int = Field(foreign_key="student.id")
    registered_at: datetime = Field(default_factory=datetime.utcnow)
    event: Optional[Event] = Relationship(back_populates="registrations")
    student: Optional[Student] = Relationship(back_populates="registrations")


class Attendance(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id")
    student_id: int = Field(foreign_key="student.id")
    present: bool
    marked_at: datetime = Field(default_factory=datetime.utcnow)
    event: Optional[Event] = Relationship(back_populates="attendances")
    student: Optional[Student] = Relationship(back_populates="attendances")


class Feedback(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id")
    student_id: int = Field(foreign_key="student.id")
    rating: conint(ge=1, le=5)  # 1-5
    comment: Optional[str] = None
    submitted_at: datetime = Field(default_factory=datetime.utcnow)
    event: Optional[Event] = Relationship(back_populates="feedbacks")
    student: Optional[Student] = Relationship(back_populates="feedbacks")


def init_db():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


@app.on_event("startup")
def on_startup():
    init_db()


class CollegeCreate(BaseModel):
    name: str
    code: str


class StudentCreate(BaseModel):
    college_id: int
    name: str
    email: str
    roll_no: str


class EventCreate(BaseModel):
    college_id: int
    title: str
    event_type: str
    starts_at: datetime
    ends_at: datetime
    location: str
    capacity: Optional[int] = None


class RegisterRequest(BaseModel):
    student_id: int


class AttendanceRequest(BaseModel):
    student_id: int
    present: bool = True


class FeedbackRequest(BaseModel):
    student_id: int
    rating: conint(ge=1, le=5)
    comment: Optional[str] = None


@app.post("/colleges")
def create_college(payload: CollegeCreate, session: Session = Depends(get_session)):
    exists = session.exec(select(College).where(College.code == payload.code)).first()
    if exists:
        raise HTTPException(status_code=400, detail="College code must be unique")
    college = College(**payload.model_dump())
    session.add(college)
    session.commit()
    session.refresh(college)
    return college


@app.post("/students")
def create_student(payload: StudentCreate, session: Session = Depends(get_session)):
    college = session.get(College, payload.college_id)
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
    student = Student(**payload.model_dump())
    session.add(student)
    session.commit()
    session.refresh(student)
    return student


@app.post("/events")
def create_event(payload: EventCreate, session: Session = Depends(get_session)):
    college = session.get(College, payload.college_id)
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
    event = Event(**payload.model_dump())
    session.add(event)
    session.commit()
    session.refresh(event)
    return event


# Registration
@app.post("/events/{event_id}/register")
def register_student(event_id: int, payload: RegisterRequest, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    student = session.get(Student, payload.student_id)
    if not event or not student:
        raise HTTPException(status_code=404, detail="Event or Student not found")
    # Capacity check
    if event.capacity is not None:
        registered_count = session.exec(select(Registration).where(Registration.event_id == event_id)).all()
        if len(registered_count) >= event.capacity:
            raise HTTPException(status_code=400, detail="Event capacity reached")
    # Duplicate registration check
    dup = session.exec(
        select(Registration).where(
            (Registration.event_id == event_id) & (Registration.student_id == payload.student_id)
        )
    ).first()
    if dup:
        raise HTTPException(status_code=400, detail="Student already registered for this event")
    reg = Registration(event_id=event_id, student_id=payload.student_id)
    session.add(reg)
    session.commit()
    session.refresh(reg)
    return {"message": "Registered", "registration_id": reg.id}


# Attendance
@app.post("/events/{event_id}/attendance")
def mark_attendance(event_id: int, payload: AttendanceRequest, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    student = session.get(Student, payload.student_id)
    if not event or not student:
        raise HTTPException(status_code=404, detail="Event or Student not found")
    att = Attendance(event_id=event_id, student_id=payload.student_id, present=payload.present)
    session.add(att)
    session.commit()
    session.refresh(att)
    return {"message": "Attendance marked", "attendance_id": att.id}


# Feedback
@app.post("/events/{event_id}/feedback")
def submit_feedback(event_id: int, payload: FeedbackRequest, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    student = session.get(Student, payload.student_id)
    if not event or not student:
        raise HTTPException(status_code=404, detail="Event or Student not found")
    fb = Feedback(event_id=event_id, student_id=payload.student_id, rating=payload.rating, comment=payload.comment)
    session.add(fb)
    session.commit()
    session.refresh(fb)
    return {"message": "Feedback submitted", "feedback_id": fb.id}

# Reports
@app.get("/reports/event-popularity")
def event_popularity(college_id: Optional[int] = None, session: Session = Depends(get_session)):
    # registrations per event DESC
    stmt = select(Event, Registration).where(Event.id == Registration.event_id)
    if college_id is not None:
        stmt = stmt.where(Event.college_id == college_id)
    rows = session.exec(stmt).all()
    counts = {}
    for ev, reg in rows:
        counts.setdefault(ev.id, {"event": ev, "registrations": 0})
        counts[ev.id]["registrations"] += 1
    # include events with zero registrations
    for ev in session.exec(select(Event)).all():
        if college_id is None or ev.college_id == college_id:
            counts.setdefault(ev.id, {"event": ev, "registrations": 0})
    sorted_list = sorted(counts.values(), key=lambda x: x["registrations"], reverse=True)
    return [
        {
            "event_id": item["event"].id,
            "title": item["event"].title,
            "event_type": item["event"].event_type,
            "registrations": item["registrations"]
        } for item in sorted_list
    ]


@app.get("/reports/event/{event_id}")
def event_report(event_id: int, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    total_regs = session.exec(select(Registration).where(Registration.event_id == event_id)).all()
    total_att = session.exec(select(Attendance).where(Attendance.event_id == event_id)).all()
    present = [a for a in total_att if a.present]
    total_fb = session.exec(select(Feedback).where(Feedback.event_id == event_id)).all()
    avg_rating = round(sum(f.rating for f in total_fb) / len(total_fb), 2) if total_fb else None

    attendance_pct = round((len(present) / len(total_regs)) * 100, 2) if total_regs else 0.0

    return {
        "event_id": event.id,
        "title": event.title,
        "registrations": len(total_regs),
        "attendance_percentage": attendance_pct,
        "average_feedback": avg_rating
    }


@app.get("/reports/student-participation")
def student_participation(college_id: Optional[int] = None, session: Session = Depends(get_session)):
    # count of events a student attended (present=True)
    stmt = select(Student, Attendance).where(Student.id == Attendance.student_id, Attendance.present == True)
    if college_id is not None:
        stmt = stmt.where(Student.college_id == college_id)
    rows = session.exec(stmt).all()
    counts = {}
    for st, att in rows:
        counts.setdefault(st.id, {"student": st, "attended": 0})
        counts[st.id]["attended"] += 1
    # include students with zero attendance
    for st in session.exec(select(Student)).all():
        if college_id is None or st.college_id == college_id:
            counts.setdefault(st.id, {"student": st, "attended": 0})
    return [
        {"student_id": item["student"].id, "name": item["student"].name, "events_attended": item["attended"]}
        for item in counts.values()
    ]


@app.get("/reports/top-active")
def top_active(limit: int = Query(3, ge=1, le=50), college_id: Optional[int] = None, session: Session = Depends(get_session)):
    data = student_participation(college_id=college_id, session=session)  # reuse logic
    data_sorted = sorted(data, key=lambda x: x["events_attended"], reverse=True)[:limit]
    return data_sorted


@app.get("/reports/filter")
def filter_events(event_type: str, college_id: Optional[int] = None, session: Session = Depends(get_session)):
    stmt = select(Event).where(Event.event_type == event_type)
    if college_id is not None:
        stmt = stmt.where(Event.college_id == college_id)
    events = session.exec(stmt).all()
    return [{"event_id": e.id, "title": e.title, "type": e.event_type, "starts_at": e.starts_at, "ends_at": e.ends_at} for e in events]

@app.get("/reports/sql-samples")
def sql_samples():
    return {
        "total_registrations_per_event": "SELECT e.id, e.title, COUNT(r.id) AS registrations FROM event e LEFT JOIN registration r ON e.id=r.event_id GROUP BY e.id ORDER BY registrations DESC;",
        "attendance_percentage": "SELECT e.id, e.title, 100.0 * SUM(CASE WHEN a.present THEN 1 ELSE 0 END) / NULLIF(COUNT(r.id),0) AS attendance_pct FROM event e LEFT JOIN registration r ON e.id=r.event_id LEFT JOIN attendance a ON e.id=a.event_id GROUP BY e.id;",
        "average_feedback": "SELECT e.id, e.title, ROUND(AVG(f.rating),2) AS avg_rating FROM event e LEFT JOIN feedback f ON e.id=f.event_id GROUP BY e.id;",
        "student_participation": "SELECT s.id, s.name, SUM(CASE WHEN a.present THEN 1 ELSE 0 END) AS events_attended FROM student s LEFT JOIN attendance a ON s.id=a.student_id GROUP BY s.id ORDER BY events_attended DESC;"
    }


# Root
@app.get("/")
def root():
    return {"ok": True, "message": "Campus Event Reporting Prototype. See /docs for Swagger UI."}
