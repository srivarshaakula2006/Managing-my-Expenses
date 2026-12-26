"""SQLite helpers for saving and managing personal expense records."""

import math
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator


DATABASE_PATH = Path(__file__).with_name("expenses.db")

CATEGORIES = (
    "Food",
    "Travel",
    "Shopping",
    "Education",
    "Bills",
    "Entertainment",
    "Others",
)
PAYMENT_METHODS = ("Cash", "UPI", "Card")


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
    """Open a database connection and always close it after use."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def init_db() -> None:
    """Create the expenses table when the application is first started."""
    with _connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL CHECK (length(trim(title)) > 0),
                amount REAL NOT NULL CHECK (amount > 0),
                category TEXT NOT NULL,
                expense_date TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            )
            """
        )


def _validate_expense(
    title: str,
    amount: float,
    category: str,
    expense_date: str,
    payment_method: str,
) -> tuple[str, float]:
    """Validate values before they are written to SQLite."""
    cleaned_title = title.strip()
    try:
        numeric_amount = float(amount)
    except (TypeError, ValueError) as error:
        raise ValueError("Amount must be a valid number.") from error

    if not cleaned_title:
        raise ValueError("Expense title cannot be empty.")
    if not math.isfinite(numeric_amount) or numeric_amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    if category not in CATEGORIES:
        raise ValueError("Choose a valid expense category.")
    if payment_method not in PAYMENT_METHODS:
        raise ValueError("Choose a valid payment method.")
    try:
        datetime.strptime(expense_date, "%Y-%m-%d")
    except ValueError as error:
        raise ValueError("Date must use the YYYY-MM-DD format.") from error

    return cleaned_title, numeric_amount


def add_expense(
    title: str,
    amount: float,
    category: str,
    expense_date: str,
    payment_method: str,
    description: str = "",
) -> int:
    """Insert one expense and return its database ID."""
    cleaned_title, numeric_amount = _validate_expense(
        title, amount, category, expense_date, payment_method
    )
    with _connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO expenses
                (title, amount, category, expense_date, payment_method, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                cleaned_title,
                numeric_amount,
                category,
                expense_date,
                payment_method,
                description.strip(),
            ),
        )
        return int(cursor.lastrowid)


def get_expenses() -> list[dict[str, object]]:
    """Return all expenses, newest date first."""
    with _connection() as connection:
        rows = connection.execute(
            """
            SELECT id, title, amount, category, expense_date,
                   payment_method, description
            FROM expenses
            ORDER BY expense_date DESC, id DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def update_expense(
    expense_id: int,
    title: str,
    amount: float,
    category: str,
    expense_date: str,
    payment_method: str,
    description: str = "",
) -> None:
    """Update an existing expense."""
    cleaned_title, numeric_amount = _validate_expense(
        title, amount, category, expense_date, payment_method
    )
    with _connection() as connection:
        cursor = connection.execute(
            """
            UPDATE expenses
            SET title = ?, amount = ?, category = ?, expense_date = ?,
                payment_method = ?, description = ?
            WHERE id = ?
            """,
            (
                cleaned_title,
                numeric_amount,
                category,
                expense_date,
                payment_method,
                description.strip(),
                expense_id,
            ),
        )
        if cursor.rowcount == 0:
            raise ValueError("That expense could not be found.")


def delete_expense(expense_id: int) -> None:
    """Delete an expense by its ID."""
    with _connection() as connection:
        cursor = connection.execute(
            "DELETE FROM expenses WHERE id = ?", (expense_id,)
        )
        if cursor.rowcount == 0:
            raise ValueError("That expense could not be found.")
