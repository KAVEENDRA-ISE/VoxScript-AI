import os, tempfile, unittest, wave
from fastapi.testclient import TestClient

temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + temp.name + "/test.db"
from backend.main import app


class Tests(unittest.TestCase):
    def test_notes(self):
        a, b = TestClient(app), TestClient(app)
        body = dict(title="Interview", content="Hello नमस्ते")
        self.assertEqual(
            a.post("/api/notes", json=dict(title="x", content=" ")).status_code, 422
        )
        row = a.post("/api/notes", json=body).json()
        path = "/api/notes/" + row["id"]
        self.assertEqual(a.get("/api/notes").json(), [row])
        self.assertEqual(b.get("/api/notes").json(), [])
        self.assertEqual(b.delete(path).status_code, 404)
        self.assertEqual(b.put(path, json=body).status_code, 404)
        a.put(path, json={**body, "title": "Changed"})
        self.assertEqual(a.get("/api/notes").json()[0]["title"], "Changed")
        a.delete(path)
        self.assertEqual(a.get("/api/notes").json(), [])

    @unittest.skipUnless(
        os.getenv("TEST_WAV"), "Set TEST_WAV to a 16 kHz mono PCM16 speech file"
    )
    def test_voice(self):
        with TestClient(app).websocket_connect(
            "/live", headers={"origin": "http://testserver"}
        ) as ws:
            with wave.open(os.environ["TEST_WAV"]) as f:
                while block := f.readframes(1600):
                    ws.send_bytes(block)
            ws.send_text("stop")
            completed = []
            partial = False
            while True:
                msg = ws.receive_json()
                if msg["final"]:
                    completed.append(msg["text"])
                elif msg["text"]:
                    partial = True
                if msg["done"]:
                    break
            print(completed)
            self.assertTrue(partial and any(completed))
