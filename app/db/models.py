from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.domain.enums import CheckStatus, DocumentType, IssueLevel, Program


def utc_now() -> datetime:
    return datetime.now(UTC)


def enum_column(enum_type: type, name: str) -> Enum:
    return Enum(
        enum_type,
        name=name,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda members: [member.value for member in members],
    )


class Check(Base):
    __tablename__ = "checks"
    __table_args__ = (
        Index("ix_checks_created_at", "created_at"),
        Index("ix_checks_status", "status"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    program: Mapped[Program] = mapped_column(enum_column(Program, "program"), nullable=False)
    status: Mapped[CheckStatus] = mapped_column(
        enum_column(CheckStatus, "check_status"), nullable=False
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    extracted: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    documents: Mapped[list["Document"]] = relationship(
        back_populates="check",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Document.position",
    )
    issues: Mapped[list["Issue"]] = relationship(
        back_populates="check",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Issue.position",
    )


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("check_id", "position", name="uq_documents_check_position"),
        Index("ix_documents_check_id", "check_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    check_id: Mapped[UUID] = mapped_column(
        ForeignKey("checks.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    original_name: Mapped[str] = mapped_column(String(512), nullable=False)
    extension: Mapped[str] = mapped_column(String(16), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    detected_type: Mapped[DocumentType | None] = mapped_column(
        enum_column(DocumentType, "document_type"), nullable=True
    )
    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)

    check: Mapped[Check] = relationship(back_populates="documents")


class Issue(Base):
    __tablename__ = "issues"
    __table_args__ = (
        UniqueConstraint("check_id", "position", name="uq_issues_check_position"),
        Index("ix_issues_check_id", "check_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    check_id: Mapped[UUID] = mapped_column(
        ForeignKey("checks.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    level: Mapped[IssueLevel] = mapped_column(
        enum_column(IssueLevel, "issue_level"), nullable=False
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)

    check: Mapped[Check] = relationship(back_populates="issues")
