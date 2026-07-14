import math
import os
from datetime import UTC, datetime
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.db.models import Check, Document, Issue
from app.domain.enums import CheckStatus, Program
from app.domain.validation import DocumentData, analyze_document, evaluate_package
from app.schemas.checks import (
    CheckDetailResponse,
    CheckListItemResponse,
    DocumentResponse,
    IssueResponse,
)

STATUS_LABELS: dict[CheckStatus, str] = {
    CheckStatus.APPROVED: "Можно заявлять в банк",
    CheckStatus.REJECTED: "Нельзя заявлять в банк",
    CheckStatus.IN_PROGRESS: "Проверка выполняется",
}


def _upload_size(upload: UploadFile) -> int:
    upload.file.seek(0, os.SEEK_END)
    size = upload.file.tell()
    upload.file.seek(0)
    return size


def _analyze_upload(upload: UploadFile) -> DocumentData:
    return analyze_document(
        upload.filename,
        _upload_size(upload),
        upload.content_type,
        max_file_size_bytes=settings.max_file_size_bytes,
    )


def create_check(db: Session, program: Program, uploads: list[UploadFile]) -> Check:
    documents = [_analyze_upload(upload) for upload in uploads]
    result = evaluate_package(program, documents)
    checked_at = datetime.now(UTC)

    check = Check(
        program=program,
        status=result.status,
        reason=result.reason,
        extracted={},
        checked_at=checked_at,
    )
    check.documents = [
        Document(
            position=position,
            original_name=document.name,
            extension=document.extension,
            content_type=document.content_type,
            size_bytes=document.size_bytes,
            detected_type=document.detected_type,
            is_valid=document.is_valid,
        )
        for position, document in enumerate(documents)
    ]
    check.issues = [
        Issue(position=position, level=issue.level, message=issue.message)
        for position, issue in enumerate(result.issues)
    ]

    db.add(check)
    db.commit()
    db.refresh(check)
    return check


def list_checks(db: Session) -> list[CheckListItemResponse]:
    document_counts = (
        select(Document.check_id, func.count(Document.id).label("documents_count"))
        .group_by(Document.check_id)
        .subquery()
    )
    statement = (
        select(Check, func.coalesce(document_counts.c.documents_count, 0))
        .outerjoin(document_counts, document_counts.c.check_id == Check.id)
        .order_by(Check.created_at.desc(), Check.id.desc())
    )
    return [
        CheckListItemResponse(
            id=check.id,
            checked_at=check.checked_at,
            program=check.program,
            status=check.status,
            documents_count=documents_count,
        )
        for check, documents_count in db.execute(statement).all()
    ]


def get_check(db: Session, check_id: UUID) -> Check | None:
    statement = (
        select(Check)
        .where(Check.id == check_id)
        .options(selectinload(Check.documents), selectinload(Check.issues))
    )
    return db.scalar(statement)


def to_detail_response(check: Check) -> CheckDetailResponse:
    return CheckDetailResponse(
        check_id=check.id,
        status=check.status,
        status_label=STATUS_LABELS[check.status],
        reason=check.reason,
        issues=[IssueResponse(level=issue.level, message=issue.message) for issue in check.issues],
        documents=[
            DocumentResponse(
                name=document.original_name,
                detected_type=document.detected_type,
                size_kb=math.ceil(document.size_bytes / 1024),
            )
            for document in check.documents
        ],
        extracted=check.extracted,
        checked_at=check.checked_at,
    )
