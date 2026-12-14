
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


BASE_DIR = Path(__file__).resolve().parent.parent
INVOICE_DIR = BASE_DIR / "invoices"


def generate_invoice(order, currency="INR"):
    """Generate a PDF invoice for a saved order."""

    INVOICE_DIR.mkdir(parents=True, exist_ok=True)

    db_id = order["id"]
    order_id = order["order_id"]
    customer = order["customer_name"]
    item = order["item"]
    quantity = order["quantity"]
    unit_price = order["unit_price"]

    total = quantity * unit_price

    file_path = INVOICE_DIR / f"invoice_{db_id}.pdf"

    # Avoid overwriting an existing invoice.
    if file_path.exists():
        print(f"Invoice already exists: {file_path}")
        return file_path

    # Generate to a temporary file before publishing it.
    temp_path = file_path.with_suffix(".tmp.pdf")

    try:
        pdf = canvas.Canvas(str(temp_path), pagesize=A4)

        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(50, 800, "INVOICE")

        pdf.setFont("Helvetica", 12)
        pdf.drawString(50, 750, f"Invoice Number: {order_id}")
        pdf.drawString(50, 725, f"Customer: {customer}")
        pdf.drawString(50, 700, f"Item: {item}")
        pdf.drawString(50, 675, f"Quantity: {quantity}")
        pdf.drawString(
            50, 650,
            f"Unit Price: {currency} {unit_price:.2f}"
        )
        pdf.drawString(
            50, 625,
            f"Total: {currency} {total:.2f}"
        )

        pdf.save()
        temp_path.replace(file_path)

        print(f"Invoice generated: {file_path}")
        return file_path

    except Exception:
        temp_path.unlink(missing_ok=True)
        raise
