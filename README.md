# Personal Expense Tracker

A beginner-friendly expense tracker built with Python, Streamlit, SQLite,
Pandas, and Matplotlib. Expense records are saved in a local SQLite database
so they remain available after the app is closed.

## Project structure

- `app.py` — Streamlit user interface: dashboard, expense forms, search and
  filters, reports, charts, and CSV downloads.
- `database.py` — SQLite database creation and parameterized create, read,
  update, and delete operations. It validates expense details before saving.
- `requirements.txt` — Python packages needed to run the application.
- `README.md` — Setup, database, test, and run instructions.
- `expenses.db` — Created automatically beside `app.py` on first run; contains
  your saved expense records and should not be deleted unless you want to erase
  your data.

## Features

- Dashboard totals for all-time spending, current-month spending, and number of
  transactions.
- Category spending bar and pie charts.
- Add, edit, and confirmed-delete actions for Food, Travel, Shopping,
  Education, Bills, Entertainment, and Others.
- Search by title or description; filter by category and date range; sort by
  date or amount.
- Monthly reports with category analysis and CSV downloads for one month or
  all saved records.

## 1. Create a Python environment

Python 3.10 or newer is recommended. Open PowerShell in this project folder:

```powershell
cd C:\Users\HP\OneDrive\Desktop\expenses
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use the environment's Python executable
directly instead: `.venv\Scripts\python.exe`.

## 2. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The standard Python library provides SQLite; no separate database server or
SQLite package is needed.

## 3. Create the database

The database and `expenses` table are created automatically when the app
starts. To initialize them separately, run:

```powershell
python -c "from database import init_db; init_db(); print('Database is ready.')"
```

This creates `expenses.db` in the project folder. Running the command again
does not delete existing records.

## 4. Run the application

```powershell
streamlit run app.py
```

Streamlit opens the app in your browser. If it does not, open the local URL
printed in the terminal (usually `http://localhost:8501`).

## 5. Test the application

1. Start the app and confirm the dashboard loads with zero-valued metrics.
2. Add an expense with a title, positive amount, category, date, and payment
   method. Confirm the success message and dashboard update.
3. Add a second expense in a different category and month if available; check
   that the category charts and monthly report update.
4. On **View Expenses**, search by title, filter by category and date, and try
   each sort order.
5. On **Manage Expenses**, edit a saved record and confirm the updated value;
   then check the confirmation box and delete a test record.
6. On **Reports**, select a month and download that month's CSV and the full
   expense CSV. Open the files to confirm the saved records are present.
7. Stop and restart Streamlit. The remaining records should still be present,
   demonstrating that SQLite saved them permanently.
