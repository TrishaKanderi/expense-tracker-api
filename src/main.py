"""Smart Expense Tracker API.

Endpoints:
  POST   /expenses                 - add an expense
  GET    /expenses                 - list all expenses (optional ?category=)
  GET    /expenses/{id}            - get a single expense
  DELETE /expenses/{id}            - delete an expense
  GET    /expenses/totals/summary  - overall total + total by category
"""
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from .models import CategoryTotal, Expense, ExpenseCreate, TotalsResponse
from .storage import ExpenseStore

app = FastAPI(
    title="Smart Expense Tracker API",
    description="A small REST API for tracking personal expenses.",
    version="1.0.0",
)

store = ExpenseStore()


@app.post("/expenses", response_model=Expense, status_code=201)
def add_expense(expense: ExpenseCreate) -> Expense:
    """Add a new expense."""
    return store.add(expense)


@app.get("/expenses", response_model=list[Expense])
def list_expenses(
    category: Optional[str] = Query(
        None, description="Filter expenses by category (case-insensitive)"
    )
) -> list[Expense]:
    """List all expenses, optionally filtered by category."""
    return store.list_all(category=category)


@app.get("/expenses/totals/summary", response_model=TotalsResponse)
def get_totals() -> TotalsResponse:
    """Calculate overall total and totals broken down by category.

    NOTE: this route is registered before /expenses/{expense_id} so that
    "totals" isn't swallowed as a path parameter and parsed as an int.
    """
    expenses = store.list_all()
    overall = round(sum(e.amount for e in expenses), 2)
    by_category: dict[str, float] = {}
    for e in expenses:
        by_category[e.category] = by_category.get(e.category, 0) + e.amount
    breakdown = [
        CategoryTotal(category=cat, total=round(total, 2))
        for cat, total in sorted(by_category.items())
    ]
    return TotalsResponse(overall_total=overall, by_category=breakdown)


@app.get("/expenses/{expense_id}", response_model=Expense)
def get_expense(expense_id: int) -> Expense:
    """Get a single expense by id."""
    expense = store.get(expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail=f"Expense {expense_id} not found")
    return expense


@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int):
    """Delete an expense by id."""
    deleted = store.delete(expense_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Expense {expense_id} not found")
    return JSONResponse(status_code=204, content=None)


@app.get("/health")
def health_check():
    """Basic health check, useful for smoke-testing deployment."""
    return {"status": "ok"}
