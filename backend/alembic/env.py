from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from sqlmodel import SQLModel
from alembic import context
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Configuración de Alembic
config = context.config

database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("DATABASE_URL is not set")

# Keep alembic.ini interpolation (%(DATABASE_URL)s) working and also set
# sqlalchemy.url explicitly so online/offline modes always resolve the DSN.
config.set_main_option("DATABASE_URL", database_url)
config.set_main_option("sqlalchemy.url", database_url)

# Configurar logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Register table models on SQLModel.metadata so autogenerate can see them.
# app.models.transformations is intentionally omitted: its schema import is
# currently broken, and that domain is out of scope for this change.
from app.models.users import User  # noqa: F401, E402
from app.models.generation_jobs import Job  # noqa: F401, E402
from app.models.photos import Photo  # noqa: F401, E402
from app.models.subscriptions import Subscription  # noqa: F401, E402
from app.models.stylist_conversations import StylistConversation  # noqa: F401, E402
from app.models.stylist_messages import StylistMessage  # noqa: F401, E402
from app.models.glow_up_plans import GlowUpPlan  # noqa: F401, E402
from app.models.plans import Plan  # noqa: F401, E402
from app.models.token_transactions import TokenTransaction  # noqa: F401, E402

target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
    """Ejecutar migraciones en modo 'offline' (sin conexión activa al DB)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Ejecutar migraciones en modo 'online' (con conexión activa al DB)."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
