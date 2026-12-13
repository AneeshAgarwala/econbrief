
from backend.app.db.database import Base, engine

# Import models so SQLAlchemy knows about them
from backend.app.models import (
    DataSource,
    Indicator,
    Observation,
    IngestionRun
)


def create_tables():

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully!")


if __name__ == "__main__":
    create_tables()
