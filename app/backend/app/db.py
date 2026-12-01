from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from . import config

if config.DATABASE_URL.startswith("sqlite:///"):
    from pathlib import Path
    Path(config.DATABASE_URL.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(config.DATABASE_URL, connect_args={"check_same_thread": False} if config.DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def add_missing_columns():
    """Migração leve: bancos criados por versões anteriores ganham as colunas novas (create_all não altera tabelas)."""
    from sqlalchemy import inspect, text
    insp = inspect(engine)
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            have = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in have:
                    continue
                ddl = col.type.compile(dialect=engine.dialect)
                arg = col.default.arg if col.default is not None and not callable(col.default.arg) else None
                default = None
                if isinstance(arg, bool):
                    default = ("1" if arg else "0") if engine.dialect.name == "sqlite" else ("TRUE" if arg else "FALSE")
                conn.execute(text(f'ALTER TABLE {table.name} ADD COLUMN {col.name} {ddl}' + (f" DEFAULT {default}" if default is not None else "")))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
