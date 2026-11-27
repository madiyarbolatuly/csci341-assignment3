"""CRUD for conference sessions. Papers are assigned to sessions through PATCH /papers/{id}."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .. import rules
from ..database import get_db
from ..errors import not_found
from ..models import ConferenceSession
from ..schemas import ERROR_RESPONSES, Message, ScheduledPaper, SessionCreate, SessionOut, SessionUpdate
from .common import reject_nulls

router = APIRouter(prefix="/sessions", tags=["sessions"], responses=ERROR_RESPONSES)

SESSION_REQUIRED = ("conference_id", "title", "session_date", "start_time", "end_time", "room_label", "chair_id")

CREATE_EXAMPLES = {
    "valid": {
        "summary": "Valid: new ACDB session chaired by Dana (reviewer 3)",
        "value": SessionCreate.model_config["json_schema_extra"]["examples"][0],
    },
    "end_before_start": {
        "summary": "Rejected: end_time before start_time (CHECK)",
        "value": {"conference_id": 1, "title": "Backwards", "session_date": "2027-06-15",
                  "start_time": "16:00:00", "end_time": "15:00:00", "room_label": "Room 103", "chair_id": 3},
    },
    "chair_not_in_pool": {
        "summary": "Rejected: chair Ivan (10) is not in ACDB's reviewer pool",
        "value": {"conference_id": 1, "title": "Outside Chair", "session_date": "2027-06-15",
                  "start_time": "16:00:00", "end_time": "17:00:00", "room_label": "Room 103", "chair_id": 10},
    },
    "outside_dates": {
        "summary": "Rejected: date outside the conference (2027-06-14 to 2027-06-16)",
        "value": {"conference_id": 1, "title": "Too Late", "session_date": "2027-07-01",
                  "start_time": "10:00:00", "end_time": "11:00:00", "room_label": "Room 103", "chair_id": 3},
    },
}

UPDATE_EXAMPLES = {
    "rename": {"summary": "Valid: change title and room", "value": {"title": "Query Optimization (Plenary)",
                                                                    "room_label": "Main Hall"}},
    "move_conference": {
        "summary": "Rejected: move session 1 (holds ACDB papers 1, 2) to SRML (use session_id 1)",
        "value": {"conference_id": 2, "session_date": "2027-05-20", "chair_id": 3},
    },
}


def load_session(db: Session, session_id: int) -> ConferenceSession:
    session = db.get(ConferenceSession, session_id)
    if session is None:
        raise not_found("Session", session_id)
    return session


def session_out(session: ConferenceSession) -> SessionOut:
    return SessionOut(session_id=session.session_id, conference_id=session.conference_id,
                      conference_acronym=session.conference.acronym, title=session.title,
                      session_date=session.session_date, start_time=session.start_time,
                      end_time=session.end_time, room_label=session.room_label,
                      chair_id=session.chair_id, chair_name=session.chair.user.full_name,
                      papers=[ScheduledPaper(paper_id=p.paper_id, title=p.title, status=p.status,
                                             track_id=p.track_id) for p in session.papers])


@router.get("", response_model=list[SessionOut], summary="List sessions (optional conference filter)")
def list_sessions(conference_id: int | None = None, db: Session = Depends(get_db)):
    query = select(ConferenceSession).order_by(ConferenceSession.conference_id, ConferenceSession.session_date,
                                               ConferenceSession.start_time, ConferenceSession.session_id)
    if conference_id is not None:
        query = query.where(ConferenceSession.conference_id == conference_id)
    return [session_out(s) for s in db.scalars(query).all()]


@router.get("/{session_id}", response_model=SessionOut, summary="Get a session with its papers")
def get_session(session_id: int, db: Session = Depends(get_db)):
    return session_out(load_session(db, session_id))


@router.post("", response_model=SessionOut, status_code=201, summary="Create a session")
def create_session(payload: SessionCreate = Body(openapi_examples=CREATE_EXAMPLES), db: Session = Depends(get_db)):
    rules.check_session_date(db, payload.conference_id, payload.session_date)
    rules.check_chair_in_pool(db, payload.conference_id, payload.chair_id)
    session = ConferenceSession(**payload.model_dump())
    db.add(session)
    db.commit()
    return session_out(load_session(db, session.session_id))


@router.patch("/{session_id}", response_model=SessionOut, summary="Update a session")
def update_session(session_id: int, payload: SessionUpdate = Body(openapi_examples=UPDATE_EXAMPLES),
                   db: Session = Depends(get_db)):
    reject_nulls(payload, SESSION_REQUIRED)
    session = load_session(db, session_id)
    fields = payload.model_fields_set
    new_conference = payload.conference_id if "conference_id" in fields else session.conference_id
    new_date = payload.session_date if "session_date" in fields else session.session_date
    new_chair = payload.chair_id if "chair_id" in fields else session.chair_id
    if new_conference != session.conference_id:
        rules.check_session_conference_change(db, session_id, new_conference)   # required check 2
    if fields & {"conference_id", "session_date"}:
        rules.check_session_date(db, new_conference, new_date)
    if fields & {"conference_id", "chair_id"}:
        rules.check_chair_in_pool(db, new_conference, new_chair)
    for name in fields:
        setattr(session, name, getattr(payload, name))
    db.commit()
    return session_out(load_session(db, session_id))


@router.delete("/{session_id}", response_model=Message,
               summary="Delete a session (its papers become unscheduled: ON DELETE SET NULL)")
def delete_session(session_id: int, db: Session = Depends(get_db)):
    session = load_session(db, session_id)
    unscheduled = [p.paper_id for p in session.papers]
    title = session.title
    db.execute(delete(ConferenceSession).where(ConferenceSession.session_id == session_id))
    db.commit()
    return Message(message=f"Session {session_id} ('{title}') deleted.",
                   details={"session_id": session_id, "unscheduled_paper_ids": unscheduled})
