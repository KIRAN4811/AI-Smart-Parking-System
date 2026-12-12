from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from typing import Generator
import logging

from backend.app.config import settings

logger = logging.getLogger(__name__)

# SQLite connection configuration
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

try:
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args=connect_args,
        echo=False
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base = declarative_base()
    logger.info("Database engine initialized successfully.")
except Exception as e:
    logger.error(f"Error initializing database engine: {e}")
    raise e


def migrate_sqlite_columns():
    """
    Ensures new columns added to Reservation schema exist in SQLite database table.
    """
    try:
        with engine.connect() as conn:
            # Check columns of reservations table if table exists
            res = conn.execute(text("PRAGMA table_info(reservations);")).fetchall()
            existing_cols = {row[1] for row in res}
            
            if existing_cols:
                if "vehicle_number" not in existing_cols:
                    conn.execute(text("ALTER TABLE reservations ADD COLUMN vehicle_number VARCHAR(50);"))
                    logger.info("Migrated SQLite: Added 'vehicle_number' column to 'reservations'.")
                if "phone_number" not in existing_cols:
                    conn.execute(text("ALTER TABLE reservations ADD COLUMN phone_number VARCHAR(30);"))
                    logger.info("Migrated SQLite: Added 'phone_number' column to 'reservations'.")
                if "reservation_date" not in existing_cols:
                    conn.execute(text("ALTER TABLE reservations ADD COLUMN reservation_date DATETIME;"))
                    logger.info("Migrated SQLite: Added 'reservation_date' column to 'reservations'.")
                if "arrival_time" not in existing_cols:
                    conn.execute(text("ALTER TABLE reservations ADD COLUMN arrival_time DATETIME;"))
                    logger.info("Migrated SQLite: Added 'arrival_time' column to 'reservations'.")
                if "exit_time" not in existing_cols:
                    conn.execute(text("ALTER TABLE reservations ADD COLUMN exit_time DATETIME;"))
                    logger.info("Migrated SQLite: Added 'exit_time' column to 'reservations'.")
                if "updated_at" not in existing_cols:
                    conn.execute(text("ALTER TABLE reservations ADD COLUMN updated_at DATETIME;"))
                    logger.info("Migrated SQLite: Added 'updated_at' column to 'reservations'.")
                if "session_id" not in existing_cols:
                    conn.execute(text("ALTER TABLE reservations ADD COLUMN session_id VARCHAR(50);"))
                    logger.info("Migrated SQLite: Added 'session_id' column to 'reservations'.")
                conn.commit()
    except Exception as exc:
        logger.warning(f"SQLite column migration warning: {exc}")


# Auto-migrate SQLite database columns upon import
migrate_sqlite_columns()


def get_db() -> Generator:
    """
    Dependency provider for database session management.
    Ensures sessions are closed after request completion.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
