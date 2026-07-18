from app.database.base import Base
from app.database.session import engine

def init_db() -> None:
    """
    Creates all tables in the database based on the SQLAlchemy models.
    """
    # Import all models explicitly if they are not already imported via app.database.base
    # to guarantee they are registered on the metadata.
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    print("Initializing database tables...")
    init_db()
    print("Database tables initialized successfully!")
