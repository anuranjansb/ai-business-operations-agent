
import csv
from pathlib import Path

from playwright.sync_api import sync_playwright
from app.invoice_generator import generate_invoice


# Find the CSV file
BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "data" / "orders.csv"

# Local business dashboard
DASHBOARD_URL = "http://127.0.0.1:8000"


def read_orders():
    """Read customer orders from the CSV file."""

    with open(CSV_PATH, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return list(reader)


def order_exists(page, order):
    """Check whether this exact order ID already exists."""

    response = page.request.get(f"{DASHBOARD_URL}/api/orders")

    if not response.ok:
        raise RuntimeError(
            f"Failed to retrieve orders. HTTP status: {response.status}"
        )

    saved_orders = response.json()
    expected_order_id = order["order_id"].strip()

    return any(
        saved.get("order_id") == expected_order_id
        for saved in saved_orders
    )


def create_order(page, order):
    """Fill out the order form and submit it."""

    page.locator("#order_id").fill(order["order_id"].strip())
    page.locator("#customer").fill(order["customer_name"])
    page.locator("#item").fill(order["item"])
    page.locator("#quantity").fill(str(order["quantity"]))
    page.locator("#price").fill(str(order["unit_price"]))

    page.get_by_role("button", name="Create order").click()

    page.get_by_text(
        "created successfully!",
        exact=False
    ).wait_for()

    print(f"Created order {order['order_id']}")


def get_saved_order(page, order):
    """Retrieve the saved database order using its unique order ID."""

    response = page.request.get(f"{DASHBOARD_URL}/api/orders")

    if not response.ok:
        raise RuntimeError(
            f"Failed to retrieve orders. HTTP status: {response.status}"
        )

    saved_orders = response.json()
    expected_order_id = order["order_id"].strip()

    for saved in saved_orders:
        if saved.get("order_id") == expected_order_id:
            return saved

    return None


def generate_verified_invoice(page, order):
    """Generate an invoice using the saved database order."""

    saved_order = get_saved_order(page, order)

    if not saved_order:
        print("Saved order not found. Invoice not generated.")
        return False

    generate_invoice(saved_order)

    print(f"Invoice generated for {order['order_id']}")
    return True


def run_operator():
    """Run the order-processing workflow with recovery."""

    orders = read_orders()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        page = browser.new_page()

        try:
            page.goto(DASHBOARD_URL)
            page.wait_for_load_state("networkidle")

            completed = 0
            skipped = 0
            failed = 0

            for order in orders:
                order_id = order["order_id"].strip()
                customer = order["customer_name"]

                print(f"\nProcessing {order_id} — {customer}...")

                # Step 1: Check for duplicates using the unique order ID
                if order_exists(page, order):
                    print(f"Order {order_id} already exists. Skipping.")
                    skipped += 1
                    continue

                # Step 2: Calculate total
                total = (
                    int(order["quantity"])
                    * float(order["unit_price"])
                )

                # Step 3: Request approval for high-value orders
                if total > 10000:
                    print(
                        f"Order total is ₹{total:.2f}. "
                        "Approval required."
                    )

                    while True:
                        decision = input(
                            "Approve this order? (yes/no/pause): "
                        ).strip().lower()

                        if decision == "pause":
                            print(
                                "Agent paused. "
                                "Press Enter to resume..."
                            )
                            input()
                            print("Agent resumed.")
                            continue

                        elif decision == "yes":
                            print("Order approved.")
                            break

                        elif decision == "no":
                            print("Order rejected by user.")
                            skipped += 1
                            break

                        else:
                            print(
                                "Invalid choice. "
                                "Enter yes, no, or pause."
                            )

                    if decision == "no":
                        continue

                # Step 4: Create and verify the order
                try:
                    create_order(page, order)

                    page.reload()
                    page.wait_for_load_state("networkidle")

                    if order_exists(page, order):
                        print(f"Order {order_id} verified successfully.")

                        if generate_verified_invoice(page, order):
                            completed += 1
                        else:
                            failed += 1

                    else:
                        print(f"Order {order_id} could not be verified.")
                        failed += 1

                except Exception as error:
                    print(f"An error occurred: {error}")

                    # Step 5: Recovery - check whether the order was saved
                    try:
                        page.reload()
                        page.wait_for_load_state("networkidle")

                        if order_exists(page, order):
                            print(
                                f"Order {order_id} was saved despite the error. "
                                "Checking invoice generation..."
                            )

                            if generate_verified_invoice(page, order):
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
                        print(
                            "Recovery failed. "
                            "Manual review required."
                        )
                        print(recovery_error)
                        failed += 1

            # Step 6: Execution summary
            print("\n--- Execution Summary ---")
            print(f"Completed: {completed}")
            print(f"Skipped:   {skipped}")
            print(f"Failed:    {failed}")

        finally:
            browser.close()


if __name__ == "__main__":
    run_operator()
