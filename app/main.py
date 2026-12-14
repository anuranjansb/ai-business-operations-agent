
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.database import (
    get_connection,
    initialize_database,
    get_business_settings,
    update_business_settings,
)

app = FastAPI(title="AI Business Operations Agent")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
INVOICE_DIR = PROJECT_DIR / "invoices"

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


# -------------------------
# Request Models
# -------------------------

class OrderCreate(BaseModel):
    order_id: str = Field(min_length=1)
    customer_name: str = Field(min_length=1)
    item: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0)


class BusinessSettingsUpdate(BaseModel):
    approval_threshold: float = Field(gt=0)
    currency: str = Field(pattern=r"^[A-Z]{3}$")


# -------------------------
# Startup
# -------------------------

@app.on_event("startup")
def startup():
    initialize_database()


# -------------------------
# Dashboard
# -------------------------

@app.get("/")
def dashboard():
    return FileResponse(
        BASE_DIR / "templates" / "dashboard.html"
    )


# -------------------------
# Order APIs
# -------------------------

@app.get("/api/orders")
def get_orders():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM orders ORDER BY id DESC"
        ).fetchall()

    return [dict(row) for row in rows]


@app.get("/api/orders/{order_id}")
def get_order(order_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM orders WHERE order_id = ?",
            (order_id.strip(),)
        ).fetchone()

    if not row:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return dict(row)


@app.post("/api/orders", status_code=201)
def create_order(order: OrderCreate):

    order_id = order.order_id.strip()
    customer_name = order.customer_name.strip()
    item = order.item.strip()

    if not order_id or not customer_name or not item:
        raise HTTPException(
            status_code=422,
            detail="Order ID, customer name, and item cannot be empty."
        )

    try:
        with get_connection() as connection:

            connection.execute(
                """
                INSERT INTO orders (
                    order_id,
                    customer_name,
                    item,
                    quantity,
                    unit_price,
                    status
                )
                VALUES (?, ?, ?, ?, ?, 'pending')
                """,
                (
                    order_id,
                    customer_name,
                    item,
                    order.quantity,
                    order.unit_price
                )
            )

            row = connection.execute(
                "SELECT * FROM orders WHERE order_id = ?",
                (order_id,)
            ).fetchone()

        return dict(row)

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="This order ID already exists."
        )


# -------------------------
# Complete Order
# -------------------------

@app.patch("/api/orders/{order_id}/complete")
def complete_order(order_id: int):

    with get_connection() as connection:

        # Verify that the order exists.
        row = connection.execute(
            "SELECT * FROM orders WHERE id = ?",
            (order_id,)
        ).fetchone()

        if not row:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        # Already completed orders remain completed.
        if row["status"] == "completed":
            return dict(row)

        # Check whether the corresponding invoice exists.
        invoice_path = (
            INVOICE_DIR / f"invoice_{order_id}.pdf"
        )

        if not invoice_path.is_file():
            raise HTTPException(
                status_code=409,
                detail=(
                    "Cannot complete order. "
                    "Invoice has not been generated."
                )
            )

        # Update order status.
        connection.execute(
            """
            UPDATE orders
            SET status = 'completed'
            WHERE id = ?
            """,
            (order_id,)
        )

        updated_order = connection.execute(
            "SELECT * FROM orders WHERE id = ?",
            (order_id,)
        ).fetchone()

    return dict(updated_order)


# -------------------------
# Business Settings APIs
# -------------------------

@app.get("/api/settings")
def read_settings():
    return get_business_settings()


@app.put("/api/settings")
def save_settings(settings: BusinessSettingsUpdate):

    update_business_settings(
        settings.approval_threshold,
        settings.currency
    )

    return {
        "message": "Business settings updated successfully",
        **get_business_settings()
    }
