"""Run without a desktop, model downloads or external network access."""

import http.client
from contextlib import closing
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import automation
import batch
import documents
import intelligence
import jobs
from tools_ui import verify_models


class ServiceTests(unittest.TestCase):
    def test_plugin_workflow(self):
        library = automation.Library(test=True)
        steps = library.data["flows"]["清理并编号"]
        self.assertEqual(library.apply(steps, "  A \n   A\n B ", []), "1. A\n2. B")

    def test_table_formats(self):
        table = [["品名", "型号"], ["螺母", "A&B"]]
        self.assertEqual(documents.parse_table(automation.table_html(table)), table)
        self.assertEqual(documents.parse_table(documents.md_table(table)), table)
        self.assertEqual(documents.parse_table("<fcel>品名<fcel>型号<nl><fcel>螺母<fcel>A&amp;B"), table)

    def test_api(self):
        server = automation.LocalAPI()

        def request(path, body=None, token=None):
            headers = {"Authorization": "Bearer " + token} if token else {}
            with closing(http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)) as client:
                payload = None if body is None else json.dumps(body).encode()
                client.request("POST" if payload else "GET", path, payload, headers)
                response = client.getresponse()
                return response.status, json.loads(response.read())

        try:
            self.assertEqual(request("/v1/health")[0], 401)
            self.assertEqual(request("/v1/health", token=server.secret)[0], 200)
            status, data = request(
                "/v1/extract", {"text": "型号：A-86", "fields": "型号"}, server.secret
            )
            self.assertEqual((status, data["fields"]), (200, {"型号": "A-86"}))
        finally:
            server.close().join(timeout=5)
        self.assertFalse(server.worker.is_alive())

    def test_model_paths(self):
        with (
            tempfile.TemporaryDirectory() as scratch,
            patch.object(intelligence, "MODELS", Path(scratch)),
            patch.object(intelligence, "VISION", Path(scratch) / "vision"),
        ):
            self.assertEqual(
                [status for _, _, status, _ in intelligence.model_info()],
                [True, False, False, False, False],
            )
            self.assertIn("3 个文件符合参考版本", verify_models(threading.Event()))
            with self.assertRaisesRegex(ValueError, "en_zh"):
                intelligence.translate(["Test"], "en_zh")

    def test_queue_order_and_recovery(self):
        with (
            tempfile.TemporaryDirectory() as work,
            patch("desktop.app_data", return_value=Path(work)),
            patch.object(batch, "memory_ready", return_value=True),
        ):
            items = [jobs.Item("a", "a.pdf", 0), jobs.Item("b", "a.pdf", 1)]
            completed = []
            queue = jobs.Queue([])
            queue.completed.connect(lambda item, r: completed.append((item.page, r)))

            def simulate(args, stop):
                calls.append(int(args[args.index("--page") + 1]))
                if len(calls) == 1:
                    return 1
                Path(args[-1]).write_text(json.dumps({"text": str(calls[-1])}), encoding="utf8")
                return 0

            calls = []
            with patch.object(batch, "_run", side_effect=simulate):
                queue.batch(items)
            self.assertEqual(calls, [1, 1, 2])
            self.assertEqual(completed, [(0, {"text": "1"}), (1, {"text": "2"})])

    def test_wait_is_cancellable(self):
        queue = jobs.Queue([])
        with (
            tempfile.TemporaryDirectory() as work,
            patch("desktop.app_data", return_value=Path(work)),
            patch.object(batch, "memory_ready", return_value=False),
            patch.object(queue.stop, "wait", side_effect=lambda seconds: queue.cancel()),
        ):
            with self.assertRaises(jobs.Cancelled):
                queue.batch([jobs.Item("test", "test.pdf")])


if __name__ == "__main__":
    unittest.main()
