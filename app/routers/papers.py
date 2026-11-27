"""CRUD for papers, including authorship, keywords and versions (the paper workflow)."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Body, Depends
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session, selectinload

from .. import rules
from ..database import get_db
from ..errors import not_found, rule_violation
from ..models import Author, Paper, PaperAuthor, PaperKeyword, PaperVersion, Track
from ..schemas import (ERROR_RESPONSES, Message, PaperAuthorIn, PaperAuthorOut, PaperCreate, PaperOut, PaperSummary,
                       PaperUpdate, PaperVersionIn, PaperVersionOut, PaperVersionUpdate, ReviewBrief,
                       SessionBrief, TrackBrief)
from .common import reject_nulls

router = APIRouter(prefix="/papers", tags=["papers"], responses=ERROR_RESPONSES)

PAPER_REQUIRED = ("track_id", "title", "abstract", "submission_date", "status")

CREATE_EXAMPLES = {
    "valid": {
        "summary": "Valid: new submitted paper with two authors",
        "value": PaperCreate.model_config["json_schema_extra"]["examples"][0],
    },
    "two_corresponding": {
        "summary": "Rejected: two corresponding authors",
        "value": {"track_id": 1, "title": "Two Corresponding Authors", "abstract": "Example.",
                  "authors": [{"author_id": 5, "author_position": 1, "is_corresponding": True},
                              {"author_id": 6, "author_position": 2, "is_corresponding": True}],
                  "keywords": ["example"], "versions": [{"file_location": "storage/papers/x/v1.pdf"}]},
    },
    "scheduled_but_submitted": {
        "summary": "Rejected: schedule a paper that is not accepted",
        "value": {"track_id": 1, "title": "Too Early to Schedule", "abstract": "Example.",
                  "status": "submitted", "session_id": 3,
                  "authors": [{"author_id": 5, "author_position": 1, "is_corresponding": True}],
                  "keywords": ["example"], "versions": [{"file_location": "storage/papers/x/v1.pdf"}]},
    },
    "bad_status": {
        "summary": "Rejected: unknown status (CHECK constraint)",
        "value": {"track_id": 1, "title": "Unknown Status", "abstract": "Example.", "status": "pending",
                  "authors": [{"author_id": 5, "author_position": 1, "is_corresponding": True}],
                  "keywords": ["example"], "versions": [{"file_location": "storage/papers/x/v1.pdf"}]},
    },
}

UPDATE_EXAMPLES = {
    "assign_valid": {
        "summary": "Valid: schedule accepted paper 4 in session 3 (use paper_id 4)",
        "value": {"session_id": 3},
    },
    "assign_other_conference": {
        "summary": "Rejected: paper 4 (ACDB) into session 4 of SRML (use paper_id 4)",
        "value": {"session_id": 4},
    },
    "assign_not_accepted": {
        "summary": "Rejected: schedule paper 8, which is under review (use paper_id 8)",
        "value": {"session_id": 3},
    },
    "status_of_scheduled_paper": {
        "summary": "Rejected: reject paper 1 while it is scheduled (use paper_id 1)",
        "value": {"status": "rejected"},
    },
    "unschedule_and_reject": {
        "summary": "Valid: unschedule and reject paper 1 in one request (use paper_id 1)",
        "value": {"status": "rejected", "session_id": None},
    },
    "author_who_reviewed": {
        "summary": "Rejected: add Arman (user 1) as author of paper 4 - he reviewed it (use paper_id 4)",
        "value": {"authors": [{"author_id": 7, "author_position": 1, "is_corresponding": True},
                              {"author_id": 1, "author_position": 2, "is_corresponding": False}]},
    },
    "authors_and_keywords": {
        "summary": "Valid: replace authors and keywords of paper 4 (use paper_id 4)",
        "value": {"authors": [{"author_id": 7, "author_position": 1, "is_corresponding": True},
                              {"author_id": 5, "author_position": 2, "is_corresponding": False}],
                  "keywords": ["vector databases", "RAG", "benchmarking"]},
    },
}


# --------------------------------------------------------------------------- helpers

def load_paper(db: Session, paper_id: int) -> Paper:
    paper = db.get(Paper, paper_id)
    if paper is None:
        raise not_found("Paper", paper_id)
    return paper


def paper_out(paper: Paper) -> PaperOut:
    track, session = paper.track, paper.session
    versions = [PaperVersionOut(version_no=v.version_no, file_location=v.file_location,
                                uploaded_at=v.uploaded_at, change_note=v.change_note)
                for v in paper.versions]
    return PaperOut(
        paper_id=paper.paper_id, title=paper.title, abstract=paper.abstract,
        submission_date=paper.submission_date, status=paper.status,
        track=TrackBrief(track_id=track.track_id, name=track.name, conference_id=track.conference_id,
                         conference_acronym=track.conference.acronym),
        session=None if session is None else SessionBrief(
            session_id=session.session_id, title=session.title, conference_id=session.conference_id,
            session_date=session.session_date, start_time=session.start_time,
            end_time=session.end_time, room_label=session.room_label),
        current_version_no=max((v.version_no for v in versions), default=None),
        authors=[PaperAuthorOut(author_id=pa.author_id, full_name=pa.author.user.full_name,
                                email=pa.author.user.email, author_position=pa.author_position,
                                is_corresponding=pa.is_corresponding) for pa in paper.authors],
        keywords=[k.keyword for k in paper.keywords],
        versions=versions,
        reviews=[ReviewBrief(review_id=r.review_id, reviewer_id=r.reviewer_id,
                             reviewer_name=r.reviewer.user.full_name, overall_score=r.overall_score,
                             recommendation=r.recommendation) for r in paper.reviews],
    )


def validate_authors(db: Session, authors: list[PaperAuthorIn] | None) -> list[PaperAuthorIn]:
    rules.check_author_list(authors)
    rules.check_author_ids_exist(db, [a.author_id for a in authors])
    return authors


def replace_authors(db: Session, paper_id: int, authors: list[PaperAuthorIn]) -> None:
    # delete-then-insert avoids transient clashes on UNIQUE (paper_id, author_position)
    db.execute(delete(PaperAuthor).where(PaperAuthor.paper_id == paper_id))
    db.execute(insert(PaperAuthor), [{"paper_id": paper_id, **a.model_dump()} for a in authors])


def replace_keywords(db: Session, paper_id: int, keywords: list[str]) -> None:
    db.execute(delete(PaperKeyword).where(PaperKeyword.paper_id == paper_id))
    db.execute(insert(PaperKeyword), [{"paper_id": paper_id, "keyword": k} for k in keywords])


def now() -> datetime:
    return datetime.now().replace(microsecond=0)


# --------------------------------------------------------------------------- papers

@router.get("", response_model=list[PaperSummary], summary="List papers (optional filters)")
def list_papers(status: str | None = None, track_id: int | None = None, conference_id: int | None = None,
                db: Session = Depends(get_db)):
    query = (select(Paper).join(Track, Track.track_id == Paper.track_id).order_by(Paper.paper_id)
             .options(selectinload(Paper.track),
                      selectinload(Paper.authors).selectinload(PaperAuthor.author).selectinload(Author.user)))
    if status is not None:
        query = query.where(Paper.status == status)
    if track_id is not None:
        query = query.where(Paper.track_id == track_id)
    if conference_id is not None:
        query = query.where(Track.conference_id == conference_id)
    result = []
    for paper in db.scalars(query).all():
        corresponding = next((pa.author.user.full_name for pa in paper.authors if pa.is_corresponding), None)
        result.append(PaperSummary(paper_id=paper.paper_id, title=paper.title, status=paper.status,
                                   track_id=paper.track_id, conference_id=paper.track.conference_id,
                                   session_id=paper.session_id, corresponding_author=corresponding))
    return result


@router.get("/{paper_id}", response_model=PaperOut, summary="Get a paper with authors, keywords, versions, reviews")
def get_paper(paper_id: int, db: Session = Depends(get_db)):
    return paper_out(load_paper(db, paper_id))


@router.post("", response_model=PaperOut, status_code=201,
             summary="Create a paper with its authors, keywords and versions")
def create_paper(payload: PaperCreate = Body(openapi_examples=CREATE_EXAMPLES), db: Session = Depends(get_db)):
    authors = validate_authors(db, payload.authors)
    keywords = rules.clean_labels(payload.keywords, "keyword")
    rules.check_version_list(payload.versions)
    # required check 2 (also verifies that the track exists)
    rules.check_session_assignment(db, paper_id=None, status=payload.status,
                                   track_id=payload.track_id, session_id=payload.session_id)

    paper = Paper(track_id=payload.track_id, title=payload.title, abstract=payload.abstract,
                  submission_date=payload.submission_date or date.today(), status=payload.status,
                  session_id=payload.session_id)
    db.add(paper)
    db.flush()  # INSERT ... RETURNING paper_id
    replace_authors(db, paper.paper_id, authors)
    replace_keywords(db, paper.paper_id, keywords)
    next_no = max((v.version_no for v in payload.versions if v.version_no is not None), default=0)
    rows = []
    for v in payload.versions:
        if v.version_no is None:
            next_no += 1
        rows.append({"paper_id": paper.paper_id, "version_no": v.version_no or next_no,
                     "file_location": v.file_location, "uploaded_at": v.uploaded_at or now(),
                     "change_note": v.change_note})
    db.execute(insert(PaperVersion), rows)
    db.commit()  # paper + authorship + keywords + versions in one transaction
    return paper_out(load_paper(db, paper.paper_id))


@router.patch("/{paper_id}", response_model=PaperOut,
              summary="Update a paper: fields, status, track, session assignment, authors, keywords")
def update_paper(paper_id: int, payload: PaperUpdate = Body(openapi_examples=UPDATE_EXAMPLES),
                 db: Session = Depends(get_db)):
    reject_nulls(payload, PAPER_REQUIRED)
    paper = load_paper(db, paper_id)
    fields = payload.model_fields_set

    new_track_id = payload.track_id if "track_id" in fields else paper.track_id
    new_status = payload.status if "status" in fields else paper.status
    new_session_id = payload.session_id if "session_id" in fields else paper.session_id
    if fields & {"track_id", "status", "session_id"}:
        # required check 2, evaluated on the paper's state after the change
        rules.check_session_assignment(db, paper_id=paper_id, status=new_status,
                                       track_id=new_track_id, session_id=new_session_id)
        new_conference_id = rules.get_track(db, new_track_id).conference_id
        if new_conference_id != paper.track.conference_id:
            rules.check_existing_reviewers_in_pool(db, paper_id, new_conference_id)

    authors = keywords = None
    if "authors" in fields:
        authors = validate_authors(db, payload.authors)
        # required check 1 when the paper's authors change
        rules.check_new_authors_have_not_reviewed(db, paper_id, [a.author_id for a in authors])
    if "keywords" in fields:
        keywords = rules.clean_labels(payload.keywords, "keyword")

    for name in ("title", "abstract", "submission_date", "status", "track_id", "session_id"):
        if name in fields:
            setattr(paper, name, getattr(payload, name))
    db.flush()
    if authors is not None:
        replace_authors(db, paper_id, authors)
    if keywords is not None:
        replace_keywords(db, paper_id, keywords)
    db.commit()
    return paper_out(load_paper(db, paper_id))


@router.delete("/{paper_id}", response_model=Message,
               summary="Delete a paper (authorship, keywords, versions and reviews cascade)")
def delete_paper(paper_id: int, db: Session = Depends(get_db)):
    paper = load_paper(db, paper_id)
    removed = {"authorships": len(paper.authors), "keywords": len(paper.keywords),
               "versions": len(paper.versions), "reviews": len(paper.reviews)}
    title = paper.title
    db.execute(delete(Paper).where(Paper.paper_id == paper_id))
    db.commit()
    return Message(message=f"Paper {paper_id} ('{title}') deleted. Dependent rows were removed by "
                           "ON DELETE CASCADE.", details={"paper_id": paper_id, "cascaded": removed})


# --------------------------------------------------------------------------- versions

@router.get("/{paper_id}/versions", response_model=list[PaperVersionOut],
            summary="List a paper's versions, newest first")
def list_versions(paper_id: int, db: Session = Depends(get_db)):
    paper = load_paper(db, paper_id)
    return [PaperVersionOut(version_no=v.version_no, file_location=v.file_location,
                            uploaded_at=v.uploaded_at, change_note=v.change_note) for v in paper.versions]


@router.post("/{paper_id}/versions", response_model=PaperOut, status_code=201,
             summary="Add a version (defaults to the next version number)")
def add_version(paper_id: int, payload: PaperVersionIn, db: Session = Depends(get_db)):
    paper = load_paper(db, paper_id)
    current = max((v.version_no for v in paper.versions), default=0)
    # plain INSERT: a duplicate version_no is rejected by the primary key (paper_id, version_no)
    db.execute(insert(PaperVersion).values(
        paper_id=paper_id,
        version_no=payload.version_no if payload.version_no is not None else current + 1,
        file_location=payload.file_location, uploaded_at=payload.uploaded_at or now(),
        change_note=payload.change_note))
    db.commit()
    return paper_out(load_paper(db, paper_id))


@router.patch("/{paper_id}/versions/{version_no}", response_model=PaperOut, summary="Update a version")
def update_version(paper_id: int, version_no: int, payload: PaperVersionUpdate, db: Session = Depends(get_db)):
    reject_nulls(payload, ("file_location", "uploaded_at"))
    version = db.get(PaperVersion, (paper_id, version_no))
    if version is None:
        raise not_found("Version", f"{version_no} of paper {paper_id}")
    for name in payload.model_fields_set:
        setattr(version, name, getattr(payload, name))
    db.commit()
    return paper_out(load_paper(db, paper_id))


@router.delete("/{paper_id}/versions/{version_no}", response_model=PaperOut,
               summary="Delete a version (a paper keeps at least one)")
def delete_version(paper_id: int, version_no: int, db: Session = Depends(get_db)):
    paper = load_paper(db, paper_id)
    if db.get(PaperVersion, (paper_id, version_no)) is None:
        raise not_found("Version", f"{version_no} of paper {paper_id}")
    if len(paper.versions) == 1:
        raise rule_violation("version_required",
                             f"Version {version_no} is the only version of paper {paper_id}; "
                             "a paper must keep at least one version.")
    db.execute(delete(PaperVersion).where(PaperVersion.paper_id == paper_id,
                                          PaperVersion.version_no == version_no))
    db.commit()
    return paper_out(load_paper(db, paper_id))
