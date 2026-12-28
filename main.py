import json
import os
import sqlite3
import tempfile
from pathlib import Path
from fastmcp import FastMCP

mcp = FastMCP("ExpenseTracker")

# Use the OS temp directory so it works in read-only cloud environments
DB_PATH = Path(__file__).parent / "expenses.db"
CATEGORIES_PATH = Path(__file__).parent / "categories.json"


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
            """
        )
        conn.commit()


# Initialize the database immediately on import
init_db()


@mcp.tool()
def add_expense(
    date: str, amount: float, category: str, subcategory: str = "", note: str = ""
) -> str:
    """Add a new expense entry to the database. Date format: YYYY-MM-DD."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "INSERT INTO expenses (date, amount, category, subcategory, note) VALUES (?, ?, ?, ?, ?)",
            (date, amount, category, subcategory, note),
        )
        conn.commit()
        return f"Added expense #{cursor.lastrowid}: {amount} under {category} on {date}."


@mcp.tool()
def list_expenses(start_date: str, end_date: str) -> list[dict]:
    """List all expenses within an inclusive date range (YYYY-MM-DD)."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM expenses WHERE date BETWEEN ? AND ? ORDER BY date DESC",
            (start_date, end_date),
        ).fetchall()
        return [dict(row) for row in rows]


@mcp.tool()
def summarize_expenses(start_date: str, end_date: str) -> dict:
    """Summarize total spending grouped by category within a date range (YYYY-MM-DD)."""
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT category, SUM(amount) FROM expenses WHERE date BETWEEN ? AND ? GROUP BY category",
            (start_date, end_date),
        ).fetchall()
        return {category: total for category, total in rows}


@mcp.resource("expense://categories", mime_type="application/json")
def categories() -> str:
    """Provides the list of predefined expense categories."""
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return json.dumps(json.load(f), indent=2)


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)