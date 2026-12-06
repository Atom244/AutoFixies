"""add users table

Revision ID: 5f1c8b7e9d2a
Revises: 837db289b8bb
Create Date: 2026-11-02
"""

from alembic import op
import sqlalchemy as sa


revision = '5f1c8b7e9d2a'
down_revision = '837db289b8bb'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'user',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=80), nullable=False),
        sa.Column('email', sa.String(length=120), nullable=False),
        sa.Column('password_hash', sa.String(length=128), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('username'),
        sa.UniqueConstraint('email'),
    )


def downgrade():
    op.drop_table('user')
