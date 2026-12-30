from predictops.db.base import Base
from predictops.db.models import SensorReadingRecord  # noqa: F401
from predictops.db.session import get_engine


def init_db() -> None:
    engine = get_engine()

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully.")
    print("Tables:", list(Base.metadata.tables.keys()))


if __name__ == "__main__":
    init_db()