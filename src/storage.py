"""Simple JSON-file backed storage for expenses.

Kept deliberately small: this is not meant to be a real database layer,
just enough persistence so data survives a server restart, as allowed by
the assignment ("in memory or a local JSON file; no database required").
"""
import json
import threading
from pathlib import Path
from typing import Optional

from .models import Expense, ExpenseCreate

DEFAULT_DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "expenses.json"


class ExpenseStore:
    def __init__(self, data_file: Optional[Path] = None):
        self.data_file = Path(data_file) if data_file else DEFAULT_DATA_FILE
        self._lock = threading.Lock()
        self._expenses: dict[int, Expense] = {}
        self._next_id = 1
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self) -> None:
        if not self.data_file.exists():
            return
        try:
            raw = json.loads(self.data_file.read_text())
        except (json.JSONDecodeError, OSError):
            return
        for item in raw:
            expense = Expense(**item)
            self._expenses[expense.id] = expense
        if self._expenses:
            self._next_id = max(self._expenses.keys()) + 1

    def _persist(self) -> None:
        payload = [json.loads(e.model_dump_json()) for e in self._expenses.values()]
        self.data_file.write_text(json.dumps(payload, indent=2, default=str))

    def add(self, expense_in: ExpenseCreate) -> Expense:
        with self._lock:
            expense = Expense(id=self._next_id, **expense_in.model_dump())
            self._expenses[expense.id] = expense
            self._next_id += 1
            self._persist()
            return expense

    def list_all(self, category: Optional[str] = None) -> list[Expense]:
        items = list(self._expenses.values())
        if category:
            items = [e for e in items if e.category.lower() == category.lower()]
        return sorted(items, key=lambda e: e.id)

    def get(self, expense_id: int) -> Optional[Expense]:
        return self._expenses.get(expense_id)

    def delete(self, expense_id: int) -> bool:
        with self._lock:
            if expense_id in self._expenses:
                del self._expenses[expense_id]
                self._persist()
                return True
            return False

    def clear(self) -> None:
        """Used by tests to reset state between runs."""
        with self._lock:
            self._expenses.clear()
            self._next_id = 1
            self._persist()
