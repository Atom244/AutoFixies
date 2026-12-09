"""expand password hash column

Revision ID: 91d8a7c6b5e4
Revises: c2d4e6f8a0b1
"""

from alembic import op
import sqlalchemy as sa


revision = '91d8a7c6b5e4'
down_revision = 'c2d4e6f8a0b1'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.alter_column(
            'password_hash',
            existing_type=sa.String(length=128),
            type_=sa.String(length=256),
            existing_nullable=False,
        )


def downgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.alter_column(
            'password_hash',
            existing_type=sa.String(length=256),
            type_=sa.String(length=128),
            existing_nullable=False,
        )
