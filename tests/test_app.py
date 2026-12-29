"""Comprehensive integration & unit tests for the FDB Docker Web UI & Scheduler."""

from __future__ import annotations

import base64
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from app.config import AppStorage
from app.scheduler import (
    describe_schedule,
    preview_next_runs,
    validate_and_normalize_schedule,
)
from app.server import create_app


def _find_test_upstream() -> Path:
    candidates = [
        Path(os.environ.get("FDB_UPSTREAM_DIR", "")) if os.environ.get("FDB_UPSTREAM_DIR") else None,
        Path(__file__).resolve().parent.parent / "upstream",
    ]
    for c in candidates:
        if c and (c / "fuck_data_brokers.py").is_file():
            return c
    raise RuntimeError("Set FDB_UPSTREAM_DIR to a clone of f-ck_data_brokers before running tests.")


class TestScheduleValidation(unittest.TestCase):
    def test_daily_schedule_and_preview(self):
        cfg = validate_and_normalize_schedule({
            "enabled": True,
            "mode": "daily",
            "time": "08:30",
            "timezone": "America/Chicago",
        })
        self.assertEqual(cfg["time"], "08:30")
        self.assertIn("Every day at 08:30", describe_schedule(cfg))
        upcoming = preview_next_runs(cfg, count=3)
        self.assertEqual(len(upcoming), 3)

    def test_weekly_schedule_validation(self):
        cfg = validate_and_normalize_schedule({
            "enabled": True,
            "mode": "weekly",
            "time": "14:15",
            "days_of_week": ["fri", "mon", "mon"],
            "timezone": "UTC",
        })
        self.assertEqual(cfg["days_of_week"], ["mon", "fri"])
        self.assertIn("Mon, Fri", describe_schedule(cfg))

        with self.assertRaises(Exception):
            validate_and_normalize_schedule({
                "enabled": True,
                "mode": "weekly",
                "time": "09:00",
                "days_of_week": [],
                "timezone": "UTC",
            })

    def test_monthly_interval_and_cron(self):
        m = validate_and_normalize_schedule({
            "enabled": True,
            "mode": "monthly",
            "time": "07:00",
            "day_of_month": 15,
            "timezone": "Europe/London",
        })
        self.assertEqual(len(preview_next_runs(m, count=2)), 2)

        iv = validate_and_normalize_schedule({
            "enabled": True,
            "mode": "interval",
            "interval_hours": 48,
            "timezone": "UTC",
        })
        self.assertIn("Every 2 days", describe_schedule(iv))

        cr = validate_and_normalize_schedule({
            "enabled": True,
            "mode": "cron",
            "cron": "15 10 * * 1,4",
            "timezone": "UTC",
        })
        self.assertEqual(len(preview_next_runs(cr, count=4)), 4)

        with self.assertRaises(Exception):
            validate_and_normalize_schedule({
                "enabled": True,
                "mode": "cron",
                "cron": "invalid cron",
                "timezone": "UTC",
            })


class TestWebAPIAndRunner(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tmpdir.name) / "data"
        self.upstream_dir = _find_test_upstream()

        # Clear auth and SMTP env vars during test isolation
        self._old_env = {}
        for key in ("WEB_AUTH_PASS", "WEB_AUTH_USER", "FDB_SMTP_PASS", "FDB_SMTP_HOST", "FDB_HOME"):
            self._old_env[key] = os.environ.pop(key, None)

        self.app = create_app(
            data_dir=self.data_dir,
            upstream_dir=self.upstream_dir,
            start_scheduler=True,
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.app.extensions["fdb_scheduler"].shutdown()
        for key, val in self._old_env.items():
            if val is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = val
        self.tmpdir.cleanup()

    def test_health_and_meta(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {"status": "ok"})

        meta = self.client.get("/api/meta").get_json()
        self.assertTrue(len(meta["places"]) >= 10)
        self.assertIn("UTC", meta["timezones"])

        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"f*ck_data_brokers", page.data)

    def test_broker_stages_and_filters_preserve_legacy_status(self):
        service = self.app.extensions["fdb_service"]
        cases = {
            "new": (None, "pending", "Not contacted"),
            "letter": ({"state": "draft"}, "draft", "Email drafted"),
            "sheet": ({"state": "draft", "via": "form"}, "form", "Form pending"),
            "redirect": ({"state": "form"}, "form", "Form pending"),
            "waiting": ({"state": "sent", "sent_at": 1}, "sent", "Sent – awaiting response"),
            "reply": ({"state": "acknowledged"}, "replied", "Response received"),
            "verify": ({"state": "sent", "log": ["2026-01-01  Reply: click_link."]},
                       "replied", "Response received"),
            "deleted": ({"state": "done"}, "done", "Deletion confirmed"),
            "absent": ({"state": "no_record"}, "no_record", "No record found"),
            "optout": ({"state": "suppressed"}, "suppressed", "Opted out – deletion unconfirmed"),
            "failed": ({"state": "bounced"}, "bounced", "Delivery failed"),
            "blocked": ({"state": "id_wall"}, "blocked", "Form blocked"),
            "unknown": ({"state": "future_state"}, "review", "Needs review"),
            "excluded": ({"state": "sent"}, "skipped", "Skipped"),
        }
        state = {"brokers": {}, "requests": {}, "skip": ["excluded"], "profile": None}
        state["requests"]["old"] = {"broker": "letter", "state": "done"}
        for name, (record, _, _) in cases.items():
            state["brokers"][name] = {"name": name, "email": name + "@example.org"}
            if record:
                state["requests"][name] = dict(record, broker=name)
        service.fdb.save(state)
        page = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("Already asked", page)
        rows = self.client.get("/api/brokers").get_json()["brokers"]
        self.assertEqual(len(rows), len(cases))
        for row in rows:
            _, stage, label = cases[row["key"]]
            self.assertEqual((row["stage"], row["stage_label"]), (stage, label))
            self.assertIn(f'<option value="{stage}">{label}</option>', page)
            old = stage if stage in ("pending", "skipped") else "asked"
            self.assertEqual(row["status"], old)
            result = self.client.get("/api/brokers", query_string={"status": stage}).get_json()
            self.assertEqual({b["key"] for b in result["brokers"]},
                             {k for k, case in cases.items() if case[1] == stage})
        legacy = self.client.get("/api/brokers?status=asked").get_json()
        self.assertEqual(legacy["total"], len(cases) - 2)
        self.assertEqual(service.fdb.load(), state)

    def test_theme_and_favicons(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn('id="dark-mode" role="switch"', page)
        for url, marker in (("/static/favicon.svg", b"<svg"), ("/favicon.ico", bytes([0, 0, 1, 0])),
                            ("/static/theme.js", b"prefers-color-scheme")):
            self.assertIn(url, page)
            with self.client.get(url) as response:
                self.assertEqual(response.status_code, 200)
                self.assertIn(marker, response.data)

    def test_additional_addresses_round_trip(self):
        profile = {
            "name": "Ada Lovelace", "email": "ada@example.org",
            "email2": "old@example.org,other@example.org", "place": "california",
            "city": "San Francisco", "region": "CA", "country": "USA",
        }
        self.assertEqual(self.client.put("/api/profile", json=profile).status_code, 200)
        saved = self.client.get("/api/dashboard").get_json()["profile"]
        self.assertEqual(saved["email"], profile["email"])
        self.assertEqual(saved["email2"], "old@example.org, other@example.org")
        profile["email2"] = "old@example.org,invalid"
        self.assertEqual(self.client.put("/api/profile", json=profile).status_code, 400)
        self.assertEqual(self.client.get("/api/dashboard").get_json()["profile"], saved)

    def _set_ma_profile(self, **changes):
        profile = {
            "name": "Ada Lovelace", "email": "ada@example.org",
            "email2": "old@example.org,other@example.org", "place": "us_other",
            "city": "Boston", "region": "MA", "country": "USA",
        }
        self.assertEqual(self.client.put("/api/profile", json=profile | changes).status_code, 200)
        return self.app.extensions["fdb_service"]

    def test_send_permission_and_revocation(self):
        from app.fdb_service import ServiceError

        service = self._set_ma_profile()
        path = "/api/settings/send-consent"
        self.assertEqual(self.client.put(path, json={"enabled": "false"}).status_code, 400)
        self.assertFalse(self.client.get("/api/dashboard").get_json()["send_consent"])
        with mock.patch("app.fdb_service.subprocess.run") as run:
            self.assertEqual(self.client.post("/api/runs/now", json={"send": True}).status_code, 409)
            self.assertEqual(self.client.put(path, json={"enabled": True}).status_code, 200)
            self.assertTrue(service.fdb.load()["letters_warning_accepted"])
            run.assert_not_called()
            service.storage.save_config({"automation": {"limit": 15, "send": True, "inbox": False}})
            run.return_value = mock.Mock(returncode=0, stdout="", stderr="")
            service.start_auto_run(trigger="scheduled", limit=35, blocking=True)
            self.assertEqual(run.call_args.args[0][-4:], ["auto", "--limit", "15", "--send"])
            service.start_custom_command("manual-send", ["send", "--limit", "1"], blocking=True)
            self.assertEqual(run.call_args.args[0][-3:], ["send", "--limit", "1"])
            service.add_broker("Alpha", "alpha@example.invalid")
            service.mark_sent(service.write_letters()["refs"])
            self.assertEqual(self.client.put(path, json={"enabled": False}).status_code, 200)
            with self.assertRaises(ServiceError):
                service.start_auto_run(trigger="scheduled", blocking=True)
            with self.assertRaises(ServiceError):
                service.start_custom_command("manual-send", ["send", "--limit", "1"], blocking=True)
            self.assertEqual(run.call_count, 2)

    def test_backlog_cap_preserves_followups(self):
        from app.run_cli import cap_queue

        tracker = self._set_ma_profile().fdb.tracker
        items = [{"ref": str(i), "label": "request"} for i in range(34)]
        items.append({"ref": "follow", "label": "reminder"})
        state = {"requests": {item["ref"]: {} for item in items}}
        with mock.patch.object(tracker, "held", return_value=set()), \
                mock.patch.object(tracker.records, "unsent", return_value=items), \
                mock.patch.object(tracker, "send_queue", tracker.send_queue):
            cap_queue(tracker, 15)
            self.assertEqual(len(tracker.send_queue(state, 20, scheduled=True)), 16)
            self.assertEqual(len(tracker.send_queue(state, 1)), 2)
            self.assertEqual(tracker.send_queue(state, 20, first_letters=False), items[-1:])

    def test_background_form_checks(self):
        service = self._set_ma_profile()
        state = service.fdb.load()
        for name in ("alpha", "beta"):
            site = f"https://{name}.example.org"
            state["brokers"]["me-" + name] = {
                "name": name, "email": "", "website": site,
                "rights_url": site + "/privacy", "source": "added by you",
            }
        service.fdb.save(state)
        refs = service.write_forms()["refs"]
        path = "/api/outbox/checks"

        def wait():
            for _ in range(200):
                status = self.client.get(path).get_json()
                if not status["running"]:
                    return status
                time.sleep(0.02)
            self.fail("Form check did not finish")

        self.assertEqual(self.client.post(path, json={}).status_code, 400)
        self.assertEqual(self.client.post(path, json={"ref": "bogus"}).status_code, 400)
        reader = service.fdb.form_check.__globals__
        fetch = mock.Mock(side_effect=[OSError("offline"), "<html></html>", "<html></html>"])
        with mock.patch.dict(reader, {"read_page": fetch}):
            self.assertEqual(self.client.post(path, json={"ref": "all"}).status_code, 202)
            self.assertEqual(wait(), {"total": 2, "done": 2, "unsaved": 0, "running": False})
            forms = service.get_outbox()["forms"]
            self.assertEqual(sum(bool(f["check"].get("unavailable")) for f in forms), 1)
            self.assertEqual(self.client.post(path, json={"ref": refs[0]}).status_code, 202)
            self.assertEqual(wait()["done"], 1)
            self.assertEqual(fetch.call_count, 3)
        state = service.fdb.load()
        self.assertTrue(all(not r["sent_at"] for r in state["requests"].values()))
        state["requests"][refs[0]]["form_url"] = "https://alpha.example.org/new-form"
        service.fdb.save(state)
        self.assertIsNone(next(f["check"] for f in service.get_outbox()["forms"] if f["ref"] == refs[0]))

    def test_form_sources_and_request_links(self):
        service = self._set_ma_profile()
        state = service.fdb.load()
        url = "https://gamma.example.org/privacy"
        state["brokers"]["me-form"] = {
            "name": "Gamma", "email": "", "website": "https://gamma.example.org",
            "rights_url": url, "source": "added by you",
        }
        service.fdb.save(state)
        ref, = service.write_forms()["refs"]

        def card():
            return self.client.get("/api/outbox").get_json()["forms"][0]

        self.assertEqual(card()["source"], "Direct form")
        state = service.fdb.load()
        req = state["requests"][ref]
        req.update(state="form", sent_at=123, form_url=url + "/delete")
        req["log"].append("Reply: use_form.")
        service.fdb.save(state)
        self.assertEqual(card()["source"], "Broker requested a form")
        self.assertEqual(card()["form_url"], url + "/delete")
        req["log"].append("Reply: bounced.")
        req.pop("form_url")
        service.fdb.save(state)
        self.assertEqual(card()["source"], "Email bounced")
        self.assertEqual(card()["form_url"], url)

    def _enable_ma_wording(self):
        response = self.client.put("/api/settings/ma-wording", json={"enabled": True})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.client.get("/api/dashboard").get_json()["ma_wording"])

    def test_ma_wording_is_optional_and_limited_to_massachusetts(self):
        service = self._set_ma_profile(region="Massachusetts")
        self.assertFalse(self.client.get("/api/dashboard").get_json()["ma_wording"])
        self._enable_ma_wording()
        for name, region, place, expected in (
            ("Alpha", "Massachusetts", "us_other", True),
            ("Beta", "NY", "us_other", False),
            ("Gamma", "MA", "california", False),
        ):
            with self.subTest(region=region, place=place):
                self._set_ma_profile(region=region, place=place)
                if not expected:
                    response = self.client.put("/api/settings/ma-wording", json={"enabled": True})
                    self.assertEqual(response.status_code, 400)
                service.add_broker(name, f"{name.lower()}@example.invalid")
                ref, = service.write_letters(match=name)["refs"]
                body = service.fdb.load()["requests"][ref]["body"]
                self.assertEqual("M.G.L. c. 214, § 1B" in body, expected)

    def test_regeneration_previews_then_updates_only_unsent_drafts(self):
        service = self._set_ma_profile()
        service.add_broker("Alpha", "alpha@example.invalid")
        service.add_broker("Beta", "beta@example.invalid")
        state = service.fdb.load()
        state["brokers"]["me-form"] = {
            "name": "Gamma", "email": "", "website": "https://gamma.example.org",
            "rights_url": "https://gamma.example.org/form", "source": "added by you",
        }
        service.fdb.save(state)
        sent, pending = service.write_letters()["refs"]
        form, = service.write_forms()["refs"]
        service.mark_sent([sent])  # Record a synthetic sent item without contacting a broker.
        before = service.fdb.load()
        self.assertNotIn("M.G.L.", before["requests"][pending]["body"])
        self._enable_ma_wording()
        outbox = service.fdb_home / "outbox"
        files = {path: path.read_bytes() for path in outbox.iterdir() if path.is_file()}
        with mock.patch("app.fdb_service.subprocess.run") as run:
            preview = self.client.post("/api/drafts/preview", json={}).get_json()
            self.assertEqual((preview["emails"], preview["forms"]), (1, 1))
            self.assertIn("M.G.L. c. 214, § 1B", preview["sample"])
            self.assertEqual(service.fdb.load(), before)
            self.assertEqual({path: path.read_bytes() for path in files}, files)
            result = self.client.post("/api/drafts/regenerate", json={"token": preview["token"]})
            self.assertEqual(result.status_code, 200)
            run.assert_not_called()
        after = service.fdb.load()["requests"]
        self.assertEqual(set(after), set(before["requests"]))
        self.assertEqual(after[sent], before["requests"][sent])
        for ref, page in ((pending, "send.html"), (form, "forms.html")):
            self.assertIn("M.G.L. c. 214, § 1B", after[ref]["body"])
            self.assertFalse(after[ref]["sent_at"])
            self.assertIn("M.G.L.", (outbox / page).read_text())
        for address in ("ada@example.org", "old@example.org", "other@example.org"):
            self.assertIn(address, after[pending]["body"])
        self.assertIn("M.G.L.", Path(after[pending]["draft"]).read_text())
        self.assertEqual(self.client.get("/api/runs").get_json()["runs"], [])

    def test_regeneration_rejects_stale_preview_and_unsafe_removal(self):
        service = self._set_ma_profile()
        key = service.add_broker("Alpha", "alpha@example.invalid")["key"]
        service.write_letters()
        self._enable_ma_wording()
        # Older installations have no "mail" key until their first follow-up.
        initial = service.fdb.load()
        initial.pop("mail", None)
        service.fdb.save(initial)
        preview = self.client.post("/api/drafts/preview", json={}).get_json()
        self.assertEqual(preview["emails"], 1)
        self._set_ma_profile(email2="changed@example.org")
        before = service.fdb.load()
        self.assertEqual(self.client.post("/api/drafts/regenerate", json={}).status_code, 400)
        result = self.client.post("/api/drafts/regenerate", json={"token": preview["token"]})
        self.assertEqual(result.status_code, 409)
        self.assertEqual(service.fdb.load(), before)
        # Native redraft drops requests when broker eligibility changes. Never do this silently.
        before["brokers"][key]["only"] = ["california"]
        service.fdb.save(before)
        self.assertEqual(self.client.post("/api/drafts/preview", json={}).status_code, 409)
        self.assertEqual(service.fdb.load(), before)

    def test_full_profile_schedule_brokers_outbox_reply_flow(self):
        # Dashboard starts unconfigured
        dash = self.client.get("/api/dashboard").get_json()
        self.assertFalse(dash["profile_configured"])

        # Reject an empty name (upstream accepts mononyms)
        bad = self.client.put("/api/profile", json={
            "name": "",
            "email": "test.user@example.com",
            "place": "california",
        })
        self.assertEqual(bad.status_code, 400)

        # Save valid profile
        ok = self.client.put("/api/profile", json={
            "name": "Ada Lovelace",
            "email": "ada.lovelace@gmail.com",
            "email2": "ada.old@example.org",
            "city": "San Francisco",
            "region": "CA",
            "country": "USA",
            "place": "california",
        })
        self.assertEqual(ok.status_code, 200)

        dash = self.client.get("/api/dashboard").get_json()
        self.assertTrue(dash["profile_configured"])
        self.assertEqual(dash["detected_smtp_host"], "smtp.gmail.com")
        self.assertEqual(dash["detected_imap_host"], "imap.gmail.com")

        # Configure and enable schedule
        sched_resp = self.client.put("/api/settings/schedule", json={
            "enabled": True,
            "mode": "weekly",
            "time": "10:15",
            "days_of_week": ["mon", "thu"],
            "timezone": "America/Los_Angeles",
        })
        self.assertEqual(sched_resp.status_code, 200)
        sched_data = sched_resp.get_json()
        self.assertTrue(sched_data["schedule_status"]["enabled"])
        self.assertIsNotNone(sched_data["schedule_status"]["next_run_iso"])

        # Configure automation options
        auto_resp = self.client.put("/api/settings/automation", json={
            "limit": 5,
            "send": False,
            "inbox": False,
        })
        self.assertEqual(auto_resp.status_code, 200)

        # Save mail password and verify it is never returned by API
        mail_resp = self.client.put("/api/settings/mail", json={
            "smtp_host": "",
            "smtp_port": 587,
            "smtp_ssl": False,
            "smtp_user": "",
            "imap_host": "",
            "smtp_pass": "super-secret-app-pass",
        })
        self.assertEqual(mail_resp.status_code, 200)
        mail_json = mail_resp.get_json()["mail"]
        self.assertTrue(mail_json["has_smtp_pass"])
        self.assertEqual(mail_json["smtp_pass_source"], "config")
        self.assertNotIn("super-secret-app-pass", json.dumps(mail_json))

        # Add synthetic brokers (avoid hitting live network during unit test)
        add1 = self.client.post("/api/brokers/add", json={
            "name": "Example Data Corp",
            "email": "privacy@example-broker.invalid",
            "website": "https://example-broker.invalid",
        })
        self.assertEqual(add1.status_code, 200)
        add2 = self.client.post("/api/brokers/add", json={
            "name": "SkipMe Marketing LLC",
            "email": "optout@skipme.invalid",
            "website": "https://skipme.invalid",
        })
        self.assertEqual(add2.status_code, 200)
        skip_key = add2.get_json()["key"]

        # Skip second broker by key
        sk = self.client.post("/api/brokers/skip", json={"key": skip_key, "skip": True})
        self.assertEqual(sk.status_code, 200)

        # Draft letters
        wr = self.client.post("/api/letters/write", json={"limit": 10})
        self.assertEqual(wr.status_code, 200)
        self.assertEqual(wr.get_json()["written"], 1)
        ref = wr.get_json()["refs"][0]

        # Inspect outbox and raw send.html
        ob = self.client.get("/api/outbox").get_json()
        self.assertEqual(len(ob["emails"]), 1)
        self.assertEqual(ob["emails"][0]["ref"], ref)

        raw_send = self.client.get("/outbox/send.html")
        self.assertEqual(raw_send.status_code, 200)
        self.assertIn(b"Example Data Corp", raw_send.data)

        # Mark as sent
        ms = self.client.post("/api/outbox/mark-sent", json={"refs": [ref]})
        self.assertEqual(ms.status_code, 200)
        self.assertEqual(ms.get_json()["marked_sent"], [ref])

        # Analyze a broker reply demanding photo ID -> should draft refusal answer!
        rep = self.client.post("/api/replies", json={
            "ref": ref,
            "text": "Please provide a copy of your government-issued photo ID to verify your request.",
        })
        self.assertEqual(rep.status_code, 200)
        rep_json = rep.get_json()
        self.assertEqual(rep_json["kind"], "wants_id")
        self.assertIsNotNone(rep_json["answer"])

        # Verify request list reflects answered state
        reqs = self.client.get("/api/requests").get_json()
        self.assertEqual(reqs["total"], 1)
        self.assertEqual(reqs["requests"][0]["state"], "answered")

    def test_real_subprocess_auto_run_without_sending(self):
        service = self._set_ma_profile()
        self._enable_ma_wording()

        # Trigger real subprocess `fuck_data_brokers.py auto --limit 3` (no --send, no --inbox)
        # Note: if offline, fuck_data_brokers.py seamlessly falls back to bundled brokers.json!
        resp = self.client.post("/api/runs/now", json={"limit": 3, "send": False, "inbox": False})
        self.assertEqual(resp.status_code, 202)
        run_id = resp.get_json()["run"]["id"]

        # Wait up to 30 seconds for background subprocess to finish
        deadline = time.time() + 30
        final_run = None
        while time.time() < deadline:
            runs_data = self.client.get("/api/runs").get_json()
            for r in runs_data["runs"]:
                if r["id"] == run_id and r["status"] != "running":
                    final_run = r
                    break
            if final_run:
                break
            time.sleep(0.25)

        self.assertIsNotNone(final_run, "Background auto run did not finish in time")
        self.assertEqual(final_run["status"], "success", f"Run failed: {final_run['output']}")
        self.assertEqual(final_run["exit_code"], 0)
        self.assertEqual(final_run["summary"].get("letters_written"), 3)
        self.assertGreaterEqual(final_run["summary"].get("waiting_to_send", 0), 3)
        requests = service.fdb.load()["requests"].values()
        self.assertTrue(any("M.G.L. c. 214, § 1B" in item["body"] for item in requests))
        self.assertFalse(any(item["sent_at"] for item in requests))

    def test_optional_basic_auth_protection(self):
        os.environ["WEB_AUTH_USER"] = "tester"
        os.environ["WEB_AUTH_PASS"] = "s3cr3t!"

        # /health stays open for Docker HEALTHCHECK
        self.assertEqual(self.client.get("/health").status_code, 200)

        # UI and API require Basic Auth
        self.assertEqual(self.client.get("/").status_code, 401)
        self.assertEqual(self.client.get("/api/dashboard").status_code, 401)

        creds = base64.b64encode(b"tester:s3cr3t!").decode("ascii")
        ok = self.client.get("/api/dashboard", headers={"Authorization": f"Basic {creds}"})
        self.assertEqual(ok.status_code, 200)

    def test_env_smtp_pass_overrides_config(self):
        os.environ["FDB_SMTP_PASS"] = "from-environment"
        dash = self.client.get("/api/dashboard").get_json()
        self.assertEqual(dash["config"]["mail"]["smtp_pass_source"], "env")
        self.assertTrue(dash["config"]["mail"]["has_smtp_pass"])

    def test_scheduled_job_execution_and_teach_chase(self):
        # Set up profile and trigger scheduled job directly
        self.client.put("/api/profile", json={
            "name": "Alan Turing",
            "email": "alan.turing@example.com",
            "city": "London",
            "region": "",
            "country": "UK",
            "place": "uk",
        })
        self.client.put("/api/settings/automation", json={"limit": 2, "send": False, "inbox": False})

        sched = self.app.extensions["fdb_scheduler"]
        sched._run_scheduled_job()

        runs = self.client.get("/api/runs").get_json()["runs"]
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["trigger"], "scheduled")
        self.assertEqual(runs[0]["status"], "success")
        self.assertEqual(runs[0]["summary"].get("letters_written"), 2)

        # Teach a custom classification phrase
        teach_resp = self.client.post("/api/teach", json={
            "kind": "done",
            "phrase": "all records purged from our database",
        })
        self.assertEqual(teach_resp.status_code, 200)
        self.assertEqual(teach_resp.get_json()["rules_you_taught"], 1)

        # Run chase endpoint
        chase_resp = self.client.post("/api/chase")
        self.assertEqual(chase_resp.status_code, 200)
        self.assertIn("reminders", chase_resp.get_json())
        self.assertIn("complaints", chase_resp.get_json())


if __name__ == "__main__":
    unittest.main()
