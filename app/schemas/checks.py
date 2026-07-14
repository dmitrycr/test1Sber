from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import CheckStatus, DocumentType, IssueLevel, Program


class IssueResponse(BaseModel):
    level: IssueLevel
    message: str


class DocumentResponse(BaseModel):
    name: str
    detected_type: DocumentType | None
    size_kb: int = Field(ge=0)


class CheckDetailResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "check_id": "abc123",
                "status": "rejected",
                "status_label": "Нельзя заявлять в банк",
                "reason": "Отсутствует обязательный документ: спецификация",
                "issues": [
                    {
                        "level": "error",
                        "message": "Отсутствует обязательный документ: спецификация",
                    }
                ],
                "documents": [
                    {
                        "name": "договор_47.pdf",
                        "detected_type": "contract",
                        "size_kb": 142,
                    }
                ],
                "extracted": {},
                "checked_at": "2025-03-15T14:32:00Z",
            }
        }
    )

    check_id: UUID
    status: CheckStatus
    status_label: str
    reason: str
    issues: list[IssueResponse]
    documents: list[DocumentResponse]
    extracted: dict[str, Any]
    checked_at: datetime | None


class CheckListItemResponse(BaseModel):
    id: UUID
    checked_at: datetime | None
    program: Program
    status: CheckStatus
    documents_count: int = Field(ge=0)


class ErrorResponse(BaseModel):
    detail: str
