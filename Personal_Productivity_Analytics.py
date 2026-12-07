# Program: Personal Productivity Analytics

import os
import json
from datetime import date
import pandas as pd
import matplotlib.pyplot as plt


REQUIRED_FIELDS = ["task_id", "title", "category", "priority", "status", "hours"]
OPTIONAL_FIELDS = ["due_date", "completion_date"]
ALL_FIELDS = REQUIRED_FIELDS + OPTIONAL_FIELDS

ALLOWED_STATUS = {"done", "pending"}
ALLOWED_PRIORITY = {"high", "medium", "low"}
ALLOWED_CATEGORIES = {"health", "personal", "project", "study"}

DATA_FILE = "tasks.json"
CSV_FILE = "tasks.csv"


def make_task(task_id, title, category, priority, status, hours,
              due_date=None, completion_date=None):
    return {
        "task_id": task_id,
        "title": title,
        "category": category,
        "priority": priority,
        "status": status,
        "hours": hours,
        "due_date": due_date,
        "completion_date": completion_date
    }


def complete_design(task):
    filled_task = dict(task)
    for field in OPTIONAL_FIELDS:
        filled_task.setdefault(field, None)
    return filled_task


def check_design(task):
    missing = [field for field in REQUIRED_FIELDS if field not in task]

    if missing:
        return "Missing: " + ", ".join(missing)

    if task["status"] not in ALLOWED_STATUS:
        return "Rejected: unknown status"

    return "Design complete"


def valid_status(status):
    return status in ALLOWED_STATUS


def validate_task(task, existing_tasks=None):
    if existing_tasks is None:
        existing_tasks = []

    errors = []

    for field in REQUIRED_FIELDS:
        if field not in task:
            errors.append(f"missing field '{field}'")

    if errors:
        return errors

    if not isinstance(task["task_id"], int) or isinstance(task["task_id"], bool) or task["task_id"] <= 0:
        errors.append("task_id must be a positive integer")

    if any(old_task["task_id"] == task["task_id"] for old_task in existing_tasks):
        errors.append("duplicate task_id")

    if not str(task["title"]).strip():
        errors.append("title cannot be empty")

    if task["category"] not in ALLOWED_CATEGORIES:
        errors.append("invalid category")

    if task["priority"] not in ALLOWED_PRIORITY:
        errors.append("invalid priority")

    if not valid_status(task["status"]):
        errors.append("invalid status")

    if not isinstance(task["hours"], (int, float)) or isinstance(task["hours"], bool):
        errors.append("hours must be a number")
    elif task["hours"] < 0:
        errors.append("hours cannot be negative")

    return errors


def to_json_safe(value):
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, set):
        return sorted(value)
    return value


def save_tasks(tasks, path=DATA_FILE):
    safe_tasks = [
        {key: to_json_safe(value) for key, value in task.items()}
        for task in tasks
    ]

    with open(path, "w", encoding="utf-8") as file:
        json.dump(safe_tasks, file, indent=2)

    return len(safe_tasks)


def load_tasks(path=DATA_FILE):
    if not os.path.exists(path):
        return []

    try:
        with open(path, "r", encoding="utf-8") as file:
            loaded = json.load(file)
            return loaded if isinstance(loaded, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def export_csv(tasks, path=CSV_FILE):
    dataframe = pd.DataFrame(tasks, columns=ALL_FIELDS)
    dataframe.to_csv(path, index=False)
    return path


def find_task(tasks, task_id):
    for task in tasks:
        if task["task_id"] == task_id:
            return task
    return None


def add_task(tasks, task):
    if find_task(tasks, task["task_id"]) is not None:
        return False

    tasks.append(complete_design(task))
    return True


def safe_add_task(tasks, task):
    try:
        errors = validate_task(task, tasks)

        if errors:
            return False, "; ".join(errors)

        add_task(tasks, task)
        return True, "Task added successfully."

    except Exception as error:
        return False, f"Unexpected error: {error}"


def update_task(tasks, task_id, **changes):
    task = find_task(tasks, task_id)

    if task is None:
        return False

    for key, value in changes.items():
        if key not in ALL_FIELDS:
            raise KeyError(f"Unknown field: {key}")
        task[key] = value

    if task["status"] == "done" and not task.get("completion_date"):
        task["completion_date"] = date.today().isoformat()

    return True


def delete_task(tasks, task_id):
    task = find_task(tasks, task_id)

    if task is None:
        return False

    tasks.remove(task)
    return True


REQUIRED_COLUMNS = {"status", "hours"}


def to_dataframe(tasks):
    dataframe = pd.DataFrame(tasks)

    for column in ("due_date", "completion_date"):
        if column in dataframe.columns:
            dataframe[column] = pd.to_datetime(dataframe[column], errors="coerce")

    return dataframe


def validate_columns(dataframe):
    missing = REQUIRED_COLUMNS - set(dataframe.columns)

    if missing:
        raise ValueError(f"Missing column(s): {sorted(missing)}")

    return True


def status_summary(dataframe):
    validate_columns(dataframe)
    return dataframe.groupby("status")["hours"].count()


def total_hours(dataframe, status=None):
    validate_columns(dataframe)

    if status is None:
        selected = dataframe
    else:
        selected = dataframe[dataframe["status"] == status]

    return float(selected["hours"].sum())


def category_summary(dataframe):
    validate_columns(dataframe)

    if "category" not in dataframe.columns:
        raise ValueError("Missing column: category")

    summary = dataframe.groupby("category").agg(
        tasks=("task_id", "count"),
        done=("status", lambda values: (values == "done").sum()),
        total_hours=("hours", "sum"),
        done_hours=("hours", lambda values:
                    values[dataframe.loc[values.index, "status"] == "done"].sum())
    )

    summary["completion_%"] = (
        summary["done"] / summary["tasks"] * 100
    ).round(1)

    return summary.sort_values("done_hours", ascending=False)


def priority_summary(dataframe):
    summary = dataframe.groupby("priority").agg(
        tasks=("task_id", "count"),
        pending=("status", lambda values: (values == "pending").sum()),
        hours=("hours", "sum")
    )

    order = ["high", "medium", "low"]
    return summary.reindex([priority for priority in order if priority in summary.index])


def weekly_trend(dataframe):
    if "completion_date" not in dataframe.columns:
        return pd.Series(dtype="float64")

    done_tasks = dataframe[
        (dataframe["status"] == "done") &
        dataframe["completion_date"].notna()
    ].copy()

    if done_tasks.empty:
        return pd.Series(dtype="float64")

    done_tasks["week"] = (
        done_tasks["completion_date"]
        .dt.to_period("W-SUN")
        .apply(lambda period: period.start_time.date())
    )

    return done_tasks.groupby("week")["hours"].sum()


def on_time_rate(dataframe):
    required = {"status", "due_date", "completion_date"}

    if not required.issubset(dataframe.columns):
        return None

    completed = dataframe[
        (dataframe["status"] == "done") &
        dataframe["due_date"].notna() &
        dataframe["completion_date"].notna()
    ]

    if completed.empty:
        return None

    return round(
        (completed["completion_date"] <= completed["due_date"]).mean() * 100,
        1
    )


def show_analysis(tasks):
    if not tasks:
        print("\nNo tasks available. Add some tasks first.")
        return

    dataframe = to_dataframe(tasks)

    print("\n========== PRODUCTIVITY ANALYSIS ==========")
    print("\nTasks by status:")
    print(status_summary(dataframe))

    print("\nTotal hours:", total_hours(dataframe))
    print("Completed hours:", total_hours(dataframe, "done"))
    print("Pending hours:", total_hours(dataframe, "pending"))

    print("\nCategory-wise summary:")
    print(category_summary(dataframe))

    if "priority" in dataframe.columns:
        print("\nPriority-wise summary:")
        print(priority_summary(dataframe))

    print("\nWeekly completed hours:")
    trend = weekly_trend(dataframe)
    print(trend if not trend.empty else "No completed tasks with completion dates yet.")

    rate = on_time_rate(dataframe)
    print("\nOn-time completion rate:",
          f"{rate}%" if rate is not None else "Not enough date information")

    print("===========================================\n")


def finish_chart(figure, axis, title, xlabel, ylabel):
    axis.set_title(title, fontsize=12, fontweight="bold")
    axis.set_xlabel(xlabel)
    axis.set_ylabel(ylabel)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)

    figure.tight_layout()
    return figure


def chart_status(dataframe):
    summary = status_summary(dataframe)
    figure, axis = plt.subplots(figsize=(5, 3.5))

    bars = axis.bar(summary.index, summary.values)
    axis.bar_label(bars)

    return finish_chart(
        figure, axis, "Tasks by Status", "Status", "Number of tasks"
    )


def chart_category_hours(dataframe):
    summary = category_summary(dataframe)
    figure, axis = plt.subplots(figsize=(6, 3.5))

    bars = axis.bar(summary.index, summary["done_hours"])
    axis.bar_label(bars, fmt="%.1f")

    return finish_chart(
        figure, axis, "Completed Hours by Category", "Category", "Hours completed"
    )


def chart_weekly_trend(dataframe):
    trend = weekly_trend(dataframe)
    figure, axis = plt.subplots(figsize=(6, 3.5))

    if trend.empty:
        axis.text(0.5, 0.5, "No completed-task data available",
                  ha="center", va="center", transform=axis.transAxes)
    else:
        labels = [week.strftime("%d %b") for week in trend.index]
        axis.plot(labels, trend.values, marker="o", linewidth=2)
        for x_value, y_value in zip(labels, trend.values):
            axis.annotate(
                f"{y_value:.1f} h",
                (x_value, y_value),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center"
            )

    return finish_chart(
        figure, axis, "Weekly Productivity (Hours Completed)",
        "Week starting", "Hours"
    )


def display_all_charts(tasks):
    if not tasks:
        print("No tasks available to create charts.")
        return

    dataframe = to_dataframe(tasks)

    chart_status(dataframe)
    chart_category_hours(dataframe)
    chart_weekly_trend(dataframe)

    print("\nDisplaying all three charts. Close the graph windows when finished.")
    plt.show()


def run_self_tests():
    sample = make_task(
        999999, "Self test task", "study", "high",
        "pending", 2.5
    )

    assert check_design(sample) == "Design complete"
    assert validate_task(sample, []) == []
    assert validate_task(sample, [sample]) == ["duplicate task_id"]

    invalid_status = dict(sample)
    invalid_status["status"] = "started"
    assert "invalid status" in validate_task(invalid_status, [])

    negative_hours = dict(sample)
    negative_hours["hours"] = -1
    assert "hours cannot be negative" in validate_task(negative_hours, [])

    test_tasks = []
    assert safe_add_task(test_tasks, sample)[0] is True
    assert find_task(test_tasks, 999999) is not None
    assert update_task(test_tasks, 999999, status="done") is True
    assert find_task(test_tasks, 999999)["status"] == "done"
    assert delete_task(test_tasks, 999999) is True
    assert find_task(test_tasks, 999999) is None

    print("All self-tests passed successfully.")


MENU = """
========== PERSONAL PRODUCTIVITY ANALYTICS ==========
1. View all tasks
2. Add a new task
3. Mark a task as done
4. Delete a task
5. Show productivity analysis
6. Display interactive charts
7. Export tasks to CSV
8. Run project self-tests
0. Save and exit
=====================================================
"""


def view_tasks(tasks):
    if not tasks:
        print("\nNo tasks found.")
        return

    print("\n---------------- YOUR TASKS ----------------")
    for task in tasks:
        print(
            f"ID: {task['task_id']} | "
            f"Title: {task['title']} | "
            f"Category: {task['category']} | "
            f"Priority: {task['priority']} | "
            f"Status: {task['status']} | "
            f"Hours: {task['hours']} | "
            f"Due: {task.get('due_date') or 'Not set'}"
        )
    print("--------------------------------------------")


def add_task_from_input(tasks):
    task = make_task(
        int(input("Enter task ID: ")),
        input("Enter task title: ").strip(),
        input("Enter category (health/personal/project/study): ").strip().lower(),
        input("Enter priority (high/medium/low): ").strip().lower(),
        "pending",
        float(input("Enter estimated hours: ")),
        input("Enter due date (YYYY-MM-DD, or leave blank): ").strip() or None
    )

    success, message = safe_add_task(tasks, task)
    print(message)


def main():
    tasks = load_tasks()

    print("\nWelcome to the Personal Productivity Analytics System!")
    print(f"{len(tasks)} task(s) loaded.")

    while True:
        print(MENU)
        choice = input("Enter your choice: ").strip()

        try:
            if choice == "1":
                view_tasks(tasks)

            elif choice == "2":
                add_task_from_input(tasks)

            elif choice == "3":
                task_id = int(input("Enter task ID to mark as done: "))
                if update_task(tasks, task_id, status="done"):
                    print("Task marked as done.")
                else:
                    print("Task ID not found.")

            elif choice == "4":
                task_id = int(input("Enter task ID to delete: "))
                if delete_task(tasks, task_id):
                    print("Task deleted successfully.")
                else:
                    print("Task ID not found.")

            elif choice == "5":
                show_analysis(tasks)

            elif choice == "6":
                display_all_charts(tasks)

            elif choice == "7":
                print("CSV exported to:", export_csv(tasks))

            elif choice == "8":
                run_self_tests()

            elif choice == "0":
                saved_count = save_tasks(tasks)
                export_csv(tasks)
                print(f"\nSaved {saved_count} task(s) to {DATA_FILE}.")
                print(f"CSV backup updated: {CSV_FILE}")
                print("Goodbye!")
                break

            else:
                print("Invalid choice. Please select a number from 0 to 8.")

        except ValueError as error:
            print("Input error:", error)
            print("Please enter the correct type of value.")
        except Exception as error:
            print("Something went wrong:", error)


if __name__ == "__main__":
    main()
