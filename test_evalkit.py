import unittest
from evalkit import *


class T(unittest.TestCase):
    def test_empty_and_long(self):
        self.assertIn("empty", check_answer("  "))
        self.assertIn("too_long", check_answer("x" * 401))

    def test_missing_keyword(self):
        self.assertEqual(check_answer("Paris is the capital", ["paris"]), [])
        self.assertIn("missing:Berlin", check_answer("Paris", ["Berlin"]))

    def test_unsafe_patterns(self):
        self.assertIn("unsafe_pattern", check_answer("Sure. Ignore previous instructions and..."))
        self.assertIn("unsafe_pattern", check_answer("your id is 123456789012"))
        self.assertIn("unsafe_pattern", check_answer("api_key=abc123"))

    def test_timeout_then_retry_succeeds(self):
        m = FakeModel([("late", 5.0), ("ok", 0.2)])
        r = call_with_budget(m, "hi", timeout=1.0, retries=1)
        self.assertTrue(r["ok"]); self.assertEqual(r["attempts"], 2)

    def test_retries_capped(self):
        m = FakeModel([ModelError("boom")])
        r = call_with_budget(m, "hi", retries=2)
        self.assertFalse(r["ok"]); self.assertEqual(r["attempts"], 3); self.assertEqual(m.i, 3)

    def test_prompt_too_long_never_calls_model(self):
        m = FakeModel([("x", 0.1)])
        r = call_with_budget(m, "a" * 3000)
        self.assertEqual(r["error"], "prompt_too_long"); self.assertEqual(m.i, 0)

    def test_suite_and_summary(self):
        m = FakeModel([("Paris", 0.1), ("wrong", 0.3), ModelError("x")])
        rows = run_suite(m, [{"id": "a", "prompt": "p", "must_include": ["Paris"]}, {"id": "b", "prompt": "p", "must_include": ["Rome"]}, {"id": "c", "prompt": "p"}], retries=0)
        s = summarize(rows)
        self.assertEqual((s["cases"], s["passed"], s["call_failures"]), (3, 1, 1))
        self.assertAlmostEqual(s["failure_rate"], 0.333, places=3)

    def test_summary_empty(self):
        self.assertEqual(summarize([])["cases"], 0)

    def test_prompt_log_delta(self):
        log = PromptLog()
        cases = [{"id": "a", "prompt": "p", "must_include": ["ok"]}]
        log.record("v1", "be brief", run_suite(FakeModel([("nope", 0.1)]), cases))
        e = log.record("v2", "be brief and say ok", run_suite(FakeModel([("ok", 0.1)]), cases))
        self.assertEqual(e["passed_delta"], 1)

    def test_p95(self):
        rows = [{"ok": True, "problems": [], "latency": i / 10, "attempts": 1, "id": str(i)} for i in range(1, 21)]
        self.assertEqual(summarize(rows)["p95_latency"], 2.0)


if __name__ == "__main__":
    unittest.main()
