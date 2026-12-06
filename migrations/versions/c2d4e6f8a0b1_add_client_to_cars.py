"""add client ownership to cars

Revision ID: c2d4e6f8a0b1
Revises: 7a3d91c4e5f6
"""

from alembic import op
import sqlalchemy as sa


revision = 'c2d4e6f8a0b1'
down_revision = '7a3d91c4e5f6'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('car') as batch_op:
        batch_op.add_column(sa.Column('client_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key('fk_car_client', 'user', ['client_id'], ['id'])


def downgrade():
    with op.batch_alter_table('car') as batch_op:
        batch_op.drop_constraint('fk_car_client', type_='foreignkey')
        batch_op.drop_column('client_id')
