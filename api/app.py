"""Small JSON API for service requests, stored in SQLite. Standard library only."""
import csv
import io
import json
import sqlite3
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PRIORITIES = ("Low", "Medium", "High")
STATUSES = ("Open", "In progress", "Resolved")
DAYS_TO_RESOLVE = {"High": 1, "Medium": 3, "Low": 7}
DIST = Path(__file__).resolve().parent.parent / "web" / "dist"
SAMPLE = [
    ("Projector will not start in room 2", "Facilities", "Medium", "Open", 5),
    ("VPN drops every hour", "IT", "High", "In progress", 2),
    ("New starter needs a laptop", "IT", "Medium", "Open", 1),
    ("Badge reader rejects valid cards", "Security", "High", "Open", 0),
    ("Monthly report export is empty", "IT", "Low", "Resolved", 12),
    ("Heating is off on floor 3", "Facilities", "Low", "Open", 9),
]


def connect(path=":memory:", today=None):
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute(
        "CREATE TABLE IF NOT EXISTS request ("
        "id INTEGER PRIMARY KEY, title TEXT NOT NULL, team TEXT NOT NULL, "
        f"priority TEXT NOT NULL CHECK (priority IN {PRIORITIES}), "
        f"status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN {STATUSES}), "
        "opened TEXT NOT NULL)"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS history ("
        "id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL REFERENCES request(id), "
        "old_status TEXT NOT NULL, new_status TEXT NOT NULL, changed TEXT NOT NULL)"
    )
    if not db.execute("SELECT 1 FROM request").fetchone():
        today = today or date.today()
        db.executemany(
            "INSERT INTO request (title, team, priority, status, opened) VALUES (?,?,?,?,?)",
            [(t, team, p, s, str(today - timedelta(age))) for t, team, p, s, age in SAMPLE],
        )
        db.execute(
            "INSERT INTO history (request_id, old_status, new_status, changed) "
            "SELECT id, 'Open', status, date(opened, '+2 days') FROM request WHERE status = 'Resolved'"
        )
        db.commit()
    return db


def list_requests(db, status="", search="", today=None):
    today = today or date.today()
    rows = db.execute(
        "SELECT * FROM request WHERE (? = '' OR status = ?) AND title LIKE ? ORDER BY opened, id",
        (status, status, f"%{search}%"),
    )
    result = []
    for row in rows:
        item = dict(row)
        due = date.fromisoformat(item["opened"]) + timedelta(DAYS_TO_RESOLVE[item["priority"]])
        item["due"] = str(due)
        item["overdue"] = item["status"] != "Resolved" and due < today
        result.append(item)
    return result


def add_request(db, data):
    title = str(data.get("title", "")).strip()
    team = str(data.get("team", "")).strip()
    if not title or not team or data.get("priority") not in PRIORITIES:
        raise ValueError("title, team and a valid priority are required")
    cursor = db.execute(
        "INSERT INTO request (title, team, priority, opened) VALUES (?,?,?,?)",
        (title[:120], team[:40], data["priority"], str(date.today())),
    )
    db.commit()
    return cursor.lastrowid


def set_status(db, request_id, status, today=None):
    if status not in STATUSES:
        raise ValueError("unknown status")
    with db:  # the change and its audit row are saved together or not at all
        row = db.execute("SELECT status FROM request WHERE id = ?", (request_id,)).fetchone()
        if not row:
            raise LookupError("no such request")
        if row["status"] != status:
            db.execute("UPDATE request SET status = ? WHERE id = ?", (status, request_id))
            db.execute(
                "INSERT INTO history (request_id, old_status, new_status, changed) VALUES (?,?,?,?)",
                (request_id, row["status"], status, str(today or date.today())),
            )


def history(db, request_id):
    rows = db.execute(
        "SELECT old_status, new_status, changed FROM history WHERE request_id = ? ORDER BY id",
        (request_id,),
    )
    return [dict(row) for row in rows]


def team_report(db, today=None):
    """One row per team: unresolved, overdue and average days taken to resolve."""
    limit = " ".join(f"WHEN '{p}' THEN '+{d} days'" for p, d in DAYS_TO_RESOLVE.items())
    rows = db.execute(
        f"""
        WITH resolved AS (
            SELECT request_id, MAX(changed) AS resolved_on
            FROM history WHERE new_status = 'Resolved' GROUP BY request_id
        )
        SELECT team,
               COUNT(*) AS total,
               SUM(status <> 'Resolved') AS unresolved,
               SUM(status <> 'Resolved' AND date(opened, CASE priority {limit} END) < ?) AS overdue,
               ROUND(AVG(CASE WHEN status = 'Resolved'
                              THEN julianday(resolved_on) - julianday(opened) END), 1) AS days_to_resolve
        FROM request LEFT JOIN resolved ON resolved.request_id = request.id
        GROUP BY team
        ORDER BY overdue DESC, unresolved DESC, team
        """,
        (str(today or date.today()),),
    )
    return [dict(row) for row in rows]


def as_csv(rows):
    out = io.StringIO()
    columns = ["id", "title", "team", "priority", "status", "opened", "due", "overdue"]
    writer = csv.DictWriter(out, columns)
    writer.writeheader()
    for row in rows:
        # A leading =, +, - or @ would run as a formula if the file is opened in Excel.
        writer.writerow({k: f"'{v}" if str(v).startswith(("=", "+", "-", "@")) else v for k, v in row.items()})
    return out.getvalue().encode("utf-8-sig")


class Handler(BaseHTTPRequestHandler):
    db = None

    def reply(self, code, body, kind="application/json"):
        payload = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def body(self):
        # Requiring JSON stops other websites from posting to the local API with a plain form.
        if self.headers.get_content_type() != "application/json":
            raise ValueError("send application/json")
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        if not isinstance(data, dict):
            raise ValueError("send a JSON object")
        return data

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/requests":
            query = parse_qs(url.query)
            status, search = query.get("status", [""])[0], query.get("search", [""])[0]
            return self.reply(200, list_requests(self.db, status, search))
        if url.path == "/api/report":
            return self.reply(200, team_report(self.db))
        if url.path == "/api/requests.csv":
            return self.reply(200, as_csv(list_requests(self.db)), "text/csv; charset=utf-8")
        parts = url.path.strip("/").split("/")
        if len(parts) == 4 and parts[:2] == ["api", "requests"] and parts[2].isdigit() and parts[3] == "history":
            return self.reply(200, history(self.db, int(parts[2])))
        target = (DIST / (url.path.lstrip("/") or "index.html")).resolve()
        if DIST in target.parents and target.is_file():
            kinds = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}
            return self.reply(200, target.read_bytes(), kinds.get(target.suffix, "application/octet-stream"))
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/requests":
            return self.reply(404, {"error": "not found"})
        try:
            self.reply(201, {"id": add_request(self.db, self.body())})
        except ValueError as error:
            self.reply(400, {"error": str(error)})

    def do_PATCH(self):
        try:
            request_id = int(self.path.removeprefix("/api/requests/"))
            set_status(self.db, request_id, self.body().get("status"))
            self.reply(200, {"id": request_id})
        except ValueError as error:
            self.reply(400, {"error": str(error)})
        except LookupError as error:
            self.reply(404, {"error": str(error)})


if __name__ == "__main__":
    Handler.db = connect(str(Path(__file__).with_name("requests.db")))
    print("http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
