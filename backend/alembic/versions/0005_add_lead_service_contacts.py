"""Add lead service and contacts

Revision ID: 0005
Revises: 0004
Create Date: 2026-08-15
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0005'
down_revision: Union[str, None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('leads', sa.Column('matched_service', sa.String(), nullable=True))
    op.add_column('leads', sa.Column('matched_service_reasoning', sa.Text(), nullable=True))
    op.add_column('leads', sa.Column('contacts', JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_column('leads', 'contacts')
    op.drop_column('leads', 'matched_service_reasoning')
    op.drop_column('leads', 'matched_service')
