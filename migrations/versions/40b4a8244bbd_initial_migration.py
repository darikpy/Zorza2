"""initial_migration

Revision ID: 40b4a8244bbd
Revises: 
Create Date: 2026-04-05 10:45:54.808110

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

# revision identifiers, used by Alembic.
revision: str = '40b4a8244bbd'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Full column definitions for every table: (name, Column).
# Used both for CREATE TABLE (new DB) and ADD COLUMN (existing DB missing columns).
_TABLE_COLUMNS: dict[str, list] = {
    'admins': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('email', sa.String(), nullable=True),
        sa.Column('password', sa.String(), nullable=False),
        sa.Column('role', sa.String(), nullable=False, server_default='admin'),
    ],
    'bells': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('number', sa.Integer(), nullable=False),
        sa.Column('start_time', sa.Time(), nullable=False),
        sa.Column('end_time', sa.Time(), nullable=False),
        sa.Column('shorten_start_time', sa.Time(), nullable=True),
        sa.Column('shorten_end_time', sa.Time(), nullable=True),
    ],
    'classes': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=3), nullable=False),
        sa.Column('group_ids', sa.JSON(), nullable=True),
    ],
    'documents': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('group_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('filename', sa.String(), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    ],
    'documents_groups': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
    ],
    'group_absences': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('group_id', sa.Integer(), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
        sa.Column('from_lesson_id', sa.Integer(), nullable=False),
        sa.Column('to_lesson_id', sa.Integer(), nullable=False),
        sa.Column('reason', sa.String(), nullable=True),
    ],
    'groups': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=20), nullable=False),
    ],
    'interclass_matches': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
        sa.Column('type', sa.String(length=50), nullable=False),
        sa.Column('class_one', sa.String(length=20), nullable=False),
        sa.Column('class_two', sa.String(length=20), nullable=False),
        sa.Column('approved', sa.Boolean(), nullable=False),
    ],
    'room_reservations': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('room_id', sa.Integer(), nullable=False),
        sa.Column('teacher_id', sa.Integer(), nullable=False),
        sa.Column('lesson_number', sa.Integer(), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
    ],
    'rooms': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=20), nullable=False),
        sa.Column('short_name', sa.String(length=10), nullable=False),
    ],
    'shorten_lessons': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
        sa.Column('type', sa.String(length=20), nullable=False),
    ],
    'subjects': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('short_name', sa.String(length=20), nullable=False),
    ],
    'substitutions': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
        sa.Column('lesson_id', sa.Integer(), nullable=False),
        sa.Column('lesson_name', sa.String(length=50), nullable=True),
        sa.Column('teacher_id', sa.Integer(), nullable=False),
        sa.Column('room_id', sa.Integer(), nullable=True),
    ],
    'teachers': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('first_name', sa.String(length=50), nullable=False),
        sa.Column('second_name', sa.String(length=50), nullable=False),
        sa.Column('initials', sa.String(length=5), nullable=False),
    ],
    'timetable': [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('lesson_number', sa.Integer(), nullable=False),
        sa.Column('day_of_week', sa.Integer(), nullable=False),
        sa.Column('group_id', sa.Integer(), nullable=False),
        sa.Column('room_id', sa.Integer(), nullable=False),
        sa.Column('subject_id', sa.Integer(), nullable=False),
        sa.Column('teacher_id', sa.Integer(), nullable=False),
    ],
}

# Constraints that are passed to create_table only (cannot be added later via add_column).
_TABLE_CONSTRAINTS: dict[str, list] = {
    'admins': [sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('name')],
    'bells': [sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('number')],
    'classes': [sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('name')],
    'documents': [sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('filename')],
    'documents_groups': [sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('name')],
    'group_absences': [
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('group_id', 'date', name='uq_group_absence_id'),
    ],
    'groups': [sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('name')],
    'interclass_matches': [sa.PrimaryKeyConstraint('id')],
    'room_reservations': [
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('room_id', 'date', 'lesson_number', name='uq_room_reservation'),
    ],
    'rooms': [sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('name')],
    'shorten_lessons': [sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('date')],
    'subjects': [sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('name')],
    'substitutions': [sa.PrimaryKeyConstraint('id')],
    'teachers': [
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('first_name', 'second_name', name='uq_teacher_full_name'),
    ],
    'timetable': [
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('lesson_number', 'day_of_week', 'room_id', name='_room_time_uc'),
        sa.UniqueConstraint('lesson_number', 'day_of_week', 'teacher_id', name='_teacher_time_uc'),
    ],
}


def upgrade() -> None:
    """Upgrade schema. Idempotent: creates tables that are missing and adds columns that are absent."""
    bind = op.get_bind()
    inspector = inspect(bind)
    existing_tables = set(inspector.get_table_names())

    for table_name, columns in _TABLE_COLUMNS.items():
        if table_name not in existing_tables:
            op.create_table(table_name, *columns, *_TABLE_CONSTRAINTS[table_name])
        else:
            existing_cols = {col['name'] for col in inspector.get_columns(table_name)}
            for col in columns:
                if col.name not in existing_cols and col.name != 'id':
                    op.add_column(table_name, col.copy())


def downgrade() -> None:
    """Downgrade schema."""
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_table('timetable')
    op.drop_table('teachers')
    op.drop_table('substitutions')
    op.drop_table('subjects')
    op.drop_table('shorten_lessons')
    op.drop_table('rooms')
    op.drop_table('room_reservations')
    op.drop_table('interclass_matches')
    op.drop_table('groups')
    op.drop_table('group_absences')
    op.drop_table('documents_groups')
    op.drop_table('documents')
    op.drop_table('classes')
    op.drop_table('bells')
    op.drop_table('admins')
    # ### end Alembic commands ###
