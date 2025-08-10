import os
import sys
from dotenv import load_dotenv

# 1. Load your .env so cfg.settings.DATABASE_URL, etc. are available
load_dotenv()

# 2. Make sure Alembic can import your app package
sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)
#############################################################################
# 3. Import your Base and all modules that declare tables & associations
from sqlalchemy import MetaData
from core.database import Base  # noqa: E402
from models.product import Product  # noqa: F401,E402
from core.config import settings  # noqa: E402

# 4. Import your config so you can pull in DATABASE_URL
from core import config as cfg

# ONLY ABOVE THIS LINE IS ALLOWED TO BE CHANGED
#############################################################################


from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
alembic_cfg = context.config

# Interpret the config file for Python logging.
fileConfig(alembic_cfg.config_file_name)
metadata = MetaData(schema=cfg.settings.DB_SCHEMA_NAME)
# Tell Alembic where your MetaData lives
target_metadata = Base.metadata

def run_migrations_offline():
    """Run migrations in 'offline' mode (generates SQL)."""
    url = cfg.settings.DATABASE_URL
    context.configure(
        url=url,
        target_metadata=target_metadata,
        version_table_schema=cfg.settings.DB_SCHEMA_NAME,
        literal_binds=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode (executes against the DB)."""
    connectable = engine_from_config(
        alembic_cfg.get_section(alembic_cfg.config_ini_section),
        prefix="sqlalchemy.",
        url=cfg.settings.DATABASE_URL,
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema=cfg.settings.DB_SCHEMA_NAME,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
