"""Request and response models (Pydantic).

Value rules such as score ranges, allowed statuses or positive version numbers
are deliberately *not* duplicated here: they are enforced by the database CHECK
constraints and reported back by the error handlers, so the database remains
the single place where integrity rules live.
"""

from __future__ import annotations

from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field

# --------------------------------------------------------------------------- users


class AuthorProfileIn(BaseModel):
    orcid: str | None = Field(None, description="Optional ORCID, e.g. 0000-0002-1825-0097")
    research_areas: list[str] = Field(..., description="At least one research area label")


class ReviewerProfileIn(BaseModel):
    years_experience: int = Field(..., description="Years of reviewing experience (>= 0)")
    expertise: list[str] = Field(..., description="At least one expertise label")
    pool_conference_ids: list[int] = Field(
        default_factory=list, description="Conferences whose reviewer pool includes this reviewer")


class UserCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "given_name": "Aruzhan", "surname": "Nurlybekova", "email": "aruzhan.nurlybekova@example.com",
        "affiliation": "Steppe University", "country": "Kazakhstan", "phone_number": "+77010000013",
        "author": {"orcid": None, "research_areas": ["Databases"]},
        "reviewer": {"years_experience": 3, "expertise": ["Databases"], "pool_conference_ids": [1]},
    }]})

    given_name: str
    surname: str
    email: str
    affiliation: str
    country: str
    phone_number: str
    author: AuthorProfileIn | None = Field(None, description="Author profile (author role)")
    reviewer: ReviewerProfileIn | None = Field(None, description="Reviewer profile (reviewer role)")


class UserUpdate(BaseModel):
    """Partial update. For `author` / `reviewer`: omit = unchanged, null = remove the role,
    object = add the role or replace the whole profile."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"phone_number": "+77019998877"}]})

    given_name: str | None = None
    surname: str | None = None
    email: str | None = None
    affiliation: str | None = None
    country: str | None = None
    phone_number: str | None = None
    author: AuthorProfileIn | None = None
    reviewer: ReviewerProfileIn | None = None


class AuthorProfileOut(BaseModel):
    orcid: str | None
    research_areas: list[str]
    paper_ids: list[int]


class ReviewerProfileOut(BaseModel):
    years_experience: int
    expertise: list[str]
    pool_conference_ids: list[int]
    review_ids: list[int]


class UserOut(BaseModel):
    user_id: int
    given_name: str
    surname: str
    full_name: str
    email: str
    affiliation: str
    country: str
    phone_number: str
    roles: list[str]
    author: AuthorProfileOut | None
    reviewer: ReviewerProfileOut | None


# --------------------------------------------------------------------------- papers


class PaperAuthorIn(BaseModel):
    author_id: int
    author_position: int
    is_corresponding: bool = False


class PaperVersionIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "file_location": "storage/papers/P0004/v2.pdf", "change_note": "Camera-ready version"}]})

    version_no: int | None = Field(None, description="Defaults to the next number after the current version")
    file_location: str
    uploaded_at: datetime | None = Field(None, description="Defaults to now")
    change_note: str | None = None


class PaperVersionUpdate(BaseModel):
    file_location: str | None = None
    uploaded_at: datetime | None = None
    change_note: str | None = None


class PaperCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "track_id": 3,
        "title": "Differentially Private Query Answering over Relational Data",
        "abstract": "We answer aggregate SQL queries under differential privacy with tight error bounds.",
        "status": "submitted",
        "authors": [{"author_id": 5, "author_position": 1, "is_corresponding": True},
                    {"author_id": 6, "author_position": 2, "is_corresponding": False}],
        "keywords": ["differential privacy", "query answering"],
        "versions": [{"version_no": 1, "file_location": "storage/papers/new/v1.pdf",
                      "change_note": "Initial submission"}],
    }]})

    track_id: int
    title: str
    abstract: str
    submission_date: date | None = Field(None, description="Defaults to today")
    status: str = Field("submitted", description="submitted | under review | accepted | rejected | withdrawn")
    session_id: int | None = Field(None, description="Only accepted papers may be scheduled")
    authors: list[PaperAuthorIn] = Field(..., description="Exactly one corresponding author")
    keywords: list[str] = Field(..., description="At least one keyword")
    versions: list[PaperVersionIn] = Field(..., description="At least one version (file location)")


class PaperUpdate(BaseModel):
    """Partial update. `authors` and `keywords`, when given, replace the whole list.
    `session_id: null` removes the paper from its session."""

    track_id: int | None = None
    title: str | None = None
    abstract: str | None = None
    submission_date: date | None = None
    status: str | None = None
    session_id: int | None = None
    authors: list[PaperAuthorIn] | None = None
    keywords: list[str] | None = None


class TrackBrief(BaseModel):
    track_id: int
    name: str
    conference_id: int
    conference_acronym: str


class SessionBrief(BaseModel):
    session_id: int
    title: str
    conference_id: int
    session_date: date
    start_time: time
    end_time: time
    room_label: str


class PaperAuthorOut(BaseModel):
    author_id: int
    full_name: str
    email: str
    author_position: int
    is_corresponding: bool


class PaperVersionOut(BaseModel):
    version_no: int
    file_location: str
    uploaded_at: datetime
    change_note: str | None


class ReviewBrief(BaseModel):
    review_id: int
    reviewer_id: int
    reviewer_name: str
    overall_score: int
    recommendation: str


class PaperOut(BaseModel):
    paper_id: int
    title: str
    abstract: str
    submission_date: date
    status: str
    track: TrackBrief
    session: SessionBrief | None
    current_version_no: int | None
    authors: list[PaperAuthorOut]
    keywords: list[str]
    versions: list[PaperVersionOut]
    reviews: list[ReviewBrief]


class PaperSummary(BaseModel):
    paper_id: int
    title: str
    status: str
    track_id: int
    conference_id: int
    session_id: int | None
    corresponding_author: str | None


# --------------------------------------------------------------------------- reviews


class ReviewCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "paper_id": 4, "reviewer_id": 3, "overall_score": 4, "recommendation": "accept",
        "comments_for_authors": "Well-designed benchmark with clear methodology.",
        "confidential_comments": None,
    }]})

    paper_id: int
    reviewer_id: int
    overall_score: int = Field(..., description="Integer 1-5 (checked by the database)")
    recommendation: str = Field(..., description="'accept' or 'reject' (checked by the database)")
    comments_for_authors: str
    confidential_comments: str | None = None
    review_submission_date: date | None = Field(None, description="Defaults to today")


class ReviewUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"overall_score": 3}]})

    paper_id: int | None = None
    reviewer_id: int | None = None
    overall_score: int | None = None
    recommendation: str | None = None
    comments_for_authors: str | None = None
    confidential_comments: str | None = None
    review_submission_date: date | None = None


class ReviewOut(BaseModel):
    review_id: int
    paper_id: int
    paper_title: str
    reviewer_id: int
    reviewer_name: str
    overall_score: int
    recommendation: str
    comments_for_authors: str
    confidential_comments: str | None
    review_submission_date: date


# --------------------------------------------------------------------------- sessions


class SessionCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "conference_id": 1, "title": "Privacy and Security", "session_date": "2027-06-16",
        "start_time": "15:00:00", "end_time": "16:30:00", "room_label": "Room 102", "chair_id": 3,
    }]})

    conference_id: int
    title: str
    session_date: date
    start_time: time
    end_time: time
    room_label: str
    chair_id: int = Field(..., description="A reviewer in the conference's reviewer pool")


class SessionUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"room_label": "Hall C"}]})

    conference_id: int | None = None
    title: str | None = None
    session_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    room_label: str | None = None
    chair_id: int | None = None


class ScheduledPaper(BaseModel):
    paper_id: int
    title: str
    status: str
    track_id: int


class SessionOut(BaseModel):
    session_id: int
    conference_id: int
    conference_acronym: str
    title: str
    session_date: date
    start_time: time
    end_time: time
    room_label: str
    chair_id: int
    chair_name: str
    papers: list[ScheduledPaper]


# --------------------------------------------------------------------------- reference data


class PoolMember(BaseModel):
    reviewer_id: int
    full_name: str
    years_experience: int
    expertise: list[str]


class TrackOut(BaseModel):
    track_id: int
    conference_id: int
    name: str
    description: str
    research_area: str
    coordinator_id: int
    coordinator_name: str
    paper_count: int


class ConferenceOut(BaseModel):
    conference_id: int
    name: str
    acronym: str
    description: str
    city: str
    country: str
    start_date: date
    end_date: date
    submission_deadline: date
    review_deadline: date
    host_institutions: list[str]
    tracks: list[TrackOut]
    session_ids: list[int]
    reviewer_pool: list[PoolMember]


class Labels(BaseModel):
    research_areas: list[str]
    expertise: list[str]
    keywords: list[str]
    paper_statuses: list[str]
    recommendations: list[str]


class Message(BaseModel):
    message: str
    details: dict = Field(default_factory=dict)


class ErrorOut(BaseModel):
    """Body of every rejected request (extra keys such as paper_id may be added)."""

    model_config = ConfigDict(extra="allow")

    error: str = Field(..., examples=["self_review_rejected"])
    detail: str
    constraint: str | None = Field(None, description="Violated database constraint, if any")


ERROR_RESPONSES = {
    404: {"model": ErrorOut, "description": "Record not found"},
    409: {"model": ErrorOut, "description": "Rejected by a business rule, a UNIQUE or a FOREIGN KEY constraint"},
}
