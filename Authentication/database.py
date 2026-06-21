from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

<<<<<<< Updated upstream
DB_HOST = os.getenv("DB_HOST", "51.20.9.95") 
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")

DATABASE_URL = f"mysql+pymysql://root:{DB_PASSWORD}@{DB_HOST}:3306/tonefit_ai"
=======
DATABASE_URL = "mysql+pymysql://root:123$h@localhost:3306/tonefit_ai"
>>>>>>> Stashed changes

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
