"""Create checks, documents and issues tables.

Revision ID: 20260713_0001
Revises:
Create Date: 2026-07-13 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260713_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

program_enum = sa.Enum(
    "federal", "regional", name="program", native_enum=False, create_constraint=True
)
status_enum = sa.Enum(
    "approved",
    "rejected",
    "check_in_progress",
    name="check_status",
    native_enum=False,
    create_constraint=True,
)
document_type_enum = sa.Enum(
    "contract",
    "specification",
    "invoice",
    "act",
    name="document_type",
    native_enum=False,
    create_constraint=True,
)
issue_level_enum = sa.Enum(
    "error", "warning", name="issue_level", native_enum=False, create_constraint=True
)


def upgrade() -> None:
    op.create_table(
        "checks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("program", program_enum, nullable=False),
        sa.Column("status", status_enum, nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("extracted", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_checks_created_at", "checks", ["created_at"])
    op.create_index("ix_checks_status", "checks", ["status"])

    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("check_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("original_name", sa.String(length=512), nullable=False),
        sa.Column("extension", sa.String(length=16), nullable=False),
        sa.Column("content_type", sa.String(length=255), nullable=True),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("detected_type", document_type_enum, nullable=True),
        sa.Column("is_valid", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["check_id"], ["checks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("check_id", "position", name="uq_documents_check_position"),
    )
    op.create_index("ix_documents_check_id", "documents", ["check_id"])

    op.create_table(
        "issues",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("check_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("level", issue_level_enum, nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["check_id"], ["checks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("check_id", "position", name="uq_issues_check_position"),
    )
    op.create_index("ix_issues_check_id", "issues", ["check_id"])


def downgrade() -> None:
    op.drop_index("ix_issues_check_id", table_name="issues")
    op.drop_table("issues")
    op.drop_index("ix_documents_check_id", table_name="documents")
    op.drop_table("documents")
    op.drop_index("ix_checks_status", table_name="checks")
    op.drop_index("ix_checks_created_at", table_name="checks")
    op.drop_table("checks")
