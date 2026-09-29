from app.invoice_generator import generate_invoice

test_order = {
    "id": 1,
    "customer_name": "Priya",
    "item": "Monitor",
    "quantity": 1,
    "unit_price": 12000,
}

generate_invoice(test_order)
