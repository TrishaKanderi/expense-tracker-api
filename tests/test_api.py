"""Test suite for the Smart Expense Tracker API.

Uses FastAPI's TestClient (built on httpx) against an isolated store
pointed at a temp JSON file, so tests never touch data/expenses.json
and don't interfere with each other.
"""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.main import app, store  # noqa: E402


@pytest.fixture(autouse=True)
def clean_store(tmp_path, monkeypatch):
    """Reset the store to a fresh, empty temp-file-backed instance for every test."""
    from src.storage import ExpenseStore

    fresh_store = ExpenseStore(data_file=tmp_path / "expenses.json")
    monkeypatch.setattr("src.main.store", fresh_store)
    yield fresh_store


@pytest.fixture
def client():
    return TestClient(app)


SAMPLE_EXPENSE = {
    "title": "Groceries",
    "amount": 45.50,
    "category": "Food",
    "date": "2026-07-01",
}


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_add_expense(client):
    resp = client.post("/expenses", json=SAMPLE_EXPENSE)
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] == 1
    assert body["title"] == "Groceries"
    assert body["amount"] == 45.50
    assert body["category"] == "Food"
    assert body["date"] == "2026-07-01"


def test_add_expense_rejects_negative_amount(client):
    bad = {**SAMPLE_EXPENSE, "amount": -10}
    resp = client.post("/expenses", json=bad)
    assert resp.status_code == 422


def test_add_expense_rejects_zero_amount(client):
    bad = {**SAMPLE_EXPENSE, "amount": 0}
    resp = client.post("/expenses", json=bad)
    assert resp.status_code == 422


def test_add_expense_rejects_blank_title(client):
    bad = {**SAMPLE_EXPENSE, "title": "   "}
    resp = client.post("/expenses", json=bad)
    assert resp.status_code == 422


def test_add_expense_rejects_missing_fields(client):
    resp = client.post("/expenses", json={"title": "Incomplete"})
    assert resp.status_code == 422


def test_add_expense_rejects_invalid_date(client):
    bad = {**SAMPLE_EXPENSE, "date": "not-a-date"}
    resp = client.post("/expenses", json=bad)
    assert resp.status_code == 422


def test_list_expenses_empty(client):
    resp = client.get("/expenses")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_expenses_after_adding(client):
    client.post("/expenses", json=SAMPLE_EXPENSE)
    client.post("/expenses", json={**SAMPLE_EXPENSE, "title": "Bus ticket", "category": "Transport", "amount": 20})
    resp = client.get("/expenses")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_filter_expenses_by_category(client):
    client.post("/expenses", json=SAMPLE_EXPENSE)
    client.post("/expenses", json={**SAMPLE_EXPENSE, "title": "Bus ticket", "category": "Transport", "amount": 20})
    resp = client.get("/expenses", params={"category": "Food"})
    assert resp.status_code == 200
    results = resp.json()
    assert len(results) == 1
    assert results[0]["title"] == "Groceries"


def test_filter_expenses_by_category_case_insensitive(client):
    client.post("/expenses", json=SAMPLE_EXPENSE)
    resp = client.get("/expenses", params={"category": "food"})
    assert len(resp.json()) == 1


def test_filter_expenses_by_unknown_category_returns_empty(client):
    client.post("/expenses", json=SAMPLE_EXPENSE)
    resp = client.get("/expenses", params={"category": "Nonexistent"})
    assert resp.json() == []


def test_get_single_expense(client):
    created = client.post("/expenses", json=SAMPLE_EXPENSE).json()
    resp = client.get(f"/expenses/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "Groceries"


def test_get_single_expense_not_found(client):
    resp = client.get("/expenses/999")
    assert resp.status_code == 404


def test_delete_expense(client):
    created = client.post("/expenses", json=SAMPLE_EXPENSE).json()
    resp = client.delete(f"/expenses/{created['id']}")
    assert resp.status_code == 204
    resp = client.get(f"/expenses/{created['id']}")
    assert resp.status_code == 404


def test_delete_expense_not_found(client):
    resp = client.delete("/expenses/999")
    assert resp.status_code == 404


def test_totals_overall_and_by_category(client):
    client.post("/expenses", json={**SAMPLE_EXPENSE, "amount": 50, "category": "Food"})
    client.post("/expenses", json={**SAMPLE_EXPENSE, "amount": 30, "category": "Food"})
    client.post("/expenses", json={**SAMPLE_EXPENSE, "amount": 20, "category": "Transport"})

    resp = client.get("/expenses/totals/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["overall_total"] == 100
    by_cat = {c["category"]: c["total"] for c in body["by_category"]}
    assert by_cat == {"Food": 80, "Transport": 20}


def test_totals_when_no_expenses(client):
    resp = client.get("/expenses/totals/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["overall_total"] == 0
    assert body["by_category"] == []


def test_ids_increment_and_are_not_reused_after_delete(client):
    first = client.post("/expenses", json=SAMPLE_EXPENSE).json()
    client.delete(f"/expenses/{first['id']}")
    second = client.post("/expenses", json=SAMPLE_EXPENSE).json()
    assert second["id"] != first["id"]
