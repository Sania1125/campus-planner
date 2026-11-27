"""Plan study sessions around university deadlines."""
import csv
from datetime import date, datetime, timedelta
from io import StringIO

import streamlit as st


def make_plan(tasks, start, weekday, weekend, days):
    """Allocate 30-minute blocks by deadline, then priority."""
    priority = {"High": 0, "Medium": 1, "Low": 2}
    ordered = sorted(tasks, key=lambda task: (task["Due"], priority[task["Priority"]]))
    remaining = [task["Blocks"] for task in ordered]
    sessions = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        available = weekend if day.weekday() >= 5 else weekday
        for index, task in enumerate(ordered):
            if day > task["Due"] or not remaining[index]:
                continue
            blocks = min(remaining[index], available)
            if blocks:
                sessions.append({
                    "Date": day.isoformat(), "Task": task["Task"],
                    "Minutes": blocks * 30, "Due": task["Due"].isoformat(),
                })
                remaining[index] -= blocks
                available -= blocks
            if not available:
                break
    gaps = [
        {"Task": task["Task"], "Due": task["Due"].isoformat(), "Minutes left": blocks * 30}
        for task, blocks in zip(ordered, remaining) if blocks
    ]
    return sessions, gaps


def main():
    st.set_page_config(page_title="Campus Planner", page_icon="📅", layout="wide")
    st.title("Campus Planner")
    st.write("Turn assignments, exams, and project deadlines into a study schedule you can download.")
    today = date.today()
    with st.sidebar:
        st.header("Study availability")
        start = st.date_input("Start date", today)
        days = st.selectbox("Planning window", [7, 14, 28])
        weekday = st.slider("Minutes per weekday", 0, 360, 90, 30)
        weekend = st.slider("Minutes per weekend day", 0, 360, 120, 30)
    st.subheader("Your tasks")
    st.caption("Edit the sample tasks or add your own. Enter dates as YYYY-MM-DD. One block is 30 minutes.")
    defaults = [
        {"Task": "Assignment draft", "Due": (today + timedelta(days=2)).isoformat(), "Blocks": 4, "Priority": "High"},
        {"Task": "Midterm revision", "Due": (today + timedelta(days=5)).isoformat(), "Blocks": 6, "Priority": "Medium"},
        {"Task": "Group presentation", "Due": (today + timedelta(days=6)).isoformat(), "Blocks": 4, "Priority": "Low"},
    ]
    rows = st.data_editor(defaults, num_rows="dynamic", hide_index=True, width="stretch", column_config={
        "Task": st.column_config.TextColumn(required=True),
        "Due": st.column_config.TextColumn(required=True),
        "Blocks": st.column_config.NumberColumn(min_value=1, max_value=100, step=1, required=True),
        "Priority": st.column_config.SelectboxColumn(options=["High", "Medium", "Low"], required=True),
    })
    tasks = []
    errors = []
    for number, row in enumerate(rows, 1):
        if not any(row.values()):
            continue
        try:
            title = (row["Task"] or "").strip()
            due = datetime.strptime(row["Due"], "%Y-%m-%d").date()
            blocks = int(row["Blocks"])
            if not title or not 1 <= blocks <= 100 or row["Priority"] not in {"High", "Medium", "Low"}:
                raise ValueError
        except (ValueError, TypeError, OverflowError):
            errors.append(str(number))
            continue
        tasks.append({"Task": title, "Due": due, "Blocks": blocks, "Priority": row["Priority"]})
    if errors:
        st.warning("Complete the task, date, blocks, and priority in rows " + ", ".join(errors) + ".")
    if not tasks:
        st.info("Add a complete task to see your study schedule.")
        return
    sessions, gaps = make_plan(tasks, start, weekday, weekend, days)
    st.subheader("Your study schedule")
    planned, left = st.columns(2)
    planned.metric("Scheduled minutes", sum(item["Minutes"] for item in sessions))
    left.metric("Unscheduled minutes", sum(item["Minutes left"] for item in gaps))
    if sessions:
        st.dataframe(sessions, hide_index=True, width="stretch")
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=["Date", "Task", "Minutes", "Due"])
        writer.writeheader()
        for session in sessions:
            row = session.copy()
            if row["Task"].startswith(("=", "+", "-", "@")):
                row["Task"] = "'" + row["Task"]
            writer.writerow(row)
        st.download_button("Download schedule CSV", output.getvalue(), "study-schedule.csv", "text/csv")
    if gaps:
        st.warning("Some work could not fit within the planning window and before its deadline.")
        st.dataframe(gaps, hide_index=True, width="stretch")


if __name__ == "__main__":
    main()
