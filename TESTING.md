# Automated workflow tests

These tests use a temporary SQLite database and a temporary invoice directory. They do not modify `data/orders.db` or the project's real `invoices/` folder.

## Install test dependencies

From the project root, activate your virtual environment and run:

```powershell
pip install -r requirements.txt
```

`httpx` is included because FastAPI's `TestClient` uses it.

## Run the tests

From the project root:

```powershell
python -m pytest -q
```

The tests cover approval below/at/above the threshold, approval rejection, duplicate order IDs, invalid order fields, invoice generation failure, missing-invoice completion rejection, retry/recovery after a temporary invoice failure, and real PDF creation.

A recovery test calls the invoice/completion function again after a simulated temporary failure. It verifies that the saved order can be completed on a later retry; it does not simulate a full interactive Playwright browser session.
