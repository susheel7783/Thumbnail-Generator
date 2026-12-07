from sqlmodel import SQLModel, create_engine, Session  # Core SQLModel tools for models, DB engine, and sessions
from config import DATABASE_URL  # Import the database connection string from config.py

# Create the database engine—the main connection pool/interface to the SQLite database
# - `DATABASE_URL`: points to your local SQLite file (`sqlite:///./thumbnailbuilder.db`)
# - `echo=False`: disables printing every raw SQL query to the console (set to `True` for debugging)
# - `connect_args={"check_same_thread": False}`: required for SQLite in FastAPI because multiple
#   async tasks or threads may access the database across requests
engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})


def create_tables():
    """Create all database tables defined by SQLModel classes if they do not exist yet."""
    # `SQLModel.metadata` tracks every table model (like `Job` and `Thumbnail`) that has been imported
    SQLModel.metadata.create_all(engine)


def get_session():
    """Provide a database session for a single request and close it automatically afterward."""
    # `with Session(engine)` opens a session and guarantees cleanup when the block exits
    with Session(engine) as session:
        # `yield` hands the session to FastAPI's `Depends(get_session)` until the endpoint finishes
        yield session
