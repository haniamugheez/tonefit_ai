"""Database engine, session factory, and declarative base for ToneFit AI.

Central data-access bootstrap for the modular monolith: it builds the SQLAlchemy
engine from environment configuration, exposes the `SessionLocal` factory and
the declarative `Base` that all ORM models inherit, and provides the `get_db`
FastAPI dependency that yields a request-scoped session and closes it afterward.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# Connection string is sourced from centralized settings (a full DATABASE_URL
# wins; otherwise it is assembled from individual DB_* components).
DATABASE_URL = settings.database_url



# Engine tuned for a managed/remote DB: liveness check before each checkout,
# hourly connection recycling, and a generous connect timeout.
engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,           # validate the connection before each use
    pool_recycle=3600,            # recycle connections every hour
    connect_args={"connect_timeout": 60}  # seconds to wait for the DB to respond
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
