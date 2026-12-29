from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from location_mapper.config import get_settings

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# Тести передають URL своєї бази через attributes, інакше він береться з налаштувань
url = config.attributes.get("url") or get_settings().database_url

if context.is_offline_mode():
    context.configure(url=url, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
