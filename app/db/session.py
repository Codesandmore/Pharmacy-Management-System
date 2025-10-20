from sqlmodel import create_engine, Session, SQLModel
from app.config import settings

# Create engine with SQLite
engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    connect_args={"check_same_thread": False}  # For SQLite
)


def get_session() -> Session:
    """Get database session"""
    with Session(engine) as session:
        yield session


def create_db_and_tables():
    """Create database tables and seed initial data"""
    SQLModel.metadata.create_all(engine)
    
    # Seed initial data (admin user, sample items, etc.)
    from app.db.init_db import seed_database
    seed_database()


def get_db_session():
    """Dependency to get database session"""
    return next(get_session())