"""add job workflow fields

Revision ID: 7a3d91c4e5f6
Revises: 5f1c8b7e9d2a
"""

import secrets

from alembic import op
import sqlalchemy as sa


revision = '7a3d91c4e5f6'
down_revision = '5f1c8b7e9d2a'
branch_labels = None
depends_on = None


def _new_code(connection, used):
    alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    while True:
        code = ''.join(secrets.choice(alphabet) for _ in range(8))
        if code not in used:
            used.add(code)
            return code


def upgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.add_column(sa.Column('role', sa.String(length=30), nullable=True))
        batch_op.add_column(sa.Column('is_active', sa.Boolean(), nullable=True))

    user_table = sa.table('user', sa.column('role', sa.String), sa.column('is_active', sa.Boolean))
    op.execute(user_table.update().values(role='client', is_active=True))

    with op.batch_alter_table('user') as batch_op:
        batch_op.alter_column('role', nullable=False)
        batch_op.alter_column('is_active', nullable=False)

    with op.batch_alter_table('car') as batch_op:
        batch_op.add_column(sa.Column('job_code', sa.String(length=8), nullable=True))
        batch_op.add_column(sa.Column('status', sa.String(length=30), nullable=True))
        batch_op.add_column(sa.Column('worker_comment', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('assigned_worker_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('created_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=True))
        batch_op.create_unique_constraint('uq_car_job_code', ['job_code'])
        batch_op.create_foreign_key('fk_car_worker', 'user', ['assigned_worker_id'], ['id'])

    connection = op.get_bind()
    rows = connection.execute(sa.text('SELECT id FROM car')).fetchall()
    used = set()
    for row in rows:
        code = _new_code(connection, used)
        connection.execute(
            sa.text(
                "UPDATE car SET job_code=:code, status='new', "
                "created_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=:id"
            ),
            {'code': code, 'id': row.id},
        )

    with op.batch_alter_table('car') as batch_op:
        batch_op.alter_column('job_code', nullable=False)
        batch_op.alter_column('status', nullable=False)
        batch_op.alter_column('created_at', nullable=False)
        batch_op.alter_column('updated_at', nullable=False)


def downgrade():
    with op.batch_alter_table('car') as batch_op:
        batch_op.drop_constraint('fk_car_worker', type_='foreignkey')
        batch_op.drop_constraint('uq_car_job_code', type_='unique')
        for column in ('updated_at', 'created_at', 'assigned_worker_id', 'worker_comment', 'status', 'job_code'):
            batch_op.drop_column(column)

    with op.batch_alter_table('user') as batch_op:
        batch_op.drop_column('is_active')
        batch_op.drop_column('role')
