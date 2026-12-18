"""Run python3 -B -m unittest test_server.py. No model or external service required."""
import contextlib
import gzip
import http.client
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import uuid
import models
import server


def sample():
    return dict(id=str(uuid.uuid4()), at="2026-12-18T10:00:00.000Z", question="What changed?",
                result=dict(status="answer", text="Demand grew by 5% in the period.",
                            citations=[dict(slot="TCS-2024-25-FY-AR", page=10,
                                            quote="Demand grew by 5% in the period.")]),
                latencyMs=10.3, feedback=None, review=None, judge=None, reason="", checks={})


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = root = Path(cls.temp.name).resolve()
        (root / "web").mkdir()
        (root / "web/index.html").write_text("<h1>FinLens</h1>")
        (root / "web/app.mjs").write_text("export default true")
        (root / "web/backdoor.js").symlink_to(root / "server.py")
        (root / "server.py").write_text("no source")
        (root / "data").mkdir()
        (root / "data/chunks.json.gz").write_bytes(gzip.compress(b"[]"))
        (root / "data/secret.json").write_text("{}")
        cls.store = server.EventStore(root / "local")
        cls.httpd = server.create_server(0, cls.store, root)
        cls.port = cls.httpd.server_port
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.thread.join()
        cls.httpd.server_close()
        cls.temp.cleanup()

    def setUp(self):
        self.store.clear()

    def call(self, path="/api/events", method="GET", data=None, **headers):
        if data is not None:
            headers.setdefault("Content-Type", "application/json")
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)) as client:
            client.request(method, path, None if data is None else json.dumps(data), headers)
            response = client.getresponse()
            body = response.read()
            if path.startswith("/api/"):
                body = json.loads(body)
            return response.status, body, response.headers

    def test_index_and_assets(self):
        self.assertIn(b"FinLens", self.call("/")[1])
        self.assertEqual(self.call("/app.mjs?x=2")[2]["Content-Type"], "text/javascript")
        code, body, headers = self.call("/data/chunks.json.gz")
        self.assertEqual((code, gzip.decompress(body)), (200, b"[]"))
        self.assertNotIn("Content-Encoding", headers)
        self.assertEqual(self.call("/app.mjs", "HEAD")[1], b"")

    def test_local_only(self):
        self.assertEqual(self.httpd.server_address[0], "127.0.0.1")
        for headers in ({"Origin": "https://example.test"}, {"Host": "example.test"},
                        {"Sec-Fetch-Site": "cross-site"}, {"Origin": "null"}):
            self.assertEqual(self.call(**headers)[0], 403)
            self.assertEqual(self.call(method="DELETE", **headers)[0], 403)
        self.assertEqual(self.call(Origin=f"http://127.0.0.1:{self.port}")[0], 200)

    def test_deny_non_assets(self):
        for path in ("/web/../server.py", "/../server.py", "/local/events.sqlite3",
                     "/server.py", "/data/secret.json", "/web/backdoor.js", "/%2e%2e/server.py",
                     "/.env", "/web/.hidden.js", "/benchmark/cases.json"):
            self.assertEqual(self.call(path)[0], 404, path)

    def test_upsert_restart_delete(self):
        record = sample()
        for label in ("pass", "uncertain", "fail"):
            record["review"] = label
            self.assertEqual(self.call(method="POST", data=record)[:2], (200, {"ok": True}))
        self.assertEqual(self.call()[1], {"events": [record]})
        self.assertEqual(server.EventStore(self.root / "local").events(), [record])
        self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.call(method="DELETE")[0], 200)
        self.assertEqual(self.call()[1], {"events": []})

    def test_server_clock_retention(self):
        with patch.object(server.time, "time", return_value=time.time() - 86400 * 31):
            self.store.save(sample())
        self.assertEqual(self.store.events(), [])

    def test_judgment_race(self):
        event = sample()
        self.store.save(event)
        self.store.save(dict(event, review="fail"))
        answer = {"verdict": "pass", "model": "test"}
        self.assertTrue(self.store.update_judge(event, answer))
        self.assertEqual(self.store.events()[0]["review"], "fail")
        self.assertFalse(self.store.update_judge(event, answer))
        self.store.clear()
        self.assertFalse(self.store.update_judge(event, answer))

    def test_validate_event(self):
        for data in ([], {}, dict(sample(), id="invalid"), dict(sample(), latencyMs=-3),
                     dict(sample(), review="wrong"), dict(sample(), feedback="upvote"),
                     dict(sample(), result=None)):
            self.assertEqual(self.call(method="POST", data=data)[0], 400)
        self.assertEqual(self.call(method="POST", data=sample(), **{"Content-Type":"text/plain"})[0], 400)

    def test_models_disabled_by_default(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(models, "_ollama") as ollama:
            info = self.call("/api/model")[1]
            self.assertFalse(info["available"])
            self.assertTrue(info["reason"])
            self.assertEqual(self.call("/api/model", "POST", dict(sample(), action="judge"))[0], 503)
            ollama.assert_not_called()


class ModelTests(unittest.TestCase):
    def test_exclude_cloud_and_duplicate_models(self):
        catalog = {"models": [{"name": "a:latest", "digest": "abc"},
                               {"name": "alias:latest", "digest": "abc"},
                               {"name": "b:cloud", "digest": "xyz"},
                               {"name": "c:latest", "remote_host":"remote.example"}]}
        for judge in ("alias", "b:cloud", "c", "unknown"):
            with patch.dict(os.environ, FINLENS_WRITER="a", FINLENS_JUDGE=judge), patch.object(
                    models, "_ollama", return_value=catalog):
                self.assertEqual(models.configuration()["generator"], "a:latest")
                self.assertFalse(models.configuration()["judge"])

    def test_writer_extractive(self):
        with patch.object(models, "configuration", return_value={"generator":"writer"}), patch.object(
                models, "_complete", return_value=({"ids":[1], "text":"invented"}, {})):
            response = models.run_model(dict(sample(), action="generate"))
            self.assertEqual(response["text"], "Demand grew by 5% in the period. [1]")

    def test_writer_cannot_overwrite_protected_answer(self):
        for patch_data in ({"status":"restricted"}, {"status":"clarify"}, {"formula":"A/B"},
                           {"citations":[{"quote":"You should buy ten shares in TCS."}]}, {"values":[1]}):
            record = sample()
            record["result"].update(patch_data)
            with patch.object(models, "configuration", return_value={"generator":"writer"}), patch.object(
                    models, "_complete") as completion, self.assertRaises(models.ModelError):
                models.run_model(dict(record, action="generate"))
            completion.assert_not_called()

    def test_writer_id_validation(self):
        for ids in ([3], [], [-1], [True], ["1"], [1,1]):
            with patch.object(models, "configuration", return_value={"generator":"writer"}), patch.object(
                    models, "_complete", return_value=({"ids":ids}, {})), self.assertRaises(models.ModelError):
                models.run_model(dict(sample(), action="generate"))

    def test_judge_does_not_see_labels(self):
        judgments = {"support":"fail", "relevance":"pass", "completeness":"pass", "reason":"Missing context."}
        with patch.object(models, "configuration", return_value={"judge":"reviewer"}), patch.object(
                models, "_complete", return_value=(judgments, {})) as llm:
            judgment = models.run_model(dict(sample(), action="judge", review="pass", reason="SECRET"))
            self.assertEqual(judgment["verdict"], "fail")
            self.assertNotIn("SECRET", str(llm.call_args))
            judgments["support"] = "invalid"
            with self.assertRaises(models.ModelError):
                models.run_model(dict(sample(), action="judge"))

    def test_calibration_abstentions(self):
        records = [dict(review=h, judge={"model":"J", "verdict":j}) for h,j in [
            ("pass","pass"),("fail","uncertain"),("fail","pass"),("fail","fail"),("uncertain","pass")]]
        output = models.calibration(records)
        stats = output["byJudge"]["J / unknown"]
        self.assertEqual(stats["failureRecall"], 1/3)
        self.assertEqual(stats["missedFailures"], 2)
        self.assertEqual(stats["labeled"], 4)
        self.assertEqual(stats["agreement"], 0.5)
        self.assertFalse(output["releaseValidated"])


if __name__ == "__main__":
    unittest.main()
