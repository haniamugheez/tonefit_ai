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



# Yahan par update karein:
engine = create_engine(
    DATABASE_URL, 
    echo=False,
    pool_pre_ping=True,          # Har query se pehle check karega ke connection zinda hai
    pool_recycle=3600,           # Connection ko har 1 ghante baad recycle karega
    connect_args={"connect_timeout": 60} # Database reply ke liye 60 seconds ka waqt dega
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
