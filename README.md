# Personal Productivity Analytics System

A menu-driven Python program to plan, store, update, analyse and report on personal tasks
(study, project, personal and health). Built as the CSE101 Python Lab Capstone.

**Author:** Hans Aggarwal | **Roll No:** 2601420026 | K. R. Mangalam University

## Features
- Add, update (mark done) and delete tasks, with a complete input check on every new task
- Task fields: ID, title, category, priority, status, hours, optional due date and completion date
- Saves to `tasks.json` and exports a CSV backup (`tasks.csv`)
- Analysis with Pandas: status counts, total and completed hours, category and priority
  summaries, weekly trend, on-time completion rate
- Three labelled Matplotlib charts: tasks by status, completed hours by category, weekly productivity
- Built-in self-tests (menu option 8)

## Requirements
- Python 3.9 or newer
- pandas
- matplotlib

```bash
pip install pandas matplotlib
```

## How to run
```bash
python Personal_Productivity_Analytics.py
```

## Menu
| Choice | Action |
|---|---|
| 1 | View all tasks |
| 2 | Add a new task |
| 3 | Mark a task as done |
| 4 | Delete a task |
| 5 | Show productivity analysis |
| 6 | Display charts |
| 7 | Export tasks to CSV |
| 8 | Run self-tests |
| 0 | Save and exit |

## Validation rules
- `task_id`: positive whole number, unique
- `category`: health, personal, project or study
- `priority`: high, medium or low
- `status`: pending or done
- `hours`: a number, not negative

## Testing
Run menu option 8 for the built-in self-tests. The full test report (40 cases covering
normal, boundary and invalid input, all passing) is in the PDF report.

## Project files
| File | Purpose |
|---|---|
| `Personal_Productivity_Analytics.py` | The complete program |
| `tasks.json`, `tasks.csv` | Sample task data |
| `Personal_Productivity_Analytics_Assessment_Report.pdf` | Report with test outputs |
| `screenshots/` | Charts and menu output |

## Future scope
- Reminders for tasks due soon
- Date-format validation
- SQLite storage and a Streamlit dashboard
- Splitting the code into separate modules with a pytest test folder
