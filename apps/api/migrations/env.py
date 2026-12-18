from alembic import context

import pulse_api.audit.models  # noqa: F401
import pulse_api.auth.models  # noqa: F401
import pulse_api.devices.models  # noqa: F401
import pulse_api.enrollment.models  # noqa: F401
from pulse_api.database import Base, create_database_engine, database_url
from pulse_api.settings import Settings


def run_migrations() -> None:
    settings = Settings()
    if context.is_offline_mode():
        context.configure(
            url=database_url(settings),
            target_metadata=Base.metadata,
            literal_binds=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_database_engine(settings)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
