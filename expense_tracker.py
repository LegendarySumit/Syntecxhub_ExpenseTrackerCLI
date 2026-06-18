"""
Expense Tracker CLI - A comprehensive personal finance management tool
Track income, expenses, and generate insightful financial reports
"""

import csv
import os
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt


class ExpenseTracker:
    """Main application class for expense tracking"""

    def __init__(self, db_path: str = "data/expenses.db"):
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        self._init_db()

    def _init_db(self):
        """Initialize SQLite database"""
        Path(self.db_path).parent.mkdir(exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()

        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                type TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()

    def add_transaction(
        self, date: str, type_: str, category: str, amount: float, description: str = ""
    ):
        """Add a transaction (income or expense)"""
        try:
            datetime.strptime(date, "%Y-%m-%d")
            self.cursor.execute(
                """
                INSERT INTO transactions (date, type, category, amount, description)
                VALUES (?, ?, ?, ?, ?)
            """,
                (date, type_, category, amount, description),
            )
            self.conn.commit()
            print(f"✅ {type_.capitalize()} of ${amount:.2f} added successfully!")
            return True
        except ValueError:
            print("❌ Invalid date format. Use YYYY-MM-DD")
            return False

    def view_transactions(self, limit: int = None):
        """View all transactions"""
        self.cursor.execute("""
            SELECT id, date, type, category, amount, description
            FROM transactions ORDER BY date DESC
        """)
        transactions = self.cursor.fetchall()

        if not transactions:
            print("📭 No transactions found.")
            return

        if limit:
            transactions = transactions[:limit]

        print("\n" + "=" * 80)
        print(
            f"{'ID':<5} {'Date':<12} {'Type':<10} {'Category':<15} {'Amount':<12} {'Description':<25}"
        )
        print("=" * 80)

        for row in transactions:
            id_, date, type_, category, amount, desc = row
            type_emoji = "💰" if type_ == "income" else "💸"
            print(
                f"{id_:<5} {date:<12} {type_emoji} {type_:<8} {category:<15} ${amount:>10.2f} {desc[:24]:<25}"
            )

        print("=" * 80 + "\n")

    def monthly_summary(self, year: int = None, month: int = None):
        """Generate monthly summary"""
        if not year:
            year = datetime.now().year
        if not month:
            month = datetime.now().month

        self.cursor.execute(
            """
            SELECT type, SUM(amount)
            FROM transactions
            WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?
            GROUP BY type
        """,
            (str(year).zfill(4), str(month).zfill(2)),
        )

        results = self.cursor.fetchall()
        income, expense = 0, 0

        for type_, total in results:
            if type_ == "income":
                income = total
            else:
                expense = total

        balance = income - expense

        print("\n" + "=" * 50)
        print(f"📊 Monthly Summary - {datetime(year, month, 1).strftime('%B %Y')}")
        print("=" * 50)
        print(f"💰 Total Income:     ${income:>10.2f}")
        print(f"💸 Total Expenses:   ${expense:>10.2f}")
        print(f"📈 Balance:          ${balance:>10.2f}")
        print("=" * 50 + "\n")

        return {"income": income, "expense": expense, "balance": balance}

    def category_summary(self, year: int = None, month: int = None):
        """Generate category-wise summary"""
        if not year:
            year = datetime.now().year
        if not month:
            month = datetime.now().month

        self.cursor.execute(
            """
            SELECT category, type, SUM(amount)
            FROM transactions
            WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?
            GROUP BY category, type
            ORDER BY type, SUM(amount) DESC
        """,
            (str(year).zfill(4), str(month).zfill(2)),
        )

        results = self.cursor.fetchall()

        if not results:
            print(
                f"📭 No transactions found for {datetime(year, month, 1).strftime('%B %Y')}"
            )
            return

        print("\n" + "=" * 50)
        print(f"🏷️  Category Summary - {datetime(year, month, 1).strftime('%B %Y')}")
        print("=" * 50)

        current_type = None
        for category, type_, amount in results:
            if type_ != current_type:
                current_type = type_
                emoji = "💰" if type_ == "income" else "💸"
                print(f"\n{emoji} {type_.upper()}:")
                print("-" * 50)

            print(f"  {category:<20} ${amount:>10.2f}")

        print("=" * 50 + "\n")

    def export_csv(self, filename: str = None):
        """Export transactions to CSV"""
        if not filename:
            filename = (
                f"reports/expenses_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )

        Path(filename).parent.mkdir(exist_ok=True)

        self.cursor.execute("""
            SELECT date, type, category, amount, description
            FROM transactions ORDER BY date DESC
        """)

        transactions = self.cursor.fetchall()

        if not transactions:
            print("📭 No transactions to export.")
            return

        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Date", "Type", "Category", "Amount", "Description"])
            writer.writerows(transactions)

        print(f"✅ Exported {len(transactions)} transactions to {filename}")

    def generate_pie_chart(self, year: int = None, month: int = None):
        """Generate pie chart for expense breakdown"""
        if not year:
            year = datetime.now().year
        if not month:
            month = datetime.now().month

        self.cursor.execute(
            """
            SELECT category, SUM(amount)
            FROM transactions
            WHERE type = 'expense' AND strftime('%Y', date) = ? AND strftime('%m', date) = ?
            GROUP BY category
            ORDER BY SUM(amount) DESC
        """,
            (str(year).zfill(4), str(month).zfill(2)),
        )

        results = self.cursor.fetchall()

        if not results:
            print(
                f"📭 No expenses found for {datetime(year, month, 1).strftime('%B %Y')}"
            )
            return

        categories = [row[0] for row in results]
        amounts = [row[1] for row in results]

        plt.figure(figsize=(10, 7))
        colors = plt.cm.Set3(range(len(categories)))
        plt.pie(
            amounts, labels=categories, autopct="%1.1f%%", colors=colors, startangle=90
        )
        plt.title(
            f"Expense Breakdown - {datetime(year, month, 1).strftime('%B %Y')}",
            fontsize=16,
            fontweight="bold",
        )
        plt.tight_layout()

        chart_file = (
            f"reports/expense_chart_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        )
        Path(chart_file).parent.mkdir(exist_ok=True)
        plt.savefig(chart_file, dpi=300, bbox_inches="tight")
        print(f"✅ Pie chart saved to {chart_file}")
        plt.show()

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


def display_menu():
    """Display main menu"""
    print("\n" + "=" * 50)
    print("💰 EXPENSE TRACKER CLI - Main Menu")
    print("=" * 50)
    print("1. ➕ Add Income")
    print("2. ➖ Add Expense")
    print("3. 📋 View Transactions")
    print("4. 📊 Monthly Summary")
    print("5. 🏷️  Category Summary")
    print("6. 📁 Export to CSV")
    print("7. 📈 Generate Pie Chart")
    print("8. ❌ Exit")
    print("=" * 50)


def main():
    """Main application loop"""
    tracker = ExpenseTracker()

    print("\n" + "🎉 Welcome to Expense Tracker CLI! 🎉".center(50))
    print("Track your finances with ease\n".center(50))

    while True:
        display_menu()
        choice = input("Select an option (1-8): ").strip()

        if choice == "1":
            # Add Income
            try:
                date = input(
                    "Enter date (YYYY-MM-DD) [Today]: "
                ).strip() or datetime.now().strftime("%Y-%m-%d")
                category = (
                    input(
                        "Enter income category (Salary/Freelance/Investment/Other): "
                    ).strip()
                    or "Other"
                )
                amount = float(input("Enter amount (numbers only): $"))
                description = input("Enter description (optional): ").strip()
                tracker.add_transaction(date, "income", category, amount, description)
            except ValueError:
                print("❌ Invalid input. Please try again.")

        elif choice == "2":
            # Add Expense
            try:
                date = input(
                    "Enter date (YYYY-MM-DD) [Today]: "
                ).strip() or datetime.now().strftime("%Y-%m-%d")
                category = (
                    input(
                        "Enter expense category (Food/Transport/Entertainment/Utilities/Health/Other): "
                    ).strip()
                    or "Other"
                )
                amount = float(input("Enter amount (numbers only): $"))
                description = input("Enter description (optional): ").strip()
                tracker.add_transaction(date, "expense", category, amount, description)
            except ValueError:
                print("❌ Invalid input. Please try again.")

        elif choice == "3":
            # View Transactions
            limit_input = input(
                "View last N transactions (press Enter for all): "
            ).strip()
            limit = int(limit_input) if limit_input.isdigit() else None
            tracker.view_transactions(limit)

        elif choice == "4":
            # Monthly Summary
            try:
                month_input = input("Enter month (1-12) [Current]: ").strip()
                year_input = input("Enter year [Current]: ").strip()

                month = int(month_input) if month_input else datetime.now().month
                year = int(year_input) if year_input else datetime.now().year

                if 1 <= month <= 12:
                    tracker.monthly_summary(year, month)
                else:
                    print("❌ Invalid month. Please enter 1-12.")
            except ValueError:
                print("❌ Invalid input.")

        elif choice == "5":
            # Category Summary
            try:
                month_input = input("Enter month (1-12) [Current]: ").strip()
                year_input = input("Enter year [Current]: ").strip()

                month = int(month_input) if month_input else datetime.now().month
                year = int(year_input) if year_input else datetime.now().year

                if 1 <= month <= 12:
                    tracker.category_summary(year, month)
                else:
                    print("❌ Invalid month. Please enter 1-12.")
            except ValueError:
                print("❌ Invalid input.")

        elif choice == "6":
            # Export to CSV
            tracker.export_csv()

        elif choice == "7":
            # Generate Pie Chart
            try:
                month_input = input("Enter month (1-12) [Current]: ").strip()
                year_input = input("Enter year [Current]: ").strip()

                month = int(month_input) if month_input else datetime.now().month
                year = int(year_input) if year_input else datetime.now().year

                if 1 <= month <= 12:
                    tracker.generate_pie_chart(year, month)
                else:
                    print("❌ Invalid month. Please enter 1-12.")
            except ValueError:
                print("❌ Invalid input.")

        elif choice == "8":
            # Exit
            tracker.close()
            print("\n👋 Thank you for using Expense Tracker CLI!")
            print("💡 Tip: Manage your finances wisely! 💡\n")
            break

        else:
            print("❌ Invalid option. Please select 1-8.")


if __name__ == "__main__":
    main()
