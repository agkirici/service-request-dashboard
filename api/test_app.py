import json
import threading
import unittest
from datetime import date
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import app

TODAY = date(2026, 6, 15)


class RequestTests(unittest.TestCase):
    def setUp(self):
        self.db = app.connect(today=TODAY)

    def test_overdue_depends_on_priority_and_status(self):
        rows = {r["title"]: r for r in app.list_requests(self.db, today=TODAY)}
        self.assertTrue(rows["VPN drops every hour"]["overdue"])
        self.assertFalse(rows["New starter needs a laptop"]["overdue"])
        self.assertFalse(rows["Monthly report export is empty"]["overdue"])

    def test_filter_and_search(self):
        self.assertEqual(len(app.list_requests(self.db, status="Resolved")), 1)
        self.assertEqual(len(app.list_requests(self.db, search="vpn")), 1)

    def test_add_and_resolve(self):
        new_id = app.add_request(self.db, {"title": "Printer jam", "team": "IT", "priority": "Low"})
        app.set_status(self.db, new_id, "Resolved")
        self.assertIn(new_id, [r["id"] for r in app.list_requests(self.db, status="Resolved")])

    def test_bad_input_is_rejected(self):
        with self.assertRaises(ValueError):
            app.add_request(self.db, {"title": "", "team": "IT", "priority": "Low"})
        with self.assertRaises(ValueError):
            app.set_status(self.db, 1, "Closed")
        with self.assertRaises(LookupError):
            app.set_status(self.db, 999, "Open")

    def test_status_changes_are_recorded(self):
        app.set_status(self.db, 1, "In progress", today=TODAY)
        app.set_status(self.db, 1, "In progress", today=TODAY)  # no change, no extra row
        app.set_status(self.db, 1, "Resolved", today=TODAY)
        self.assertEqual([h["new_status"] for h in app.history(self.db, 1)], ["In progress", "Resolved"])

    def test_team_report(self):
        rows = {r["team"]: r for r in app.team_report(self.db, today=TODAY)}
        self.assertEqual((rows["IT"]["total"], rows["IT"]["unresolved"], rows["IT"]["overdue"]), (3, 2, 1))
        self.assertEqual(rows["IT"]["days_to_resolve"], 2.0)
        self.assertIsNone(rows["Security"]["days_to_resolve"])

    def test_report_and_list_agree_on_overdue(self):
        listed = sum(r["overdue"] for r in app.list_requests(self.db, today=TODAY))
        self.assertEqual(sum(r["overdue"] for r in app.team_report(self.db, today=TODAY)), listed)

    def test_csv_export_neutralises_formulas(self):
        app.add_request(self.db, {"title": "=1+1", "team": "IT", "priority": "Low"})
        self.assertIn("'=1+1", app.as_csv(app.list_requests(self.db)).decode("utf-8-sig"))


class HttpTests(unittest.TestCase):
    def setUp(self):
        handler = type("Quiet", (app.Handler,), {"db": app.connect(), "log_message": lambda *a: None})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/api/requests"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def post(self, data, kind="application/json"):
        return urlopen(Request(self.url, json.dumps(data).encode(), {"Content-Type": kind}))

    def test_create_then_list(self):
        self.assertEqual(self.post({"title": "Printer jam", "team": "IT", "priority": "Low"}).status, 201)
        self.assertIn("Printer jam", [r["title"] for r in json.load(urlopen(self.url))])

    def test_non_json_post_is_refused(self):
        with self.assertRaises(HTTPError) as caught:
            self.post({"title": "x"}, "text/plain")
        self.assertEqual(caught.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
