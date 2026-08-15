"""Add lead research scoring columns

Revision ID: 0004
Revises: 0003
Create Date: 2026-08-15
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0004'
down_revision: Union[str, None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('leads', sa.Column('research_data', JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('leads', sa.Column('qualification_score', sa.Integer(), nullable=True))
    op.add_column('leads', sa.Column('qualification_reasoning', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('leads', 'qualification_reasoning')
    op.drop_column('leads', 'qualification_score')
    op.drop_column('leads', 'research_data')
