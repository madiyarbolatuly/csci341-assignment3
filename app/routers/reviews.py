"""CRUD for completed reviews."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Body, Depends
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .. import rules
from ..database import get_db
from ..errors import bad_request, not_found
from ..models import Paper, Review, Reviewer
from ..schemas import ERROR_RESPONSES, Message, ReviewCreate, ReviewOut, ReviewUpdate
from .common import reject_nulls

router = APIRouter(prefix="/reviews", tags=["reviews"], responses=ERROR_RESPONSES)

REVIEW_REQUIRED = ("paper_id", "reviewer_id", "overall_score", "recommendation",
                   "comments_for_authors", "review_submission_date")

CREATE_EXAMPLES = {
    "valid": {
        "summary": "Valid: Dana (reviewer 3) reviews paper 4",
        "value": ReviewCreate.model_config["json_schema_extra"]["examples"][0],
    },
    "self_review": {
        "summary": "Rejected: self-review - Arman (user 1) reviews his own paper 1",
        "value": {"paper_id": 1, "reviewer_id": 1, "overall_score": 5, "recommendation": "accept",
                  "comments_for_authors": "Excellent work (by the author himself)."},
    },
    "self_review_2": {
        "summary": "Rejected: self-review - Timur (user 4) reviews his paper 9",
        "value": {"paper_id": 9, "reviewer_id": 4, "overall_score": 5, "recommendation": "accept",
                  "comments_for_authors": "Looks great to me."},
    },
    "score_out_of_range": {
        "summary": "Rejected: overall_score 7 (CHECK 1-5)",
        "value": {"paper_id": 4, "reviewer_id": 3, "overall_score": 7, "recommendation": "accept",
                  "comments_for_authors": "Off the scale."},
    },
    "bad_recommendation": {
        "summary": "Rejected: recommendation 'maybe' (CHECK accept/reject)",
        "value": {"paper_id": 4, "reviewer_id": 3, "overall_score": 3, "recommendation": "maybe",
                  "comments_for_authors": "Undecided."},
    },
    "duplicate": {
        "summary": "Rejected: Dana already reviewed paper 1 (UNIQUE paper_id, reviewer_id)",
        "value": {"paper_id": 1, "reviewer_id": 3, "overall_score": 4, "recommendation": "accept",
                  "comments_for_authors": "Second opinion from the same reviewer."},
    },
    "not_in_pool": {
        "summary": "Rejected: Ivan (reviewer 10) is not in ACDB's reviewer pool",
        "value": {"paper_id": 4, "reviewer_id": 10, "overall_score": 4, "recommendation": "accept",
                  "comments_for_authors": "Nice benchmark."},
    },
}


UPDATE_EXAMPLES = {
    "score": {"summary": "Valid: change the score", "value": {"overall_score": 3}},
    "self_review": {"summary": "Rejected: reassign review 1 to Arman, author of paper 1 (use review_id 1)",
                    "value": {"reviewer_id": 1}},
    "score_out_of_range": {"summary": "Rejected: score 0 (CHECK 1-5)", "value": {"overall_score": 0}},
}


def load_review(db: Session, review_id: int) -> Review:
    review = db.get(Review, review_id)
    if review is None:
        raise not_found("Review", review_id)
    return review


def review_out(review: Review) -> ReviewOut:
    return ReviewOut(review_id=review.review_id, paper_id=review.paper_id, paper_title=review.paper.title,
                     reviewer_id=review.reviewer_id, reviewer_name=review.reviewer.user.full_name,
                     overall_score=review.overall_score, recommendation=review.recommendation,
                     comments_for_authors=review.comments_for_authors,
                     confidential_comments=review.confidential_comments,
                     review_submission_date=review.review_submission_date)


def check_review_parties(db: Session, paper_id: int, reviewer_id: int) -> None:
    if db.get(Paper, paper_id) is None:
        raise bad_request(f"Paper {paper_id} does not exist.")
    if db.get(Reviewer, reviewer_id) is None:
        raise bad_request(f"User {reviewer_id} does not have a reviewer profile.")
    rules.check_not_self_review(db, paper_id, reviewer_id)      # required check 1
    rules.check_reviewer_in_pool(db, paper_id, reviewer_id)     # optional rule


@router.get("", response_model=list[ReviewOut], summary="List reviews (optional filters)")
def list_reviews(paper_id: int | None = None, reviewer_id: int | None = None, db: Session = Depends(get_db)):
    query = select(Review).order_by(Review.review_id)
    if paper_id is not None:
        query = query.where(Review.paper_id == paper_id)
    if reviewer_id is not None:
        query = query.where(Review.reviewer_id == reviewer_id)
    return [review_out(r) for r in db.scalars(query).all()]


@router.get("/{review_id}", response_model=ReviewOut, summary="Get one review")
def get_review(review_id: int, db: Session = Depends(get_db)):
    return review_out(load_review(db, review_id))


@router.post("", response_model=ReviewOut, status_code=201, summary="Save a completed review")
def create_review(payload: ReviewCreate = Body(openapi_examples=CREATE_EXAMPLES), db: Session = Depends(get_db)):
    check_review_parties(db, payload.paper_id, payload.reviewer_id)
    review = Review(paper_id=payload.paper_id, reviewer_id=payload.reviewer_id,
                    overall_score=payload.overall_score, recommendation=payload.recommendation,
                    comments_for_authors=payload.comments_for_authors,
                    confidential_comments=payload.confidential_comments,
                    review_submission_date=payload.review_submission_date or date.today())
    db.add(review)
    db.commit()
    return review_out(load_review(db, review.review_id))


@router.patch("/{review_id}", response_model=ReviewOut, summary="Update a review")
def update_review(review_id: int, payload: ReviewUpdate = Body(openapi_examples=UPDATE_EXAMPLES),
                  db: Session = Depends(get_db)):
    reject_nulls(payload, REVIEW_REQUIRED)
    review = load_review(db, review_id)
    fields = payload.model_fields_set
    if fields & {"paper_id", "reviewer_id"}:
        check_review_parties(db, payload.paper_id if "paper_id" in fields else review.paper_id,
                             payload.reviewer_id if "reviewer_id" in fields else review.reviewer_id)
    for name in fields:
        setattr(review, name, getattr(payload, name))
    db.commit()
    return review_out(load_review(db, review_id))


@router.delete("/{review_id}", response_model=Message, summary="Delete a review")
def delete_review(review_id: int, db: Session = Depends(get_db)):
    review = load_review(db, review_id)
    paper_id, reviewer_id = review.paper_id, review.reviewer_id
    db.execute(delete(Review).where(Review.review_id == review_id))
    db.commit()
    return Message(message=f"Review {review_id} deleted.",
                   details={"review_id": review_id, "paper_id": paper_id, "reviewer_id": reviewer_id})
