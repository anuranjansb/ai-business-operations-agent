
import csv
from pathlib import Path

from playwright.sync_api import sync_playwright

from app.invoice_generator import generate_invoice


BASE_DIR = Path(__file__).resolve().parent.parent

CSV_PATH = BASE_DIR / "data" / "orders.csv"

DASHBOARD_URL = "http://127.0.0.1:8000"


# -------------------------
# Read CSV Orders
# -------------------------

def read_orders():
    """Read customer orders from CSV."""

    with open(
        CSV_PATH,
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)
        return list(reader)


# -------------------------
# Business Settings
# -------------------------

def get_business_settings(page):
    """Retrieve buyer-configured settings."""

    response = page.request.get(
        f"{DASHBOARD_URL}/api/settings"
    )

    if not response.ok:
        raise RuntimeError(
            "Unable to retrieve business settings."
        )

    return response.json()


# -------------------------
# Duplicate Detection
# -------------------------

def order_exists(page, order):
    """Check whether an order already exists."""

    response = page.request.get(
        f"{DASHBOARD_URL}/api/orders"
    )

    if not response.ok:
        raise RuntimeError(
            f"Failed to retrieve orders: {response.status}"
        )

    saved_orders = response.json()

    expected_order_id = order["order_id"].strip()

    return any(
        saved.get("order_id") == expected_order_id
        for saved in saved_orders
    )


# -------------------------
# Create Order
# -------------------------

def create_order(page, order):
    """Create order through the dashboard."""

    page.locator("#order_id").fill(
        order["order_id"].strip()
    )

    page.locator("#customer").fill(
        order["customer_name"].strip()
    )

    page.locator("#item").fill(
        order["item"].strip()
    )

    page.locator("#quantity").fill(
        str(order["quantity"])
    )

    page.locator("#price").fill(
        str(order["unit_price"])
    )

    page.get_by_role(
        "button",
        name="Create order"
    ).click()

    page.get_by_text(
        "created successfully!",
        exact=False
    ).wait_for()

    print(f"Created order {order['order_id']}")


# -------------------------
# Retrieve Saved Order
# -------------------------

def get_saved_order(page, order):
    """Retrieve saved order using business order ID."""

    response = page.request.get(
        f"{DASHBOARD_URL}/api/orders/"
        f"{order['order_id'].strip()}"
    )

    if response.status == 404:
        return None

    if not response.ok:
        raise RuntimeError(
            f"Failed to retrieve order: {response.status}"
        )

    return response.json()


# -------------------------
# Generate Invoice
# -------------------------

def generate_verified_invoice(page, order, currency):
    """
    Generate or reuse invoice.
    Mark order completed only after invoice verification.
    """

    saved_order = get_saved_order(page, order)

    if not saved_order:
        print(
            "Saved order not found. Invoice not generated."
        )
        return False

    try:

        # Generate or reuse the invoice.
        invoice_path = generate_invoice(
            saved_order,
            currency=currency
        )

        # Verify that the PDF exists.
        if (
            not invoice_path
            or not invoice_path.is_file()
            or invoice_path.stat().st_size == 0
        ):
            print("Invoice file verification failed.")
            return False

        print(
            f"Invoice verified: {invoice_path}"
        )

        # Mark order completed only after invoice verification.
        response = page.request.patch(
            f"{DASHBOARD_URL}/api/orders/"
            f"{saved_order['id']}/complete"
        )

        if not response.ok:
            print(
                "Unable to mark order completed: "
                f"{response.status} {response.text()}"
            )
            return False

        updated_order = response.json()

        if updated_order.get("status") != "completed":
            print("Order completion verification failed.")
            return False

        print(
            f"Order {order['order_id']} marked as completed."
        )

        return True

    except Exception as error:

        print(
            f"Invoice/completion error: {error}"
        )

        return False


# -------------------------
# Human Approval
# -------------------------

def request_approval(total, currency, threshold):
    """Request approval for orders above the threshold."""

    if total <= threshold:
        return True

    print(
        f"Order total: {currency} {total:.2f}"
    )

    print("Human approval required.")

    while True:

        decision = input(
            "Approve this order? (yes/no/pause): "
        ).strip().lower()

        if decision == "pause":

            print("Agent paused.")

            input("Press Enter to resume...")

            print("Agent resumed.")

        elif decision == "yes":

            print("Order approved.")
            return True

        elif decision == "no":

            print("Order rejected.")
            return False

        else:

            print(
                "Invalid choice. "
                "Enter yes, no, or pause."
            )


# -------------------------
# Main Operator
# -------------------------

def run_operator():

    orders = read_orders()

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=False
        )

        page = browser.new_page()

        try:

            page.goto(DASHBOARD_URL)

            page.wait_for_load_state("networkidle")

            # Load buyer configuration.
            settings = get_business_settings(page)

            approval_threshold = float(
                settings["approval_threshold"]
            )

            currency = settings["currency"]

            print("\n--- Business Configuration ---")

            print(
                f"Approval threshold: "
                f"{currency} {approval_threshold:.2f}"
            )

            completed = 0
            skipped = 0
            failed = 0

            for order in orders:

                order_id = order["order_id"].strip()

                customer = order["customer_name"].strip()

                print(
                    f"\nProcessing {order_id} — {customer}..."
                )

                # Check for duplicates.
                try:

                    if order_exists(page, order):

                        print(
                            f"Order {order_id} already exists. Skipping."
                        )

                        skipped += 1
                        continue

                except Exception as error:

                    print(
                        f"Duplicate check failed: {error}"
                    )

                    failed += 1
                    continue

                # Validate order data.
                try:

                    quantity = int(order["quantity"])

                    unit_price = float(
                        order["unit_price"]
                    )

                    if quantity <= 0 or unit_price <= 0:
                        raise ValueError(
                            "Quantity and unit price must be positive."
                        )

                    total = quantity * unit_price

                except (ValueError, KeyError) as error:

                    print(
                        f"Invalid order data: {error}"
                    )

                    failed += 1
                    continue

                # Human approval.
                approved = request_approval(
                    total,
                    currency,
                    approval_threshold
                )

                if not approved:

                    skipped += 1
                    continue

                # Create, verify and complete the order.
                try:

                    create_order(page, order)

                    page.reload()

                    page.wait_for_load_state("networkidle")

                    saved_order = get_saved_order(
                        page,
                        order
                    )

                    if not saved_order:

                        print(
                            f"Order {order_id} could not be verified."
                        )

                        failed += 1
                        continue

                    print(
                        f"Order {order_id} verified successfully."
                    )

                    if generate_verified_invoice(
                        page,
                        order,
                        currency
                    ):

                        completed += 1

                    else:

                        failed += 1

                except Exception as error:

                    print(
                        f"An error occurred: {error}"
                    )

                    # Recovery: check whether the order was saved.
                    try:

                        page.reload()

                        page.wait_for_load_state("networkidle")

                        saved_order = get_saved_order(
                            page,
                            order
                        )

                        if saved_order:

                            print(
                                f"Order {order_id} was saved. "
                                "Checking invoice generation..."
                            )

                            if generate_verified_invoice(
                                page,
                                order,
                                currency
                            ):

                                completed += 1

                            else:

                                failed += 1

                        else:

                            print(
                                f"Order {order_id} was not found. "
                                "Manual review required."
                            )

                            failed += 1

                    except Exception as recovery_error:

                        print("Recovery failed.")

                        print(recovery_error)

                        failed += 1

            # Execution summary.
            print("\n--- Execution Summary ---")

            print(f"Completed: {completed}")
            print(f"Skipped:   {skipped}")
            print(f"Failed:    {failed}")

        finally:

            browser.close()


if __name__ == "__main__":
    run_operator()
