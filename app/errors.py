"""Clear error reporting for rule violations and database constraint failures."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, IntegrityError


class AppError(Exception):
    """A request the application rejects, reported as JSON {error, detail, ...}."""

    def __init__(self, status_code: int, error: str, detail: str, **extra):
        super().__init__(detail)
        self.status_code = status_code
        self.error = error
        self.detail = detail
        self.extra = extra


def not_found(entity: str, key) -> AppError:
    return AppError(404, "not_found", f"{entity} {key} not found.")


def rule_violation(error: str, detail: str, **extra) -> AppError:
    return AppError(409, error, detail, **extra)


def bad_request(detail: str, **extra) -> AppError:
    return AppError(422, "invalid_request", detail, **extra)


# Friendly explanations for named constraints in sql/01_schema.sql.
CONSTRAINT_MESSAGES: dict[str, str] = {
    # app_user / roles
    "uq_app_user_email": "A user with this email already exists (emails are unique, case-insensitive).",
    "chk_app_user_email_lowercase": "Emails are stored in lower case.",
    "chk_app_user_email_format": "The email address is not valid.",
    "chk_app_user_phone_format": "phone_number must contain 7-15 digits, optionally preceded by '+'.",
    "chk_app_user_names_not_blank": "given_name and surname must not be blank.",
    "uq_author_orcid": "Another author already uses this ORCID.",
    "chk_author_orcid_format": "orcid must have the form 0000-0000-0000-000X.",
    "chk_ara_label_not_blank": "Research area labels must not be blank.",
    "chk_reviewer_experience_nonnegative": "years_experience must be zero or positive.",
    "chk_re_label_not_blank": "Expertise labels must not be blank.",
    # conference structure
    "chk_session_end_after_start": "end_time must be later than start_time.",
    "fk_session_chair_in_pool": "The session chair must belong to the conference's reviewer pool.",
    "fk_track_coordinator_in_pool": "A track coordinator must stay in the conference's reviewer pool.",
    # papers
    "chk_paper_status": "status must be one of: submitted, under review, accepted, rejected, withdrawn.",
    "chk_paper_scheduled_only_if_accepted": "Only accepted papers can be assigned to a session.",
    "chk_paper_title_not_blank": "title must not be blank.",
    "uq_paper_author_position": "Two authors of the same paper cannot share an author_position.",
    "pk_paper_author": "The same author is listed twice for this paper.",
    "uq_paper_one_corresponding_author": "A paper can have only one corresponding author.",
    "chk_pa_position_positive": "author_position must be a positive integer.",
    "pk_paper_keyword": "The same keyword is listed twice for this paper.",
    "chk_pk_keyword_not_blank": "Keywords must not be blank.",
    "pk_paper_version": "This paper already has a version with that version_no.",
    "chk_pv_version_positive": "version_no must be a positive integer.",
    "chk_pv_file_location_not_blank": "file_location must not be blank.",
    # reviews
    "uq_review_paper_reviewer": "This reviewer has already reviewed this paper (at most one review per reviewer and paper).",
    "chk_review_score_range": "overall_score must be an integer from 1 to 5.",
    "chk_review_recommendation": "recommendation must be 'accept' or 'reject'.",
    "chk_review_comments_not_blank": "comments_for_authors must not be blank (only completed reviews are stored).",
}

# Foreign keys: (message when inserting/updating the child, message when deleting the parent)
FOREIGN_KEY_MESSAGES: dict[str, tuple[str, str]] = {
    "fk_pa_author": ("Every author_id must be a user with an author profile.",
                     "This author is listed on papers and cannot be removed."),
    "fk_paper_track": ("track_id does not refer to an existing track.",
                       "The track still has papers."),
    "fk_paper_session": ("session_id does not refer to an existing session.", ""),
    "fk_review_paper": ("paper_id does not refer to an existing paper.", ""),
    "fk_review_reviewer": ("reviewer_id must be a user with a reviewer profile.",
                           "This reviewer has written reviews and cannot be removed."),
    "fk_session_chair": ("chair_id must be a user with a reviewer profile.",
                         "This reviewer chairs a session and cannot be removed."),
    "fk_track_coordinator": ("coordinator_id must be an existing reviewer.",
                             "This reviewer coordinates a track and cannot be removed."),
    "fk_cr_conference": ("A conference id in pool_conference_ids does not exist.", ""),
    "fk_session_conference": ("conference_id does not refer to an existing conference.", ""),
}

SQLSTATE_KINDS = {
    "23505": "unique_violation",
    "23503": "foreign_key_violation",
    "23514": "check_violation",
    "23502": "not_null_violation",
}


def _integrity_payload(exc: IntegrityError) -> tuple[int, dict]:
    orig = exc.orig
    diag = getattr(orig, "diag", None)
    sqlstate = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
    constraint = getattr(diag, "constraint_name", None)
    primary = getattr(diag, "message_primary", None) or str(orig).splitlines()[0]
    db_detail = getattr(diag, "message_detail", None)
    kind = SQLSTATE_KINDS.get(sqlstate, "integrity_error")

    if kind == "foreign_key_violation":
        on_insert, on_delete = FOREIGN_KEY_MESSAGES.get(constraint, ("", ""))
        if primary.startswith("update or delete"):
            friendly = on_delete or "The record is still referenced by other records."
        else:
            friendly = on_insert or "A referenced record does not exist."
    elif kind == "not_null_violation":
        friendly = f"{getattr(diag, 'column_name', 'A required field')} is required and cannot be null."
    else:
        friendly = CONSTRAINT_MESSAGES.get(constraint, primary)

    status = 409 if kind in {"unique_violation", "foreign_key_violation"} else 422
    return status, {
        "error": kind,
        "constraint": constraint,
        "detail": friendly,
        "database_message": primary,
        "database_detail": db_detail,
    }


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code,
                            content={"error": exc.error, "detail": exc.detail, **exc.extra})

    @app.exception_handler(IntegrityError)
    async def _integrity_error(_: Request, exc: IntegrityError) -> JSONResponse:
        status, body = _integrity_payload(exc)
        return JSONResponse(status_code=status, content=body)

    @app.exception_handler(DataError)
    async def _data_error(_: Request, exc: DataError) -> JSONResponse:
        diag = getattr(exc.orig, "diag", None)
        message = getattr(diag, "message_primary", None) or str(exc.orig).splitlines()[0]
        return JSONResponse(status_code=422, content={
            "error": "invalid_value",
            "detail": f"The database rejected a value: {message}",
            "database_message": message,
        })
