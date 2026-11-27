"""Application-level checks.

Required checks (Assignment 3, Part 1):
  1. check_not_self_review / check_new_authors_have_not_reviewed
  2. check_session_assignment / check_session_conference_change

Optional Assignment 1 business rules enforced by the application are grouped
at the bottom of the file.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from .errors import bad_request, not_found, rule_violation
from .models import (AppUser, Author, Conference, ConferenceReviewer, ConferenceSession, Paper,
                     PaperAuthor, Review, Reviewer, Track)
from .schemas import PaperAuthorIn, PaperVersionIn

SCHEDULABLE_STATUS = "accepted"


def _name(db: Session, user_id: int) -> str:
    user = db.get(AppUser, user_id)
    return user.full_name if user else f"user {user_id}"


# =========================================================================
# Required check 1: no self-reviews
# =========================================================================

def check_not_self_review(db: Session, paper_id: int, reviewer_id: int) -> None:
    """Reject a review whose reviewer is an author of the paper (on review save)."""
    authored = db.scalar(select(PaperAuthor.author_id)
                         .where(PaperAuthor.paper_id == paper_id,
                                PaperAuthor.author_id == reviewer_id))
    if authored is not None:
        raise rule_violation(
            "self_review_rejected",
            f"Self-review rejected: reviewer {reviewer_id} ({_name(db, reviewer_id)}) is an author "
            f"of paper {paper_id}. A reviewer cannot review a paper they authored.",
            paper_id=paper_id, reviewer_id=reviewer_id)


def check_new_authors_have_not_reviewed(db: Session, paper_id: int, author_ids: Iterable[int]) -> None:
    """Reject an authorship change that would make an existing reviewer of the paper its author."""
    ids = list(author_ids)
    if not ids:
        return
    clashes = db.execute(select(Review.review_id, Review.reviewer_id)
                         .where(Review.paper_id == paper_id, Review.reviewer_id.in_(ids))
                         .order_by(Review.review_id)).all()
    if clashes:
        who = ", ".join(f"user {c.reviewer_id} ({_name(db, c.reviewer_id)}, review {c.review_id})"
                        for c in clashes)
        raise rule_violation(
            "self_review_rejected",
            f"Authorship change rejected: {who} already reviewed paper {paper_id}. "
            "A paper's reviewer cannot also be one of its authors.",
            paper_id=paper_id, conflicting_reviewer_ids=[c.reviewer_id for c in clashes])


# =========================================================================
# Required check 2: valid session assignments
# =========================================================================

def get_track(db: Session, track_id: int) -> Track:
    track = db.get(Track, track_id)
    if track is None:
        raise bad_request(f"Track {track_id} does not exist.")
    return track


def get_session(db: Session, session_id: int) -> ConferenceSession:
    session = db.get(ConferenceSession, session_id)
    if session is None:
        raise bad_request(f"Session {session_id} does not exist.")
    return session


def check_session_assignment(db: Session, *, paper_id: int | None, status: str,
                             track_id: int, session_id: int | None) -> None:
    """A scheduled paper must be accepted, and its track and session must belong to
    the same conference. Called with the paper's state *after* the requested change,
    so it covers new assignments as well as changes of status or track."""
    track = get_track(db, track_id)
    if session_id is None:
        return
    session = get_session(db, session_id)
    label = f"paper {paper_id}" if paper_id is not None else "the new paper"
    problems = []
    if status != SCHEDULABLE_STATUS:
        problems.append(f"its status would be '{status}' but only accepted papers can be scheduled")
    if session.conference_id != track.conference_id:
        problems.append(
            f"session {session_id} belongs to conference {session.conference_id} "
            f"({session.conference.acronym}) while its track {track_id} belongs to conference "
            f"{track.conference_id} ({track.conference.acronym})")
    if problems:
        raise rule_violation(
            "invalid_session_assignment",
            f"Invalid session assignment for {label} in session {session_id}: "
            + "; ".join(problems) + ". Change rejected.",
            paper_id=paper_id, session_id=session_id)


def check_session_conference_change(db: Session, session_id: int, new_conference_id: int) -> None:
    """Reject moving a session to another conference while it holds papers from the old one."""
    clashes = db.execute(select(Paper.paper_id, Track.conference_id)
                         .join(Track, Track.track_id == Paper.track_id)
                         .where(Paper.session_id == session_id,
                                Track.conference_id != new_conference_id)
                         .order_by(Paper.paper_id)).all()
    if clashes:
        raise rule_violation(
            "invalid_session_assignment",
            f"Cannot move session {session_id} to conference {new_conference_id}: assigned paper(s) "
            f"{[c.paper_id for c in clashes]} belong to tracks of conference {clashes[0].conference_id}. "
            "Unassign those papers first.",
            session_id=session_id, paper_ids=[c.paper_id for c in clashes])


# =========================================================================
# Optional Assignment 1 business rules enforced by the application
# =========================================================================

def clean_labels(labels: Sequence[str] | None, what: str) -> list[str]:
    """Strip, de-duplicate and require at least one label (required child records)."""
    cleaned: list[str] = []
    for label in labels or []:
        label = label.strip()
        if label and label not in cleaned:
            cleaned.append(label)
    if not cleaned:
        raise bad_request(f"At least one {what} is required.")
    return cleaned


def require_a_role(has_author: bool, has_reviewer: bool) -> None:
    if not (has_author or has_reviewer):
        raise rule_violation("role_required",
                             "Every user must have an author role, a reviewer role, or both.")


def check_author_list(authors: Sequence[PaperAuthorIn] | None) -> None:
    """At least one author, no duplicates, distinct positions, exactly one corresponding author."""
    if not authors:
        raise bad_request("A paper needs at least one author.")
    ids = [a.author_id for a in authors]
    if len(set(ids)) != len(ids):
        raise bad_request("The same author is listed more than once.")
    positions = [a.author_position for a in authors]
    if len(set(positions)) != len(positions):
        raise bad_request("author_position values must be unique within the paper.")
    corresponding = sum(1 for a in authors if a.is_corresponding)
    if corresponding != 1:
        raise rule_violation("corresponding_author_required",
                             f"A paper must have exactly one corresponding author (got {corresponding}).")


def check_version_list(versions: Sequence[PaperVersionIn] | None) -> None:
    if not versions:
        raise bad_request("A paper needs at least one version (file location).")
    numbers = [v.version_no for v in versions if v.version_no is not None]
    if len(set(numbers)) != len(numbers):
        raise bad_request("version_no values must be unique within the paper.")


def check_reviewer_in_pool(db: Session, paper_id: int, reviewer_id: int) -> None:
    """A review is written by a member of the reviewer pool of the paper's conference."""
    paper = db.get(Paper, paper_id)
    if paper is None:
        raise not_found("Paper", paper_id)
    if db.get(Reviewer, reviewer_id) is None:
        raise bad_request(f"User {reviewer_id} does not have a reviewer profile.")
    conference_id = paper.track.conference_id
    in_pool = db.get(ConferenceReviewer, (conference_id, reviewer_id))
    if in_pool is None:
        raise rule_violation(
            "reviewer_not_in_pool",
            f"Reviewer {reviewer_id} ({_name(db, reviewer_id)}) is not in the reviewer pool of "
            f"conference {conference_id} ({paper.track.conference.acronym}), which paper {paper_id} "
            "belongs to. Add the conference to the reviewer's pool_conference_ids first.")


def check_existing_reviewers_in_pool(db: Session, paper_id: int, new_conference_id: int) -> None:
    """When a paper moves to a track of another conference, its reviewers must be in that pool."""
    outside = db.execute(
        select(Review.reviewer_id)
        .where(Review.paper_id == paper_id,
               ~select(ConferenceReviewer.reviewer_id)
               .where(ConferenceReviewer.conference_id == new_conference_id,
                      ConferenceReviewer.reviewer_id == Review.reviewer_id).exists())
    ).scalars().all()
    if outside:
        raise rule_violation(
            "reviewer_not_in_pool",
            f"Paper {paper_id} cannot move to conference {new_conference_id}: its reviewer(s) "
            f"{list(outside)} are not in that conference's reviewer pool.")


def check_session_date(db: Session, conference_id: int, session_date: date) -> None:
    conference = db.get(Conference, conference_id)
    if conference is None:
        raise bad_request(f"Conference {conference_id} does not exist.")
    if not conference.start_date <= session_date <= conference.end_date:
        raise rule_violation(
            "session_date_outside_conference",
            f"session_date {session_date} is outside conference {conference_id} "
            f"({conference.start_date} to {conference.end_date}).")


def check_chair_in_pool(db: Session, conference_id: int, chair_id: int) -> None:
    if db.get(Reviewer, chair_id) is None:
        raise bad_request(f"chair_id {chair_id} is not a reviewer.")
    if db.get(ConferenceReviewer, (conference_id, chair_id)) is None:
        raise rule_violation(
            "chair_not_in_pool",
            f"Reviewer {chair_id} ({_name(db, chair_id)}) is not in the reviewer pool of "
            f"conference {conference_id}, so they cannot chair its sessions.")


def check_can_remove_author_role(db: Session, user_id: int) -> None:
    papers = db.scalars(select(PaperAuthor.paper_id).where(PaperAuthor.author_id == user_id)
                        .order_by(PaperAuthor.paper_id)).all()
    if papers:
        raise rule_violation("role_in_use",
                             f"User {user_id} is an author of paper(s) {list(papers)}; "
                             "remove the authorships before removing the author role.")


def reviewer_commitments(db: Session, user_id: int, conference_ids: Iterable[int] | None = None) -> list[str]:
    """Describe what ties a reviewer to conferences (reviews, tracks coordinated, sessions chaired)."""
    conf_filter = list(conference_ids) if conference_ids is not None else None
    reviews_q = (select(Review.review_id).join(Paper, Paper.paper_id == Review.paper_id)
                 .join(Track, Track.track_id == Paper.track_id).where(Review.reviewer_id == user_id))
    tracks_q = select(Track.track_id).where(Track.coordinator_id == user_id)
    sessions_q = select(ConferenceSession.session_id).where(ConferenceSession.chair_id == user_id)
    if conf_filter is not None:
        reviews_q = reviews_q.where(Track.conference_id.in_(conf_filter))
        tracks_q = tracks_q.where(Track.conference_id.in_(conf_filter))
        sessions_q = sessions_q.where(ConferenceSession.conference_id.in_(conf_filter))
    problems = []
    if reviews := db.scalars(reviews_q.order_by(Review.review_id)).all():
        problems.append(f"wrote review(s) {list(reviews)}")
    if tracks := db.scalars(tracks_q.order_by(Track.track_id)).all():
        problems.append(f"coordinates track(s) {list(tracks)}")
    if sessions := db.scalars(sessions_q.order_by(ConferenceSession.session_id)).all():
        problems.append(f"chairs session(s) {list(sessions)}")
    return problems


def check_can_remove_reviewer_role(db: Session, user_id: int) -> None:
    if problems := reviewer_commitments(db, user_id):
        raise rule_violation("role_in_use",
                             f"User {user_id} {', '.join(problems)}; "
                             "reassign or delete those records before removing the reviewer role.")


def check_pool_removal(db: Session, user_id: int, removed_conference_ids: set[int]) -> None:
    if removed_conference_ids and (problems := reviewer_commitments(db, user_id, removed_conference_ids)):
        raise rule_violation("pool_membership_in_use",
                             f"Reviewer {user_id} cannot leave the pool of conference(s) "
                             f"{sorted(removed_conference_ids)}: they {', '.join(problems)} there.")


def check_conferences_exist(db: Session, conference_ids: Iterable[int]) -> None:
    for cid in conference_ids:
        if db.get(Conference, cid) is None:
            raise bad_request(f"Conference {cid} does not exist.")


def check_author_ids_exist(db: Session, author_ids: Iterable[int]) -> None:
    missing = [aid for aid in author_ids if db.get(Author, aid) is None]
    if missing:
        raise bad_request(f"User(s) {missing} do not have an author profile, so they cannot be paper authors.")
