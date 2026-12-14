
from pathlib import Path

from app.invoice_generator import generate_invoice


test_order = {
    "id": 1,
    "order_id": "TEST-001",
    "customer_name": "Priya",
    "item": "Monitor",
    "quantity": 1,
    "unit_price": 12000,
}

invoice_path = generate_invoice(
    test_order,
    currency="INR"
)

assert invoice_path.exists(), "Invoice was not generated."
assert invoice_path.stat().st_size > 0, "Invoice is empty."

print("Invoice test passed!")
print(f"Generated file: {invoice_path}")
