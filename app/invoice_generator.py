
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


BASE_DIR = Path(__file__).resolve().parent.parent
INVOICE_DIR = BASE_DIR / "invoices"
INVOICE_DIR.mkdir(exist_ok=True)


def generate_invoice(order):
    db_id = order["id"]
    order_id = order["order_id"]
    customer = order["customer_name"]
    item = order["item"]
    quantity = order["quantity"]
    unit_price = order["unit_price"]

    total = quantity * unit_price

    # Use the internal database ID for the filename.
    file_path = INVOICE_DIR / f"invoice_{db_id}.pdf"

    pdf = canvas.Canvas(str(file_path), pagesize=A4)

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(50, 800, "INVOICE")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, 750, f"Invoice Number: {order_id}")
    pdf.drawString(50, 725, f"Customer: {customer}")
    pdf.drawString(50, 700, f"Item: {item}")
    pdf.drawString(50, 675, f"Quantity: {quantity}")
    pdf.drawString(50, 650, f"Unit Price: Rs. {unit_price:.2f}")
    pdf.drawString(50, 625, f"Total: Rs. {total:.2f}")

    pdf.save()

    print(f"Invoice generated: {file_path}")
    return file_path
