"""SQLAlchemy engine and request-scoped session lifecycle."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.config import settings
class Base(DeclarativeBase):
    pass
opts = {"pool_pre_ping": True}
if settings.database_url.startswith("sqlite"):
    opts["connect_args"] = {"check_same_thread": False}
engine = create_engine(settings.database_url, **opts)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
