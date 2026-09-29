
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.database import get_connection, initialize_database

app = FastAPI(title="AI Business Operations Agent")

BASE_DIR = Path(__file__).resolve().parent

# Serve CSS and other static files
app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


# Data format required to create an order
class OrderCreate(BaseModel):
    order_id: str = Field(min_length=1)
    customer_name: str = Field(min_length=1)
    item: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0)


@app.on_event("startup")
def startup():
    initialize_database()


# Display the dashboard
@app.get("/")
def dashboard():
    return FileResponse(BASE_DIR / "templates" / "dashboard.html")


# Retrieve all orders
@app.get("/api/orders")
def get_orders():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM orders ORDER BY id DESC"
        ).fetchall()

    return [dict(row) for row in rows]


# Create a new order
@app.post("/api/orders", status_code=201)
def create_order(order: OrderCreate):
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
                    order.order_id,
                    order.customer_name,
                    order.item,
                    order.quantity,
                    order.unit_price,
                ),
            )

            row = connection.execute(
                "SELECT * FROM orders WHERE order_id = ?",
                (order.order_id,),
            ).fetchone()

        return dict(row)

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="This order ID already exists.",
        )


# Mark an order as completed
@app.patch("/api/orders/{order_id}/complete")
def complete_order(order_id: int):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE orders
            SET status = 'completed'
            WHERE id = ?
            """,
            (order_id,),
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Order not found",
            )

        row = connection.execute(
            "SELECT * FROM orders WHERE id = ?",
            (order_id,),
        ).fetchone()

    return dict(row)
