"""Regression tests for the notes and translation APIs, without model downloads."""

import atexit
import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

# Prevent startup from reading a developer's Neon URL when run independently.
_startup = tempfile.TemporaryDirectory()
with patch.dict(os.environ, DATABASE_URL=f"sqlite:///{_startup.name}/startup.db"):
    from backend import main
    from backend.services import translation

# Other test modules reuse this engine after this module finishes.
# Release pooled SQLite handles before Windows removes the temporary folder.
atexit.register(main.engine.dispose)


class ApiValidationTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine(
            "sqlite://",
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        self.addCleanup(engine.dispose)
        main.notes.metadata.create_all(engine)
        self.enterContext(patch.object(main, "engine", engine))
        self.client = self.enterContext(TestClient(main.app))
        self.note = {"title": "Meeting", "content": "Hello नमस्ते ಕನ್ನಡ", "seconds": 7}

    def test_invalid_fields_never_create_notes(self):
        for field, value in [
            ("title", "  "), ("title", "x" * 121),
            ("content", " "), ("content", "x" * 100001),
            ("seconds", -1), ("seconds", 86401),
        ]:
            with self.subTest(field=field, length=len(str(value))):
                response = self.client.post("/api/notes", json={**self.note, field: value})
                self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/api/notes").json(), [])

    def test_inclusive_limits(self):
        note = {"title": "x" * 120, "content": "a" * 100000, "seconds": 86400}
        response = self.client.post("/api/notes", json=note)
        self.assertEqual(response.status_code, 201)
        for key, value in note.items():
            self.assertEqual(response.json()[key], value)

    def test_rejected_edits_leave_original_intact(self):
        row = self.client.post("/api/notes", json=self.note).json()
        path = "/api/notes/" + row["id"]
        for body in (None, {"title": "Missing content"}, {**self.note, "seconds": -1}):
            self.assertEqual(self.client.put(path, json=body).status_code, 422)
        self.assertEqual(self.client.get("/api/notes").json(), [row])

    def test_history_survives_reopening_with_same_cookie(self):
        row = self.client.post("/api/notes", json=self.note).json()
        self.assertNotIn("owner", row)
        with TestClient(main.app) as other:
            self.assertEqual(other.get("/api/notes").json(), [])
        with TestClient(main.app, cookies=self.client.cookies) as reopened:
            response = reopened.get("/api/notes")
            self.assertEqual(response.json(), [row])
            self.assertEqual(response.headers["cache-control"], "no-store")

    def test_deleted_note_cannot_be_edited_or_deleted_again(self):
        row = self.client.post("/api/notes", json=self.note).json()
        path = "/api/notes/" + row["id"]
        self.assertEqual(self.client.delete(path).status_code, 200)
        self.assertEqual(self.client.delete(path).status_code, 404)
        self.assertEqual(self.client.put(path, json=self.note).status_code, 404)
        self.assertEqual(self.client.get("/api/history-status").json()["visible"], 0)

    def test_invalid_translation_skips_model(self):
        with patch.object(translation, "load_model") as loader:
            for text in ("", "English only", "a" * 100001):
                response = self.client.post("/api/translate", json={"text": text})
                self.assertEqual(response.status_code, 422)
            loader.assert_not_called()

    def test_translation_recovers_after_model_error(self):
        with patch.object(translation, "translate_part") as translate:
            translate.side_effect = [RuntimeError("private detail"), "Hello"]
            body = {"text": "नमस्ते"}
            failed = self.client.post("/api/translate", json=body)
            self.assertEqual(failed.status_code, 503)
            self.assertNotIn("private detail", failed.text)
            retry = self.client.post("/api/translate", json=body)
            self.assertEqual(retry.status_code, 200)
            self.assertEqual(retry.json(), {"english": "Hello"})
