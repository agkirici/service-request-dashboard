# Service request dashboard

A help-desk app: log requests, work them in order of urgency, see which team is falling behind and export the data for reporting. All data is made up.

![Dashboard](docs/dashboard.jpg)

## What it does

- Sorts overdue work to the top (unresolved after 1 day for High, 3 for Medium, 7 for Low priority)
- Keeps an audit history of every status change, saved in the same transaction as the change
- Reports unresolved, overdue and average days to resolve per team, in one SQL query (CTE, join, grouping)
- Exports CSV for Excel or Power BI

## How it is built

| Layer | Tools |
|---|---|
| Front end | React, TypeScript, Tailwind CSS (responsive, dark mode, reusable component classes) |
| Back end | REST API in the Python standard library |
| Database | SQLite, with constraints on priority and status |
| Checks | Unit and HTTP tests, GitHub Actions |

Security choices: parameterised queries, JSON-only writes (so other sites cannot post a form to the local API), and CSV cells that could run as spreadsheet formulas are neutralised.

## Run

```bash
cd web && npm install && npm run build
cd ../api && python3 app.py
```

Then open http://127.0.0.1:8000.

## Test

```bash
cd api && python3 -m unittest
```

## Limits

A demonstration, not a production service: it has no sign-in and listens only on your own computer.
