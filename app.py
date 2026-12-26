"""Streamlit interface for the Personal Expense Tracker."""

import sqlite3
from datetime import date

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from database import (
    CATEGORIES,
    PAYMENT_METHODS,
    add_expense,
    delete_expense,
    get_expenses,
    init_db,
    update_expense,
)


st.set_page_config(
    page_title="Personal Expense Tracker",
    page_icon="💸",
    layout="wide",
)

CHART_COLORS = [
    "#2E7D7D",
    "#E4A853",
    "#5577A6",
    "#C96B68",
    "#7E6CA8",
    "#6A9B70",
    "#8B969F",
]


def load_expense_data() -> pd.DataFrame | None:
    """Load saved expenses into a DataFrame for filtering and charts."""
    try:
        records = get_expenses()
    except sqlite3.Error as error:
        st.error(f"Could not load expenses from the database: {error}")
        return None

    columns = [
        "id",
        "title",
        "amount",
        "category",
        "expense_date",
        "payment_method",
        "description",
    ]
    expenses = pd.DataFrame(records, columns=columns)
    if not expenses.empty:
        expenses["expense_date"] = pd.to_datetime(expenses["expense_date"])
        expenses["amount"] = pd.to_numeric(expenses["amount"])
    return expenses


def show_expense_table(expenses: pd.DataFrame) -> None:
    """Display expenses in a readable table."""
    display_data = expenses.copy()
    if not display_data.empty:
        display_data["expense_date"] = display_data["expense_date"].dt.strftime(
            "%Y-%m-%d"
        )
    st.dataframe(
        display_data,
        width="stretch",
        hide_index=True,
        column_config={
            "id": st.column_config.NumberColumn("ID", format="%d"),
            "amount": st.column_config.NumberColumn("Amount", format="₹%.2f"),
            "expense_date": st.column_config.TextColumn("Date"),
        },
    )


def show_category_charts(expenses: pd.DataFrame, title: str) -> None:
    """Draw category spending as a bar chart and a pie chart."""
    if expenses.empty:
        st.info("There is no spending data for this period yet.")
        return

    totals = expenses.groupby("category")["amount"].sum().sort_values(
        ascending=False
    )
    chart_colors = CHART_COLORS[: len(totals)]
    bar_column, pie_column = st.columns(2)

    with bar_column:
        figure, axis = plt.subplots(figsize=(7, 4))
        totals.sort_values().plot.barh(ax=axis, color=CHART_COLORS[0])
        axis.set_title(title)
        axis.set_xlabel("Amount (₹)")
        axis.set_ylabel("")
        figure.tight_layout()
        st.pyplot(figure, clear_figure=True)
        plt.close(figure)

    with pie_column:
        figure, axis = plt.subplots(figsize=(7, 4))
        axis.pie(
            totals.values,
            labels=totals.index,
            autopct="%1.1f%%",
            startangle=90,
            colors=chart_colors,
        )
        axis.set_title("Share of spending by category")
        figure.tight_layout()
        st.pyplot(figure, clear_figure=True)
        plt.close(figure)


def page_dashboard(expenses: pd.DataFrame) -> None:
    st.title("💸 Personal Expense Tracker")
    st.caption("A clear view of where your money goes.")

    today = date.today()
    current_month = (
        expenses["expense_date"].dt.year.eq(today.year)
        & expenses["expense_date"].dt.month.eq(today.month)
        if not expenses.empty
        else pd.Series(dtype=bool)
    )
    monthly_total = (
        float(expenses.loc[current_month, "amount"].sum())
        if not expenses.empty
        else 0.0
    )
    total = float(expenses["amount"].sum()) if not expenses.empty else 0.0

    metric_total, metric_month, metric_count = st.columns(3)
    metric_total.metric("Total expenses", f"₹{total:,.2f}")
    metric_month.metric("This month", f"₹{monthly_total:,.2f}")
    metric_count.metric("Transactions", f"{len(expenses):,}")

    st.subheader("Spending by category")
    show_category_charts(expenses, "Total spending by category")
    if not expenses.empty:
        st.subheader("Latest transactions")
        show_expense_table(expenses.head(5))
    else:
        st.info("No expenses yet. Choose **Add Expense** in the sidebar to begin.")


def page_add_expense() -> None:
    st.title("➕ Add an expense")
    st.write("Record a purchase or bill to keep your reports up to date.")

    with st.form("add_expense_form", clear_on_submit=True):
        title = st.text_input("Expense title", max_chars=100)
        amount = st.number_input("Amount (₹)", min_value=0.01, step=1.00)
        category = st.selectbox("Category", CATEGORIES)
        expense_date = st.date_input("Date", value=date.today())
        payment_method = st.selectbox("Payment method", PAYMENT_METHODS)
        description = st.text_area("Description (optional)", max_chars=500)
        submitted = st.form_submit_button("Save expense", type="primary")

    if submitted:
        try:
            add_expense(
                title,
                amount,
                category,
                expense_date.isoformat(),
                payment_method,
                description,
            )
        except (ValueError, sqlite3.Error) as error:
            st.error(f"Could not save the expense: {error}")
        else:
            st.success("Expense saved successfully.")
            st.rerun()


def page_view_expenses(expenses: pd.DataFrame) -> None:
    st.title("📋 View expenses")
    if expenses.empty:
        st.info("No expenses have been added yet.")
        return

    search_column, category_column, date_column = st.columns([2, 1, 1])
    with search_column:
        search_text = st.text_input("Search title or description")
    with category_column:
        selected_category = st.selectbox(
            "Category", ["All categories", *CATEGORIES]
        )
    with date_column:
        filter_by_date = st.checkbox("Filter by date range")

    filtered = expenses.copy()
    if search_text:
        search = search_text.casefold()
        filtered = filtered[
            filtered["title"].str.casefold().str.contains(search, regex=False)
            | filtered["description"].str.casefold().str.contains(search, regex=False)
        ]
    if selected_category != "All categories":
        filtered = filtered[filtered["category"] == selected_category]
    if filter_by_date:
        date_range = st.date_input(
            "Choose start and end dates",
            value=(date.today().replace(day=1), date.today()),
            key="view_date_range",
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_date, end_date = date_range
            filtered = filtered[
                filtered["expense_date"].dt.date.between(start_date, end_date)
            ]
        elif isinstance(date_range, date):
            filtered = filtered[filtered["expense_date"].dt.date.eq(date_range)]

    sort_choice = st.selectbox(
        "Sort by",
        [
            "Newest date first",
            "Oldest date first",
            "Amount: low to high",
            "Amount: high to low",
        ],
    )
    if sort_choice == "Newest date first":
        filtered = filtered.sort_values("expense_date", ascending=False)
    elif sort_choice == "Oldest date first":
        filtered = filtered.sort_values("expense_date", ascending=True)
    elif sort_choice == "Amount: low to high":
        filtered = filtered.sort_values("amount", ascending=True)
    else:
        filtered = filtered.sort_values("amount", ascending=False)

    st.caption(f"{len(filtered)} transaction(s) found.")
    show_expense_table(filtered)


def page_manage_expenses(expenses: pd.DataFrame) -> None:
    st.title("🛠️ Manage expenses")
    if expenses.empty:
        st.info("There are no expenses to edit or delete.")
        return

    records = expenses.set_index("id").to_dict("index")
    expense_id = st.selectbox(
        "Choose an expense",
        list(records),
        format_func=lambda record_id: (
            f"#{record_id} · {records[record_id]['title']} · "
            f"₹{records[record_id]['amount']:.2f}"
        ),
    )
    record = records[expense_id]
    stored_date = record["expense_date"].date()

    with st.form("edit_expense_form"):
        title = st.text_input("Expense title", value=record["title"], max_chars=100)
        amount = st.number_input(
            "Amount (₹)",
            min_value=0.01,
            value=float(record["amount"]),
            step=1.00,
        )
        category = st.selectbox(
            "Category",
            CATEGORIES,
            index=CATEGORIES.index(record["category"]),
        )
        expense_date = st.date_input("Date", value=stored_date, key="edit_date")
        payment_method = st.selectbox(
            "Payment method",
            PAYMENT_METHODS,
            index=PAYMENT_METHODS.index(record["payment_method"]),
        )
        description = st.text_area(
            "Description (optional)",
            value=record["description"],
            max_chars=500,
        )
        save_changes = st.form_submit_button("Save changes", type="primary")

    if save_changes:
        try:
            update_expense(
                int(expense_id),
                title,
                amount,
                category,
                expense_date.isoformat(),
                payment_method,
                description,
            )
        except (ValueError, sqlite3.Error) as error:
            st.error(f"Could not update the expense: {error}")
        else:
            st.success("Expense updated successfully.")
            st.rerun()

    with st.form("delete_expense_form"):
        confirm_delete = st.checkbox(
            f"I understand that “{record['title']}” will be permanently deleted."
        )
        delete_submitted = st.form_submit_button(
            "Delete expense", type="secondary"
        )
    if delete_submitted:
        if not confirm_delete:
            st.error("Check the confirmation box before deleting this expense.")
        else:
            try:
                delete_expense(int(expense_id))
            except (ValueError, sqlite3.Error) as error:
                st.error(f"Could not delete the expense: {error}")
            else:
                st.success("Expense deleted.")
                st.rerun()


def page_reports(expenses: pd.DataFrame) -> None:
    st.title("📊 Reports")
    if expenses.empty:
        st.info("Add expenses to see monthly and category reports.")
        return

    month_values = (
        expenses["expense_date"].dt.strftime("%Y-%m").drop_duplicates().sort_values(
            ascending=False
        )
    )
    selected_month = st.selectbox("Report month", month_values.tolist())
    month_expenses = expenses[
        expenses["expense_date"].dt.strftime("%Y-%m") == selected_month
    ].copy()
    month_total = float(month_expenses["amount"].sum())
    transaction_count = len(month_expenses)
    average = month_total / transaction_count if transaction_count else 0.0

    total_column, count_column, average_column = st.columns(3)
    total_column.metric("Monthly spending", f"₹{month_total:,.2f}")
    count_column.metric("Transactions", f"{transaction_count:,}")
    average_column.metric("Average transaction", f"₹{average:,.2f}")

    st.subheader("Category-wise monthly analysis")
    show_category_charts(month_expenses, f"Spending by category — {selected_month}")
    monthly_csv = month_expenses.copy()
    monthly_csv["expense_date"] = monthly_csv["expense_date"].dt.strftime("%Y-%m-%d")
    all_csv = expenses.copy()
    all_csv["expense_date"] = all_csv["expense_date"].dt.strftime("%Y-%m-%d")
    download_column, all_download_column = st.columns(2)
    download_column.download_button(
        "Download this month as CSV",
        monthly_csv.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"expenses-{selected_month}.csv",
        mime="text/csv",
    )
    all_download_column.download_button(
        "Download all expenses as CSV",
        all_csv.to_csv(index=False).encode("utf-8-sig"),
        file_name="all-expenses.csv",
        mime="text/csv",
    )


try:
    init_db()
except sqlite3.Error as error:
    st.error(f"Could not initialize the SQLite database: {error}")
    st.stop()

with st.sidebar:
    st.title("💸 Expense Tracker")
    st.caption("Personal spending, made simple")
    page = st.radio(
        "Navigate",
        [
            "Dashboard",
            "Add Expense",
            "View Expenses",
            "Manage Expenses",
            "Reports",
        ],
        label_visibility="collapsed",
    )

if page == "Add Expense":
    page_add_expense()
else:
    expense_data = load_expense_data()
    if expense_data is not None:
        if page == "Dashboard":
            page_dashboard(expense_data)
        elif page == "View Expenses":
            page_view_expenses(expense_data)
        elif page == "Manage Expenses":
            page_manage_expenses(expense_data)
        else:
            page_reports(expense_data)
