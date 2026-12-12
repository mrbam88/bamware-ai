"""Unit tests for the voice line's own logic. No network, no ElevenLabs, no agent.
    python3 -m unittest discover -s services/voice     (from the repo root)
"""
import json, os, sys, tempfile, threading, time, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voice, setup_agent  # noqa: E402


class Meter(unittest.TestCase):
    def setUp(self):
        self.now = time.mktime((2026, 12, 15, 12, 0, 0, 0, 0, -1))

    def test_reported_length_is_used(self):
        self.assertEqual(voice.billable_seconds({"start": self.now - 500, "seconds": 90}, self.now), 90)

    def test_unreported_session_counts_as_used_never_free(self):
        # opened an hour ago and never reported: the longest a call can run
        self.assertEqual(voice.billable_seconds({"start": self.now - 3600}, self.now), voice.MAX_SESSION_SECONDS)
        # still open, 20 s in
        self.assertEqual(voice.billable_seconds({"start": self.now - 20}, self.now), 20)

    def test_a_lying_page_cannot_report_more_than_a_call_can_last(self):
        self.assertLessEqual(voice.billable_seconds({"start": self.now, "seconds": 99999}, self.now), voice.MAX_SESSION_SECONDS + 30)

    def test_only_this_month_counts(self):
        last_month = time.mktime((2026, 11, 20, 12, 0, 0, 0, 0, -1))
        rows = [{"id": "a", "start": last_month, "seconds": 600}, {"id": "b", "start": self.now - 86400, "seconds": 120},
                {"id": "c", "start": self.now - 3600, "seconds": 60}]
        self.assertAlmostEqual(voice.minutes_used(rows, self.now), 3.0)

    def test_days_used_counts_distinct_days(self):
        rows = [{"id": "a", "start": self.now}, {"id": "b", "start": self.now - 60}, {"id": "c", "start": self.now - 2 * 86400},
                {"id": "d", "start": self.now - 30 * 86400}]
        self.assertEqual(voice.days_used(rows, self.now - 14 * 86400), 2)

    def test_later_line_for_the_same_session_wins(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sessions.jsonl")
            with open(path, "w") as f:
                f.write(json.dumps({"id": "s1", "start": 100}) + "\n" + "not json\n" + json.dumps({"id": "s1", "seconds": 42}) + "\n")
            rows = voice.read_sessions(path)
        self.assertEqual(rows, [{"id": "s1", "start": 100, "seconds": 42}])


class OpenLine(unittest.TestCase):
    def test_no_key_means_a_plain_refusal_not_a_crash(self):
        with mock.patch.object(voice, "config", return_value=("", "")):
            code, body = voice.open_line()
        self.assertEqual(code, 503); self.assertIn("not set up", body["error"])

    def test_cap_reached_closes_the_line_before_any_vendor_call(self):
        with mock.patch.object(voice, "config", return_value=("k", "a")), \
             mock.patch.object(voice, "read_sessions", return_value=[{"id": "x", "start": time.time() - 10, "seconds": 16 * 60}]), \
             mock.patch.object(voice, "MAX_SESSION_SECONDS", 3600), \
             mock.patch.object(voice, "eleven", side_effect=AssertionError("must not call the vendor")):
            code, body = voice.open_line()
        self.assertEqual(code, 402); self.assertEqual(body["minutes_cap"], voice.MONTHLY_MINUTES)

    def test_open_line_returns_token_and_never_the_key(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(voice, "STATE", d), \
             mock.patch.object(voice, "config", return_value=("SECRETKEY", "agent1")), \
             mock.patch.object(voice, "eleven", return_value={"token": "tok"}) as el:
            code, body = voice.open_line()
            self.assertEqual(len(voice.read_sessions()), 1)
        self.assertEqual(code, 200); self.assertEqual(body["conversationToken"], "tok")
        self.assertNotIn("SECRETKEY", json.dumps(body)); self.assertIn("agent_id=agent1", el.call_args[0][0])
        self.assertLessEqual(body["max_seconds"], voice.MAX_SESSION_SECONDS)


class Apartment(unittest.TestCase):
    def test_rejects_anything_that_is_not_a_button(self):
        with mock.patch.object(voice, "allowed_actions", return_value=["dim", "next"]):
            self.assertFalse(voice.run_apartment("rm -rf /")[0])
            self.assertFalse(voice.run_apartment("../do/x")[0])
            ok, msg = voice.run_apartment("bright"); self.assertFalse(ok); self.assertIn("no button", msg)
            self.assertFalse(voice.run_apartment(None)[0])


class Jobs(unittest.TestCase):
    def setUp(self):
        voice.JOBS.clear(); self.d = tempfile.TemporaryDirectory(); self.p = [mock.patch.object(voice, "STATE", self.d.name),
                                                                           mock.patch.object(voice, "halted", return_value=None)]
        for p in self.p: p.start()

    def tearDown(self):
        for t in threading.enumerate():   # let background workers finish before the temp folder goes away
            if t is not threading.current_thread() and t.daemon: t.join(2)
        for p in self.p: p.stop()
        self.d.cleanup()

    def wait(self, cond, seconds=3):
        end = time.time() + seconds
        while time.time() < end and not cond(): time.sleep(0.02)
        self.assertTrue(cond())

    def test_returns_at_once_and_the_answer_is_read_out_exactly_once(self):
        posted = []
        with mock.patch.object(voice, "UNCLAIMED_SECONDS", 30):
            job, err = voice.start_job("what shipped?", runner=lambda q: (True, "Two things."), notify=posted.append)
            self.assertIsNone(err); self.assertEqual(job["question"], "what shipped?")
            self.wait(lambda: job["status"] == "done")
            first = voice.collect_jobs(); second = voice.collect_jobs()
        self.assertEqual([j["answer"] for j in first["ready"]], ["Two things."]); self.assertEqual(second["ready"], [])
        self.assertEqual(posted, [])

    def test_unclaimed_answer_goes_to_discord(self):
        posted = []
        with mock.patch.object(voice, "UNCLAIMED_SECONDS", 0.3):
            job, _ = voice.start_job("status?", runner=lambda q: (True, "All good."), notify=posted.append)
            self.wait(lambda: len(posted) == 1)
        self.assertIn("All good.", posted[0]); self.assertIn("status?", posted[0])
        self.assertEqual(voice.collect_jobs()["ready"], [])   # not also read out later

    def test_a_crashing_agent_becomes_a_spoken_failure(self):
        def boom(q): raise RuntimeError("x")
        with mock.patch.object(voice, "UNCLAIMED_SECONDS", 30):
            job, _ = voice.start_job("q", runner=boom, notify=lambda t: None)
            self.wait(lambda: job["status"] == "failed")
        self.assertIn("broke", voice.collect_jobs()["ready"][0]["answer"])

    def test_halt_and_empty_question_start_nothing(self):
        self.assertIsNone(voice.start_job("   ")[0])
        with mock.patch.object(voice, "halted", return_value="over budget"):
            job, err = voice.start_job("q"); self.assertIsNone(job); self.assertIn("halted", err)
        self.assertEqual(voice.JOBS, {})


class AgentSetup(unittest.TestCase):
    def test_bodies_match_the_page_and_the_server(self):
        acts = [("dim", "Dim"), ("next", "Next song")]
        tools = setup_agent.tool_bodies(acts)
        self.assertEqual(set(tools), {"apartment", "ask_bamware"})   # the names talk.html registers handlers for
        self.assertEqual(tools["apartment"]["tool_config"]["parameters"]["properties"]["action"]["enum"], ["dim", "next"])
        body = setup_agent.agent_body(["t1", "t2"])
        cfg = body["conversation_config"]
        self.assertEqual(cfg["conversation"]["max_duration_seconds"], voice.MAX_SESSION_SECONDS)
        self.assertTrue(body["platform_settings"]["auth"]["enable_auth"])
        for var in ("{{now}}", "{{minutes_left}}"): self.assertIn(var, cfg["agent"]["prompt"]["prompt"])
        self.assertIn("BACKGROUND RESULT", cfg["agent"]["prompt"]["prompt"])

    def test_talk_page_registers_both_tools(self):
        page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "talk.html")).read()
        for name in ("apartment:", "ask_bamware:", "BACKGROUND RESULT", "ElevenLabsClient.Conversation.startSession"):
            self.assertIn(name, page)

    def test_env_file_is_private(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "e.env")
            with open(path, "w") as f: f.write("ELEVENLABS_API_KEY=abc\n")
            setup_agent.write_env_value(path, "ELEVENLABS_AGENT_ID", "agent9")
            self.assertEqual(setup_agent.read_env(path), {"ELEVENLABS_API_KEY": "abc", "ELEVENLABS_AGENT_ID": "agent9"})
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
