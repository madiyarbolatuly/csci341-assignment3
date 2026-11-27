"""Read-only supporting data: conferences, tracks, reviewer pools, hosts, labels, and the schedule view.

These tables are populated by the seed script; the assignment does not require
web CRUD for them, so they are exposed as read-only data and selection lists.
"""

from __future__ import annotations

from datetime import date, time

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from ..database import get_db
from ..errors import not_found
from ..models import (AuthorResearchArea, Conference, Paper, PaperKeyword, ReviewerExpertise, Track)
from ..schemas import ERROR_RESPONSES, ConferenceOut, Labels, PoolMember, TrackOut

router = APIRouter(tags=["reference data (read-only)"], responses={404: ERROR_RESPONSES[404]})


class ScheduleRow(BaseModel):
    paper_id: int
    paper_title: str
    conference_id: int
    conference_acronym: str
    track_name: str
    session_id: int
    session_title: str
    session_date: date
    start_time: time
    end_time: time
    room_label: str
    chair_full_name: str
    corresponding_author_name: str | None
    corresponding_author_email: str | None


def track_out(db: Session, track: Track) -> TrackOut:
    paper_count = db.scalar(select(func.count()).select_from(Paper).where(Paper.track_id == track.track_id))
    return TrackOut(track_id=track.track_id, conference_id=track.conference_id, name=track.name,
                    description=track.description, research_area=track.research_area,
                    coordinator_id=track.coordinator_id, coordinator_name=track.coordinator.user.full_name,
                    paper_count=paper_count)


def conference_out(db: Session, conf: Conference) -> ConferenceOut:
    return ConferenceOut(
        conference_id=conf.conference_id, name=conf.name, acronym=conf.acronym,
        description=conf.description, city=conf.city, country=conf.country,
        start_date=conf.start_date, end_date=conf.end_date,
        submission_deadline=conf.submission_deadline, review_deadline=conf.review_deadline,
        host_institutions=[h.host_name for h in conf.hosts],
        tracks=[track_out(db, t) for t in conf.tracks],
        session_ids=[s.session_id for s in conf.sessions],
        reviewer_pool=[PoolMember(reviewer_id=m.reviewer_id, full_name=m.reviewer.user.full_name,
                                  years_experience=m.reviewer.years_experience,
                                  expertise=[e.area_label for e in m.reviewer.expertise])
                       for m in conf.pool],
    )


@router.get("/conferences", response_model=list[ConferenceOut],
            summary="Conferences with hosts, tracks, sessions and reviewer pool")
def list_conferences(db: Session = Depends(get_db)):
    return [conference_out(db, c) for c in db.scalars(select(Conference).order_by(Conference.conference_id)).all()]


@router.get("/conferences/{conference_id}", response_model=ConferenceOut, summary="One conference")
def get_conference(conference_id: int, db: Session = Depends(get_db)):
    conf = db.get(Conference, conference_id)
    if conf is None:
        raise not_found("Conference", conference_id)
    return conference_out(db, conf)


@router.get("/tracks", response_model=list[TrackOut], summary="Tracks (optional conference filter)")
def list_tracks(conference_id: int | None = None, db: Session = Depends(get_db)):
    query = select(Track).order_by(Track.track_id)
    if conference_id is not None:
        query = query.where(Track.conference_id == conference_id)
    return [track_out(db, t) for t in db.scalars(query).all()]


@router.get("/labels", response_model=Labels, summary="Labels and allowed values for selection lists")
def list_labels(db: Session = Depends(get_db)):
    return Labels(
        research_areas=db.scalars(select(AuthorResearchArea.area_label).distinct().order_by(AuthorResearchArea.area_label)).all(),
        expertise=db.scalars(select(ReviewerExpertise.area_label).distinct().order_by(ReviewerExpertise.area_label)).all(),
        keywords=db.scalars(select(PaperKeyword.keyword).distinct().order_by(PaperKeyword.keyword)).all(),
        paper_statuses=["submitted", "under review", "accepted", "rejected", "withdrawn"],
        recommendations=["accept", "reject"],
    )


@router.get("/schedule", response_model=list[ScheduleRow], tags=["schedule"],
            summary="Accepted paper schedule (reads the accepted_paper_schedule view)")
def schedule(conference_id: int | None = None, db: Session = Depends(get_db)):
    sql = "SELECT * FROM accepted_paper_schedule"
    params = {}
    if conference_id is not None:
        sql += " WHERE conference_id = :conference_id"
        params["conference_id"] = conference_id
    sql += " ORDER BY conference_id, session_date, start_time, session_id, paper_id"
    return [ScheduleRow(**row) for row in db.execute(text(sql), params).mappings().all()]
