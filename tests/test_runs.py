"""Exercise only fake run failures and disposable storage."""

import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app.fdb_service import BusyError, ServiceError
from app.scheduler import ScheduleManager
from app.server import create_app


class RunPrivacyTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.state = dict(profile={"email": "reader@example.invalid"}, letters_warning_accepted=True)
        upstream = Mock(FREE_MAIL={}, DAY=86400, SILENCE_DAYS=1, WALL_WHY="")
        upstream.load.return_value = self.state
        upstream.share.return_value = {}
        upstream.more.return_value = []
        with patch("app.fdb_service.resolve_upstream_dir", return_value=Path(tmp.name)), \
             patch("app.fdb_service.load_fdb_module", return_value=upstream), \
             patch("app.server.ScheduleManager") as scheduler:
            scheduler.return_value.get_status.return_value = {}
            app = create_app(data_dir=tmp.name, start_scheduler=False)
        self.client = app.test_client()
        self.service = app.extensions["fdb_service"]
        self.run = self.enterContext(patch("app.fdb_service.subprocess.run"))

    def test_pending_and_history_never_include_exception_details(self):
        cases = [
            ("/api/runs/now", RuntimeError("private marker"), 1),
            ("/api/actions/send-queued", OSError("private marker"), 1),
            ("/api/actions/check-inbox", subprocess.TimeoutExpired(
                "fixture", 1, output=b"private marker", stderr=b"private marker"
            ), 124),
        ]
        with patch.dict(os.environ, {"FDB_SMTP_PASS": "fixture"}):
            for path, error, code in cases:
                self.run.side_effect = error
                with self.subTest(path=path), patch("app.fdb_service.threading.Thread") as thread:
                    response = self.client.post(path, json={})
                    self.assertEqual(response.status_code, 202)
                    pending = response.get_json()["run"]
                    self.assertEqual(pending["status"], "running")
                    self.assertEqual(pending["output"], "")
                    thread.return_value.start.assert_called_once()
                    # Run the pending worker synchronously, with the subprocess mocked.
                    thread.call_args.kwargs["target"]()
                    for endpoint, key in (("/api/runs", "runs"), ("/api/dashboard", "recent_runs")):
                        page = self.client.get(endpoint)
                        self.assertEqual(page.status_code, 200)
                        self.assertNotIn(b"private marker", page.data)
                        run = page.get_json()[key][0]
                        self.assertEqual(run["id"], pending["id"])
                        self.assertEqual((run["status"], run["exit_code"]), ("error", code))

    def test_failed_blocking_run_returns_safe_summary(self):
        self.run.side_effect = RuntimeError("private marker")
        run = self.service.start_auto_run(blocking=True)
        self.assertEqual(run["output"], "Failed to execute script.")
        self.assertEqual(run["exit_code"], 1)

    def test_missing_settings_and_consent_still_block_sending(self):
        self.assertEqual(self.client.post("/api/actions/send-queued").status_code, 400)
        self.state["letters_warning_accepted"] = False
        with patch.dict(os.environ, {"FDB_SMTP_PASS": "fixture"}):
            self.assertEqual(self.client.post("/api/actions/send-queued").status_code, 409)
        self.run.assert_not_called()

    def test_unexpected_request_failure_is_generic(self):
        with patch.object(self.service, "start_auto_run", side_effect=RuntimeError("private marker")), \
             self.assertLogs("app.server", level="ERROR") as logs:
            response = self.client.post("/api/runs/now", json={})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json(), {"error": "Internal server error."})
        self.assertNotIn("private marker", str(logs.output))
        self.run.assert_not_called()

    def test_scheduler_redacts_each_failure_category(self):
        manager = ScheduleManager(self.service.storage, self.service)
        for error, expected in [(BusyError, "skipped"), (ServiceError, "pre-check"),
                                (RuntimeError, "Unexpected scheduler error")]:
            with self.subTest(error=error), \
                 patch.object(self.service, "start_auto_run", side_effect=error("private marker")), \
                 self.assertLogs("app.scheduler", level="WARNING") as logs:
                manager._run_scheduled_job()
                page = self.client.get("/api/runs")
                self.assertEqual(page.status_code, 200)
                result = page.get_json()["runs"][0]
                self.assertEqual((result["status"], result["exit_code"]), ("error", 1))
                self.assertIn(expected, result["output"])
                self.assertNotIn(b"private marker", page.data)
                self.assertNotIn("private marker", str(logs.output))
        self.run.assert_not_called()
