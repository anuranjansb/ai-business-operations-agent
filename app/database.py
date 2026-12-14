
import sqlite3
from pathlib import Path
from contextlib import contextmanager

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "orders.db"


@contextmanager
def get_connection():
    """Open and safely close a SQLite database connection."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    """Initialize orders and business settings."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE,
                customer_name TEXT NOT NULL,
                item TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
            )
        """)

        columns = connection.execute(
            "PRAGMA table_info(orders)"
        ).fetchall()

        column_names = [column["name"] for column in columns]

        if "order_id" not in column_names:
            connection.execute("""
                ALTER TABLE orders ADD COLUMN order_id TEXT
            """)

        if "external_order_id" in column_names:
            connection.execute("""
                UPDATE orders
                SET order_id = external_order_id
                WHERE order_id IS NULL
                  AND external_order_id IS NOT NULL
            """)

        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_order_id
            ON orders(order_id)
            WHERE order_id IS NOT NULL
        """)

        # Persistent business configuration
        connection.execute("""
            CREATE TABLE IF NOT EXISTS business_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                approval_threshold REAL NOT NULL DEFAULT 10000,
                currency TEXT NOT NULL DEFAULT 'INR'
            )
        """)

        connection.execute("""
            INSERT OR IGNORE INTO business_settings
            (id, approval_threshold, currency)
            VALUES (1, 10000, 'INR')
        """)


def get_business_settings():
    """Retrieve the current business configuration."""

    with get_connection() as connection:
        row = connection.execute("""
            SELECT approval_threshold, currency
            FROM business_settings
            WHERE id = 1
        """).fetchone()

    return dict(row)


def update_business_settings(approval_threshold, currency):
    """Save the buyer's business configuration."""

    with get_connection() as connection:
        connection.execute("""
            UPDATE business_settings
            SET approval_threshold = ?,
                currency = ?
            WHERE id = 1
        """, (approval_threshold, currency.upper()))
