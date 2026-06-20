from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "mysql+pymysql://root:123$h@51.21.170.34:3306/tonefit_ai"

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