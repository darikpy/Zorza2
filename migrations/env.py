from logging.config import fileConfig

from alembic import context
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, pool

from app.core.config import Database as DatabaseConfig
from app.db import Base

# Alembic Config object — provides access to values in alembic.ini
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _patch_operations() -> None:
    """Monkey-patch Alembic op methods to be idempotent.

    create_table  — skips if the table already exists.
    add_column    — skips if the column already exists.
    drop_table    — skips if the table does not exist.
    create_index  — skips if the index already exists.
    drop_index    — skips if the index does not exist.
    """
    _orig_create_table = Operations.create_table
    _orig_add_column = Operations.add_column
    _orig_drop_table = Operations.drop_table
    _orig_create_index = Operations.create_index
    _orig_drop_index = Operations.drop_index

    def create_table(self, table_name, *columns, **kw):
        insp = inspect(self.get_bind())
        if table_name not in insp.get_table_names():
            return _orig_create_table(self, table_name, *columns, **kw)

    def add_column(self, table_name, column, **kw):
        insp = inspect(self.get_bind())
        existing = {c["name"] for c in insp.get_columns(table_name)}
        if column.name not in existing:
            return _orig_add_column(self, table_name, column, **kw)

    def drop_table(self, table_name, **kw):
        insp = inspect(self.get_bind())
        if table_name in insp.get_table_names():
            return _orig_drop_table(self, table_name, **kw)

    def create_index(self, index_name, table_name, columns, **kw):
        insp = inspect(self.get_bind())
        existing = {idx["name"] for idx in insp.get_indexes(table_name)}
        if index_name not in existing:
            return _orig_create_index(self, index_name, table_name, columns, **kw)

    def drop_index(self, index_name, table_name=None, **kw):
        if table_name is not None:
            insp = inspect(self.get_bind())
            existing = {idx["name"] for idx in insp.get_indexes(table_name)}
            if index_name not in existing:
                return
        return _orig_drop_index(self, index_name, table_name=table_name, **kw)

    Operations.create_table = create_table
    Operations.add_column = add_column
    Operations.drop_table = drop_table
    Operations.create_index = create_index
    Operations.drop_index = drop_index


_patch_operations()

def _get_sync_url() -> str:
    """Return a synchronous database URL for use during migrations.

    Alembic runs migrations synchronously, so async drivers (e.g. aiosqlite)
    must be replaced with their synchronous equivalents.
    """
    return DatabaseConfig.SQLAlchemy_URL.replace("+aiosqlite", "")


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (no live DB connection required)."""
    context.configure(
        url=_get_sync_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode using a synchronous engine."""
    connectable = create_engine(
        _get_sync_url(),
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()