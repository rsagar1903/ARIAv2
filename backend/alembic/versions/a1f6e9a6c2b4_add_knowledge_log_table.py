"""Add knowledge_log table

Revision ID: a1f6e9a6c2b4
Revises: 5cb3dd20929a
Create Date: 2026-03-29 20:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1f6e9a6c2b4"
down_revision: Union[str, Sequence[str], None] = "5cb3dd20929a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "knowledge_log",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("case_id", sa.String(length=100), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("conversation_id", sa.UUID(), nullable=True),
        sa.Column("message_id", sa.UUID(), nullable=True),
        sa.Column("date_logged", sa.DateTime(), nullable=False),
        sa.Column("observation", sa.Text(), nullable=False),
        sa.Column("actual_bug", sa.Text(), nullable=False),
        sa.Column("solution", sa.Text(), nullable=False),
        sa.Column("bug_type", sa.String(length=100), nullable=True),
        sa.Column("bug_subtype", sa.String(length=200), nullable=True),
        sa.Column("rig_id", sa.String(length=100), nullable=True),
        sa.Column("environment", sa.String(length=100), nullable=True),
        sa.Column("reported_by", sa.String(length=200), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("priority_level", sa.String(length=50), nullable=True),
        sa.Column("additional_notes", sa.Text(), nullable=True),
        sa.Column("is_admin_reviewed", sa.Boolean(), nullable=False),
        sa.Column("source_type", sa.String(length=50), nullable=False),
        sa.Column("csv_written", sa.Boolean(), nullable=False),
        sa.Column("chroma_indexed", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(op.f("ix_knowledge_log_case_id"), "knowledge_log", ["case_id"], unique=True)
    op.create_index(op.f("ix_knowledge_log_user_id"), "knowledge_log", ["user_id"], unique=False)
    op.create_index(op.f("ix_knowledge_log_conversation_id"), "knowledge_log", ["conversation_id"], unique=False)
    op.create_index(op.f("ix_knowledge_log_message_id"), "knowledge_log", ["message_id"], unique=False)
    op.create_index(op.f("ix_knowledge_log_bug_type"), "knowledge_log", ["bug_type"], unique=False)
    op.create_index(op.f("ix_knowledge_log_rig_id"), "knowledge_log", ["rig_id"], unique=False)
    op.create_index(op.f("ix_knowledge_log_csv_written"), "knowledge_log", ["csv_written"], unique=False)
    op.create_index(op.f("ix_knowledge_log_chroma_indexed"), "knowledge_log", ["chroma_indexed"], unique=False)
    op.create_index(op.f("ix_knowledge_log_created_at"), "knowledge_log", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_knowledge_log_created_at"), table_name="knowledge_log")
    op.drop_index(op.f("ix_knowledge_log_chroma_indexed"), table_name="knowledge_log")
    op.drop_index(op.f("ix_knowledge_log_csv_written"), table_name="knowledge_log")
    op.drop_index(op.f("ix_knowledge_log_rig_id"), table_name="knowledge_log")
    op.drop_index(op.f("ix_knowledge_log_bug_type"), table_name="knowledge_log")
    op.drop_index(op.f("ix_knowledge_log_message_id"), table_name="knowledge_log")
    op.drop_index(op.f("ix_knowledge_log_conversation_id"), table_name="knowledge_log")
    op.drop_index(op.f("ix_knowledge_log_user_id"), table_name="knowledge_log")
    op.drop_index(op.f("ix_knowledge_log_case_id"), table_name="knowledge_log")
    op.drop_table("knowledge_log")

