
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "orders.db"


def get_connection():
    """Open a connection to the SQLite database."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    """Create the orders table and migrate it to use order_id."""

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

        # Copy existing external IDs into order_id where available.
        if "external_order_id" in column_names:
            connection.execute("""
                UPDATE orders
                SET order_id = external_order_id
                WHERE order_id IS NULL
                  AND external_order_id IS NOT NULL
            """)

        # Ensure every non-null order_id is unique.
        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_order_id
            ON orders(order_id)
            WHERE order_id IS NOT NULL
        """)
