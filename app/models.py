"""SQLAlchemy ORM mappings of the tables created by sql/01_schema.sql.

The schema itself (keys, CHECK constraints, cascades) lives in the SQL script;
these classes only map onto it, so the database stays the single source of
truth for integrity rules.
"""

from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, Time
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# --------------------------------------------------------------------------- users

class AppUser(Base):
    __tablename__ = "app_user"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    given_name: Mapped[str] = mapped_column(String(100))
    surname: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254))
    affiliation: Mapped[str] = mapped_column(String(200))
    country: Mapped[str] = mapped_column(String(100))
    phone_number: Mapped[str] = mapped_column(String(20))

    author: Mapped[Author | None] = relationship(back_populates="user", viewonly=True)
    reviewer: Mapped[Reviewer | None] = relationship(back_populates="user", viewonly=True)

    @property
    def full_name(self) -> str:
        return f"{self.given_name} {self.surname}"


class Author(Base):
    __tablename__ = "author"

    author_id: Mapped[int] = mapped_column(ForeignKey("app_user.user_id", ondelete="CASCADE"), primary_key=True)
    orcid: Mapped[str | None] = mapped_column(String(19))

    user: Mapped[AppUser] = relationship(back_populates="author", viewonly=True)
    research_areas: Mapped[list[AuthorResearchArea]] = relationship(
        viewonly=True, order_by="AuthorResearchArea.area_label")


class AuthorResearchArea(Base):
    __tablename__ = "author_research_area"

    author_id: Mapped[int] = mapped_column(ForeignKey("author.author_id", ondelete="CASCADE"), primary_key=True)
    area_label: Mapped[str] = mapped_column(String(100), primary_key=True)


class Reviewer(Base):
    __tablename__ = "reviewer"

    reviewer_id: Mapped[int] = mapped_column(ForeignKey("app_user.user_id", ondelete="CASCADE"), primary_key=True)
    years_experience: Mapped[int] = mapped_column(Integer)

    user: Mapped[AppUser] = relationship(back_populates="reviewer", viewonly=True)
    expertise: Mapped[list[ReviewerExpertise]] = relationship(
        viewonly=True, order_by="ReviewerExpertise.area_label")
    pool_memberships: Mapped[list[ConferenceReviewer]] = relationship(
        viewonly=True, order_by="ConferenceReviewer.conference_id")


class ReviewerExpertise(Base):
    __tablename__ = "reviewer_expertise"

    reviewer_id: Mapped[int] = mapped_column(ForeignKey("reviewer.reviewer_id", ondelete="CASCADE"), primary_key=True)
    area_label: Mapped[str] = mapped_column(String(100), primary_key=True)


# --------------------------------------------------------------------------- conferences

class Conference(Base):
    __tablename__ = "conference"

    conference_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    acronym: Mapped[str] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(Text)
    city: Mapped[str] = mapped_column(String(100))
    country: Mapped[str] = mapped_column(String(100))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    submission_deadline: Mapped[date] = mapped_column(Date)
    review_deadline: Mapped[date] = mapped_column(Date)

    hosts: Mapped[list[ConferenceHost]] = relationship(viewonly=True, order_by="ConferenceHost.host_name")
    tracks: Mapped[list[Track]] = relationship(viewonly=True, order_by="Track.track_id")
    sessions: Mapped[list[ConferenceSession]] = relationship(viewonly=True, order_by="ConferenceSession.session_id")
    pool: Mapped[list[ConferenceReviewer]] = relationship(viewonly=True, order_by="ConferenceReviewer.reviewer_id")


class ConferenceHost(Base):
    __tablename__ = "conference_host"

    conference_id: Mapped[int] = mapped_column(ForeignKey("conference.conference_id", ondelete="CASCADE"), primary_key=True)
    host_name: Mapped[str] = mapped_column(String(200), primary_key=True)


class ConferenceReviewer(Base):
    __tablename__ = "conference_reviewer"

    conference_id: Mapped[int] = mapped_column(ForeignKey("conference.conference_id", ondelete="CASCADE"), primary_key=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("reviewer.reviewer_id", ondelete="CASCADE"), primary_key=True)

    reviewer: Mapped[Reviewer] = relationship(viewonly=True)
    conference: Mapped[Conference] = relationship(viewonly=True)


class Track(Base):
    __tablename__ = "track"

    track_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conference_id: Mapped[int] = mapped_column(ForeignKey("conference.conference_id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    research_area: Mapped[str] = mapped_column(String(100))
    coordinator_id: Mapped[int] = mapped_column(ForeignKey("reviewer.reviewer_id"))

    conference: Mapped[Conference] = relationship(viewonly=True)
    coordinator: Mapped[Reviewer] = relationship(viewonly=True)


class ConferenceSession(Base):
    __tablename__ = "conference_session"

    session_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conference_id: Mapped[int] = mapped_column(ForeignKey("conference.conference_id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
    session_date: Mapped[date] = mapped_column(Date)
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    room_label: Mapped[str] = mapped_column(String(50))
    chair_id: Mapped[int] = mapped_column(ForeignKey("reviewer.reviewer_id"))

    conference: Mapped[Conference] = relationship(viewonly=True)
    chair: Mapped[Reviewer] = relationship(viewonly=True)
    papers: Mapped[list[Paper]] = relationship(viewonly=True, order_by="Paper.paper_id")


# --------------------------------------------------------------------------- papers

class Paper(Base):
    __tablename__ = "paper"

    paper_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    track_id: Mapped[int] = mapped_column(ForeignKey("track.track_id"))
    title: Mapped[str] = mapped_column(String(300))
    abstract: Mapped[str] = mapped_column(Text)
    submission_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20))
    session_id: Mapped[int | None] = mapped_column(ForeignKey("conference_session.session_id", ondelete="SET NULL"))

    track: Mapped[Track] = relationship(viewonly=True)
    session: Mapped[ConferenceSession | None] = relationship(viewonly=True)
    authors: Mapped[list[PaperAuthor]] = relationship(viewonly=True, order_by="PaperAuthor.author_position")
    keywords: Mapped[list[PaperKeyword]] = relationship(viewonly=True, order_by="PaperKeyword.keyword")
    versions: Mapped[list[PaperVersion]] = relationship(viewonly=True, order_by="PaperVersion.version_no.desc()")
    reviews: Mapped[list[Review]] = relationship(viewonly=True, order_by="Review.review_id")


class PaperKeyword(Base):
    __tablename__ = "paper_keyword"

    paper_id: Mapped[int] = mapped_column(ForeignKey("paper.paper_id", ondelete="CASCADE"), primary_key=True)
    keyword: Mapped[str] = mapped_column(String(100), primary_key=True)


class PaperAuthor(Base):
    __tablename__ = "paper_author"

    paper_id: Mapped[int] = mapped_column(ForeignKey("paper.paper_id", ondelete="CASCADE"), primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("author.author_id"), primary_key=True)
    author_position: Mapped[int] = mapped_column(Integer)
    is_corresponding: Mapped[bool] = mapped_column(Boolean)

    author: Mapped[Author] = relationship(viewonly=True)


class PaperVersion(Base):
    __tablename__ = "paper_version"

    paper_id: Mapped[int] = mapped_column(ForeignKey("paper.paper_id", ondelete="CASCADE"), primary_key=True)
    version_no: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_location: Mapped[str] = mapped_column(String(500))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime)
    change_note: Mapped[str | None] = mapped_column(Text)


class Review(Base):
    __tablename__ = "review"

    review_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    paper_id: Mapped[int] = mapped_column(ForeignKey("paper.paper_id", ondelete="CASCADE"))
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("reviewer.reviewer_id"))
    overall_score: Mapped[int] = mapped_column(Integer)
    recommendation: Mapped[str] = mapped_column(String(10))
    comments_for_authors: Mapped[str] = mapped_column(Text)
    confidential_comments: Mapped[str | None] = mapped_column(Text)
    review_submission_date: Mapped[date] = mapped_column(Date)

    paper: Mapped[Paper] = relationship(viewonly=True)
    reviewer: Mapped[Reviewer] = relationship(viewonly=True)
