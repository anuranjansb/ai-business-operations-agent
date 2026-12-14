from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import database, invoice_generator, operator
from app.main import app


@pytest.fixture()
def isolated_app(tmp_path, monkeypatch):
    """Use a fresh SQLite database and invoice directory for every test."""
    db_path = tmp_path / "test_orders.db"
    invoice_dir = tmp_path / "invoices"

    monkeypatch.setattr(database, "DB_PATH", db_path)
    monkeypatch.setattr(invoice_generator, "INVOICE_DIR", invoice_dir)
    monkeypatch.setattr("app.main.INVOICE_DIR", invoice_dir)

    database.initialize_database()

    with TestClient(app) as client:
        yield client, invoice_dir


def sample_order(order_id="TEST-ORDER-001", **overrides):
    payload = {
        "order_id": order_id,
        "customer_name": "Test Customer",
        "item": "USB Hub",
        "quantity": 1,
        "unit_price": 5000,
    }
    payload.update(overrides)
    return payload


def create_saved_order(client, order_id="TEST-ORDER-001", **overrides):
    response = client.post(
        "/api/orders",
        json=sample_order(order_id, **overrides),
    )
    assert response.status_code == 201
    return response.json()


# 1–3. Approval threshold behavior

def test_order_below_threshold_does_not_request_approval(monkeypatch):
    monkeypatch.setattr(
        "builtins.input",
        lambda *_: pytest.fail("Approval should not be requested"),
    )
    assert operator.request_approval(99, "INR", 100) is True


def test_order_at_exact_threshold_does_not_request_approval(monkeypatch):
    monkeypatch.setattr(
        "builtins.input",
        lambda *_: pytest.fail("Approval should not be requested"),
    )
    assert operator.request_approval(100, "INR", 100) is True


def test_order_above_threshold_requires_human_approval(monkeypatch):
    answers = iter(["yes"])
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))
    assert operator.request_approval(101, "AED", 100) is True


def test_order_above_threshold_can_be_rejected(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *_: "no")
    assert operator.request_approval(101, "AED", 100) is False


# 4. Duplicate prevention

def test_duplicate_order_id_is_rejected(isolated_app):
    client, _ = isolated_app
    create_saved_order(client, "DUPLICATE-001")

    response = client.post(
        "/api/orders",
        json=sample_order("DUPLICATE-001"),
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "This order ID already exists."


# 5. Invalid order data

@pytest.mark.parametrize(
    "overrides",
    [
        {"quantity": 0},
        {"quantity": -1},
        {"unit_price": 0},
        {"unit_price": -10},
        {"customer_name": "   "},
        {"item": "   "},
        {"order_id": "   "},
    ],
)
def test_invalid_order_data_is_rejected(isolated_app, overrides):
    client, _ = isolated_app
    payload = sample_order(**overrides)

    response = client.post("/api/orders", json=payload)

    assert response.status_code == 422


# 6. Invoice generation failure must not complete an order

def test_invoice_generation_failure_keeps_order_pending(
    isolated_app, monkeypatch
):
    client, _ = isolated_app
    saved = create_saved_order(client, "INVOICE-FAIL-001")

    class FakeResponse:
        def __init__(self, response):
            self._response = response
            self.status = response.status_code
            self.ok = response.is_success

        def json(self):
            return self._response.json()

        def text(self):
            return self._response.text

    class FakeRequest:
        def get(self, url):
            response = client.get(url.replace(operator.DASHBOARD_URL, ""))
            return FakeResponse(response)

        def patch(self, url):
            response = client.patch(url.replace(operator.DASHBOARD_URL, ""))
            return FakeResponse(response)

    page = SimpleNamespace(request=FakeRequest())

    def fail_invoice(*args, **kwargs):
        raise OSError("Simulated PDF write failure")

    monkeypatch.setattr(operator, "generate_invoice", fail_invoice)

    result = operator.generate_verified_invoice(
        page,
        {"order_id": saved["order_id"]},
        "INR",
    )

    assert result is False
    assert client.get(f"/api/orders/{saved['order_id']}").json()["status"] == "pending"


# 7. Completion API must reject an order without an invoice

def test_completion_is_rejected_when_invoice_is_missing(isolated_app):
    client, _ = isolated_app
    saved = create_saved_order(client, "NO-INVOICE-001")

    response = client.patch(
        f"/api/orders/{saved['id']}/complete"
    )

    assert response.status_code == 409
    assert "Invoice has not been generated" in response.json()["detail"]
    assert client.get(f"/api/orders/{saved['order_id']}").json()["status"] == "pending"


# 8. Recovery: a retry can generate the invoice and complete the saved order

def test_saved_order_can_recover_after_invoice_failure(
    isolated_app, monkeypatch
):
    client, invoice_dir = isolated_app
    saved = create_saved_order(client, "RECOVERY-001")

    class FakeResponse:
        def __init__(self, response):
            self._response = response
            self.status = response.status_code
            self.ok = response.is_success

        def json(self):
            return self._response.json()

        def text(self):
            return self._response.text

    class FakeRequest:
        def get(self, url):
            response = client.get(url.replace(operator.DASHBOARD_URL, ""))
            return FakeResponse(response)

        def patch(self, url):
            response = client.patch(url.replace(operator.DASHBOARD_URL, ""))
            return FakeResponse(response)

    page = SimpleNamespace(request=FakeRequest())
    attempts = {"count": 0}

    def fail_once_then_write_invoice(order, currency="INR"):
        attempts["count"] += 1
        path = invoice_dir / f"invoice_{order['id']}.pdf"
        if attempts["count"] == 1:
            raise OSError("Simulated temporary invoice failure")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"%PDF-1.4 test invoice")
        return path

    monkeypatch.setattr(
        operator,
        "generate_invoice",
        fail_once_then_write_invoice,
    )

    order = {"order_id": saved["order_id"]}

    first_attempt = operator.generate_verified_invoice(page, order, "INR")
    assert first_attempt is False
    assert client.get(f"/api/orders/{saved['order_id']}").json()["status"] == "pending"

    second_attempt = operator.generate_verified_invoice(page, order, "INR")
    assert second_attempt is True
    assert client.get(f"/api/orders/{saved['order_id']}").json()["status"] == "completed"


def test_invoice_generator_creates_a_nonempty_pdf(isolated_app):
    client, invoice_dir = isolated_app
    saved = create_saved_order(client, "REAL-PDF-001")

    invoice_path = invoice_generator.generate_invoice(
        saved,
        currency="AED",
    )

    assert invoice_path.is_file()
    assert invoice_path.stat().st_size > 0
    assert invoice_path.read_bytes().startswith(b"%PDF")
