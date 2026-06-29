"""Database engine, session factory, and declarative base for ToneFit AI.

Central data-access bootstrap for the modular monolith: it builds the SQLAlchemy
engine from environment configuration, exposes the `SessionLocal` factory and
the declarative `Base` that all ORM models inherit, and provides the `get_db`
FastAPI dependency that yields a request-scoped session and closes it afterward.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from urllib.parse import quote_plus

# Connection string is built entirely from environment variables — no
# credentials are hardcoded. A full DATABASE_URL takes precedence; otherwise it
# is assembled from individual DB_* components.
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_HOST = os.getenv("DB_HOST")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv("DB_NAME")
    DATABASE_URL = (
        f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASSWORD or '')}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )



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
