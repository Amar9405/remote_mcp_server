import json
import os
import sqlite3
import tempfile
from pathlib import Path

import aiosqlite
from fastmcp import FastMCP

mcp = FastMCP("ExpenseTracker")

# Use the OS temp directory so it works in read-only cloud environments
DB_PATH = os.path.join(tempfile.gettempdir(), "expenses.db")
CATEGORIES_PATH = Path(__file__).parent / "categories.json"


# Keep startup table creation sync (runs once when the file loads)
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


init_db()


@mcp.tool()
async def add_expense(
    date: str, amount: float, category: str, subcategory: str = "", note: str = ""
) -> str:
    """Add a new expense entry to the database. Date format: YYYY-MM-DD."""
    async with aiosqlite.connect(DB_PATH) as conn:
        cursor = await conn.execute(
            "INSERT INTO expenses (date, amount, category, subcategory, note) VALUES (?, ?, ?, ?, ?)",
            (date, amount, category, subcategory, note),
        )
        await conn.commit()
        return f"Added expense #{cursor.lastrowid}: {amount} under {category} on {date}."


@mcp.tool()
async def list_expenses(start_date: str, end_date: str) -> list[dict]:
    """List all expenses within an inclusive date range (YYYY-MM-DD)."""
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute(
            "SELECT * FROM expenses WHERE date BETWEEN ? AND ? ORDER BY date DESC",
            (start_date, end_date),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


@mcp.tool()
async def summarize_expenses(start_date: str, end_date: str) -> dict:
    """Summarize total spending grouped by category within a date range (YYYY-MM-DD)."""
    async with aiosqlite.connect(DB_PATH) as conn:
        cursor = await conn.execute(
            "SELECT category, SUM(amount) FROM expenses WHERE date BETWEEN ? AND ? GROUP BY category",
            (start_date, end_date),
        )
        rows = await cursor.fetchall()
        return {category: total for category, total in rows}


@mcp.resource("expense://categories", mime_type="application/json")
def categories() -> str:
    """Provides the list of predefined expense categories."""
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return json.dumps(json.load(f), indent=2)


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)