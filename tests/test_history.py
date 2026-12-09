import os, tempfile

_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + _tmp.name + "/history.db"
from fastapi.testclient import TestClient
from backend.main import app
import unittest


class History(unittest.TestCase):
    def test_cookie(self):
        a = TestClient(app)
        for path in ["/api/health", "/api/notes", "/api/history-status"]:
            self.assertNotIn(
                "set-cookie",
                a.get(
                    path,
                    headers={
                        "sec-fetch-site": "cross-site",
                        "sec-fetch-mode": "navigate",
                    },
                ).headers,
            )
        a.get("/api/notes")
        key = a.cookies["vox"]
        row = a.post("/api/notes", json={"title": "sample", "content": "test"}).json()
        a.get("/api/health")
        self.assertEqual(a.cookies["vox"], key)
        self.assertEqual(a.get("/api/history-status").json()["visible"], 1)
        self.assertEqual(
            TestClient(app).get("/api/history-status").json()["visible"], 0
        )
        a.delete("/api/notes/" + row["id"])
