# StockWise — Inventory Control & Replenishment Planning

A practical Flask inventory management application for small businesses. It includes product and supplier records, stock movement history, low-stock alerts, sales, purchase orders, goods receipts, and CSV reporting.

## Included features

- Premium responsive dashboard with persistent dark and warm-light themes
- Theme-aware navigation, cards, tables, forms, alerts, and mobile layout

- Dashboard with product count, inventory value, low-stock alerts, and recent movements
- Product catalogue with unique SKU validation
- Category and supplier management
- Sales that reject quantities greater than available stock
- Purchase orders that **do not** change stock when created
- Partial and complete goods receipts that update stock and movement history
- Inventory report with CSV export
- Basic automated tests

## Requirements

- Python 3.10 or newer
- PostgreSQL 14+ (optional for first run; SQLite is the default)
- VS Code

## Windows setup (quick start with SQLite)

1. Extract `StockWise_Project.zip`.
2. Open the `StockWise_Project` folder in VS Code.
3. Open the VS Code terminal (PowerShell or CMD).
4. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   ```

5. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

6. Copy `.env.example` to `.env`. Set a strong `SECRET_KEY`. Leave `DATABASE_URL` commented for SQLite.
7. Start the app:

   ```powershell
   python run.py
   ```

8. Open http://127.0.0.1:5000 in your browser.

The SQLite database file `stockwise.db` is created automatically in the project folder.

## PostgreSQL setup

1. Create a database named `stockwise_db` in PostgreSQL.
2. Copy `.env.example` to `.env`.
3. Set `DATABASE_URL` in `.env` using your own PostgreSQL username, password, host, port, and database name. Example format:

   ```text
   DATABASE_URL=postgresql+psycopg://USERNAME:PASSWORD@localhost:5432/stockwise_db
   ```

4. Set a strong `SECRET_KEY`.
5. Install dependencies and run `python run.py`.

**Never commit `.env` or share database credentials.** If a database password has been exposed, change it before using the application.

## Run tests

```powershell
pytest -q
```

## Important design rules

- Creating a purchase order does not increase inventory.
- Receiving goods increases inventory and creates a `RECEIPT` stock movement.
- A sale decreases inventory and creates a `SALE` stock movement.
- Product creation with an opening quantity creates an `OPENING` movement.
- Stock cannot be sold below zero through the sales route.
- PostgreSQL supports row-level locking for the sale/receipt operations. SQLite is useful for a quick local demo but does not provide equivalent row-locking semantics.

## Current scope and limitations

This is a complete first-version learning project, not a production-ready ERP. It currently supports one product line per purchase order and one product line per sale. Authentication, role-based permissions, supplier-specific purchasing workflows, multi-item transactions, advanced audit controls, and CSRF protection are not implemented in this starter version. Do not represent those features as completed. Add and test them before claiming them in a resume or interview.

## Suggested next improvements

1. Add authentication and admin/staff role permissions.
2. Add multi-line sales and purchase orders.
3. Add Flask-WTF CSRF protection to every form.
4. Add pagination, filters, and date-range reports.
5. Add stronger integration tests against PostgreSQL, including concurrent sales.
