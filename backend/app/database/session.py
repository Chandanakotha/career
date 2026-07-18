from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.pool import StaticPool

from app.core.config import settings

DATABASE_URL = settings.DATABASE_URL

_IS_SQLITE = DATABASE_URL.startswith("sqlite")

if _IS_SQLITE:
    # SQLite is only used by the test suite. It needs check_same_thread=False
    # because TestClient runs handlers on a different thread than the test, and
    # StaticPool so an in-memory database is not discarded between connections.
    _engine_kwargs = {
        "connect_args": {"check_same_thread": False},
        "poolclass": StaticPool,
    }
else:
    _engine_kwargs = {
        # Supabase drops idle connections, and the default QueuePool will happily
        # hand out a dead one — surfacing as "server closed the connection
        # unexpectedly" on the first request after a quiet period. pre_ping costs
        # a round-trip per checkout and buys away that entire failure class.
        "pool_pre_ping": True,
        # Recycle below the provider's idle timeout so we retire connections
        # before the server does it for us.
        "pool_recycle": settings.DB_POOL_RECYCLE,
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
    }

# echo is config-driven and defaults off. It was previously hardcoded True while
# DATABASE_URL pointed at production Supabase, which logged every statement —
# including full JSON report blobs — on every request.
engine = create_engine(DATABASE_URL, echo=settings.SQL_ECHO, **_engine_kwargs)

# Create a sessionmaker to spawn session instances.
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Define the DeclarativeBase class. Models will inherit from this Base.
# Placing it here prevents circular imports since session.py does not import any models.
class Base(DeclarativeBase):
    pass
