"""CRUD for users, including their author and reviewer profiles (the user workflow)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Body, Depends
from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session, selectinload

from .. import rules
from ..database import get_db
from ..errors import not_found, rule_violation
from ..models import (AppUser, Author, AuthorResearchArea, ConferenceReviewer, PaperAuthor, Review,
                      Reviewer, ReviewerExpertise)
from ..schemas import (ERROR_RESPONSES, AuthorProfileIn, AuthorProfileOut, Message, ReviewerProfileIn,
                       ReviewerProfileOut, UserCreate, UserOut, UserUpdate)
from .common import normalize_email, normalize_phone, reject_nulls

router = APIRouter(prefix="/users", tags=["users"], responses=ERROR_RESPONSES)

USER_FIELDS = ("given_name", "surname", "email", "affiliation", "country", "phone_number")

CREATE_EXAMPLES = {
    "author_and_reviewer": {
        "summary": "Valid: new user with both roles",
        "value": UserCreate.model_config["json_schema_extra"]["examples"][0],
    },
    "author_only": {
        "summary": "Valid: author-only user",
        "value": {"given_name": "Daniyar", "surname": "Omarov", "email": "daniyar.omarov@example.com",
                  "affiliation": "Caspian Polytechnic", "country": "Kazakhstan",
                  "phone_number": "+7 701 000 0014",
                  "author": {"orcid": "0000-0002-1825-0097", "research_areas": ["Data Engineering"]}},
    },
    "no_role": {
        "summary": "Rejected: user without any role",
        "value": {"given_name": "No", "surname": "Role", "email": "no.role@example.com",
                  "affiliation": "Nowhere", "country": "Kazakhstan", "phone_number": "+77010000015"},
    },
    "duplicate_email": {
        "summary": "Rejected: duplicate email (UNIQUE, case-insensitive)",
        "value": {"given_name": "Arman", "surname": "Copy", "email": "ARMAN.ARMANOV@example.com",
                  "affiliation": "Astana Tech Institute", "country": "Kazakhstan",
                  "phone_number": "+77010000016",
                  "reviewer": {"years_experience": 1, "expertise": ["Databases"]}},
    },
    "negative_experience": {
        "summary": "Rejected: negative years_experience (CHECK)",
        "value": {"given_name": "Negative", "surname": "Years", "email": "negative.years@example.com",
                  "affiliation": "Steppe University", "country": "Kazakhstan",
                  "phone_number": "+77010000017",
                  "reviewer": {"years_experience": -2, "expertise": ["Databases"]}},
    },
}

UPDATE_EXAMPLES = {
    "phone": {"summary": "Valid: change the phone number (e.g. user_id 1)",
              "value": {"phone_number": "+77773414141"}},
    "add_reviewer_role": {
        "summary": "Valid: give author-only user 5 a reviewer role (use user_id 5)",
        "value": {"reviewer": {"years_experience": 2, "expertise": ["Databases"], "pool_conference_ids": [1]}},
    },
    "remove_author_role_in_use": {
        "summary": "Rejected: remove the author role of user 1, who authored papers (use user_id 1)",
        "value": {"author": None},
    },
}


# --------------------------------------------------------------------------- helpers

def load_user(db: Session, user_id: int) -> AppUser:
    user = db.get(AppUser, user_id)
    if user is None:
        raise not_found("User", user_id)
    return user


def user_out(db: Session, user: AppUser) -> UserOut:
    author = None
    if user.author is not None:
        paper_ids = db.scalars(select(PaperAuthor.paper_id).where(PaperAuthor.author_id == user.user_id)
                               .order_by(PaperAuthor.paper_id)).all()
        author = AuthorProfileOut(orcid=user.author.orcid,
                                  research_areas=[a.area_label for a in user.author.research_areas],
                                  paper_ids=list(paper_ids))
    reviewer = None
    if user.reviewer is not None:
        review_ids = db.scalars(select(Review.review_id).where(Review.reviewer_id == user.user_id)
                                .order_by(Review.review_id)).all()
        reviewer = ReviewerProfileOut(years_experience=user.reviewer.years_experience,
                                      expertise=[e.area_label for e in user.reviewer.expertise],
                                      pool_conference_ids=[m.conference_id for m in user.reviewer.pool_memberships],
                                      review_ids=list(review_ids))
    roles = [name for name, profile in (("author", author), ("reviewer", reviewer)) if profile]
    return UserOut(user_id=user.user_id, given_name=user.given_name, surname=user.surname,
                   full_name=user.full_name, email=user.email, affiliation=user.affiliation,
                   country=user.country, phone_number=user.phone_number, roles=roles,
                   author=author, reviewer=reviewer)


def write_author_profile(db: Session, user_id: int, profile: AuthorProfileIn, exists: bool) -> None:
    areas = rules.clean_labels(profile.research_areas, "research area")
    orcid = profile.orcid.strip() if profile.orcid and profile.orcid.strip() else None
    if exists:
        db.execute(update(Author).where(Author.author_id == user_id).values(orcid=orcid))
    else:
        db.execute(insert(Author).values(author_id=user_id, orcid=orcid))
    db.execute(delete(AuthorResearchArea).where(AuthorResearchArea.author_id == user_id))
    db.execute(insert(AuthorResearchArea), [{"author_id": user_id, "area_label": a} for a in areas])


def write_reviewer_profile(db: Session, user_id: int, profile: ReviewerProfileIn, exists: bool) -> None:
    expertise = rules.clean_labels(profile.expertise, "expertise label")
    wanted_pool = set(profile.pool_conference_ids)
    rules.check_conferences_exist(db, wanted_pool)
    if exists:
        current_pool = set(db.scalars(select(ConferenceReviewer.conference_id)
                                      .where(ConferenceReviewer.reviewer_id == user_id)).all())
        rules.check_pool_removal(db, user_id, current_pool - wanted_pool)
        db.execute(update(Reviewer).where(Reviewer.reviewer_id == user_id)
                   .values(years_experience=profile.years_experience))
    else:
        current_pool = set()
        db.execute(insert(Reviewer).values(reviewer_id=user_id, years_experience=profile.years_experience))
    db.execute(delete(ReviewerExpertise).where(ReviewerExpertise.reviewer_id == user_id))
    db.execute(insert(ReviewerExpertise), [{"reviewer_id": user_id, "area_label": e} for e in expertise])
    # pool memberships: only touch the rows that change (kept rows may be referenced
    # by the composite foreign keys of tracks and sessions)
    if removed := current_pool - wanted_pool:
        db.execute(delete(ConferenceReviewer).where(ConferenceReviewer.reviewer_id == user_id,
                                                    ConferenceReviewer.conference_id.in_(removed)))
    if added := wanted_pool - current_pool:
        db.execute(insert(ConferenceReviewer),
                   [{"conference_id": c, "reviewer_id": user_id} for c in sorted(added)])


# --------------------------------------------------------------------------- endpoints

@router.get("", response_model=list[UserOut], summary="List users")
def list_users(role: Literal["author", "reviewer"] | None = None, db: Session = Depends(get_db)):
    query = (select(AppUser).order_by(AppUser.user_id)
             .options(selectinload(AppUser.author).selectinload(Author.research_areas),
                      selectinload(AppUser.reviewer).selectinload(Reviewer.expertise),
                      selectinload(AppUser.reviewer).selectinload(Reviewer.pool_memberships)))
    if role == "author":
        query = query.join(Author, Author.author_id == AppUser.user_id)
    elif role == "reviewer":
        query = query.join(Reviewer, Reviewer.reviewer_id == AppUser.user_id)
    return [user_out(db, user) for user in db.scalars(query).all()]


@router.get("/{user_id}", response_model=UserOut, summary="Get one user with profiles")
def get_user(user_id: int, db: Session = Depends(get_db)):
    return user_out(db, load_user(db, user_id))


@router.post("", response_model=UserOut, status_code=201,
             summary="Create a user with an author and/or reviewer profile")
def create_user(payload: UserCreate = Body(openapi_examples=CREATE_EXAMPLES), db: Session = Depends(get_db)):
    rules.require_a_role(payload.author is not None, payload.reviewer is not None)
    user = AppUser(given_name=payload.given_name, surname=payload.surname,
                   email=normalize_email(payload.email), affiliation=payload.affiliation,
                   country=payload.country, phone_number=normalize_phone(payload.phone_number))
    db.add(user)
    db.flush()  # INSERT ... RETURNING user_id
    if payload.author is not None:
        write_author_profile(db, user.user_id, payload.author, exists=False)
    if payload.reviewer is not None:
        write_reviewer_profile(db, user.user_id, payload.reviewer, exists=False)
    db.commit()  # user, role rows, labels and pool memberships in one transaction
    return user_out(db, load_user(db, user.user_id))


@router.patch("/{user_id}", response_model=UserOut, summary="Update a user and/or their profiles")
def update_user(user_id: int, payload: UserUpdate = Body(openapi_examples=UPDATE_EXAMPLES),
                db: Session = Depends(get_db)):
    reject_nulls(payload, USER_FIELDS)
    user = load_user(db, user_id)
    fields = payload.model_fields_set
    for name in ("given_name", "surname", "affiliation", "country"):
        if name in fields:
            setattr(user, name, getattr(payload, name))
    if "email" in fields:
        user.email = normalize_email(payload.email)
    if "phone_number" in fields:
        user.phone_number = normalize_phone(payload.phone_number)

    has_author = user.author is not None
    has_reviewer = user.reviewer is not None
    if "author" in fields:
        if payload.author is None:
            if has_author:
                rules.check_can_remove_author_role(db, user_id)
                db.execute(delete(Author).where(Author.author_id == user_id))
            has_author = False
        else:
            write_author_profile(db, user_id, payload.author, exists=has_author)
            has_author = True
    if "reviewer" in fields:
        if payload.reviewer is None:
            if has_reviewer:
                rules.check_can_remove_reviewer_role(db, user_id)
                db.execute(delete(Reviewer).where(Reviewer.reviewer_id == user_id))
            has_reviewer = False
        else:
            write_reviewer_profile(db, user_id, payload.reviewer, exists=has_reviewer)
            has_reviewer = True
    rules.require_a_role(has_author, has_reviewer)
    db.commit()
    return user_out(db, load_user(db, user_id))


@router.delete("/{user_id}", response_model=Message, summary="Delete a user")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = load_user(db, user_id)
    problems = []
    papers = db.scalars(select(PaperAuthor.paper_id).where(PaperAuthor.author_id == user_id)
                        .order_by(PaperAuthor.paper_id)).all()
    if papers:
        problems.append(f"authored paper(s) {list(papers)}")
    problems += rules.reviewer_commitments(db, user_id)
    if problems:
        raise rule_violation(
            "user_in_use",
            f"Cannot delete user {user_id} ({user.full_name}): they {'; '.join(problems)}. "
            "Deletion of referenced users is rejected; reassign or delete those records first.")
    name = user.full_name
    roles = [r for r, p in (("author", user.author), ("reviewer", user.reviewer)) if p is not None]
    db.execute(delete(AppUser).where(AppUser.user_id == user_id))
    db.commit()
    return Message(message=f"User {user_id} ({name}) deleted. Role profiles, labels and pool "
                           "memberships were removed by ON DELETE CASCADE.",
                   details={"user_id": user_id, "removed_roles": roles})
