"""Unit tests for core repo-agent logic (runs with stdlib unittest or pytest)."""
import os, sys, tempfile, types, unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("GH_PAT", "dummy-token-for-unit-tests")


def _install_adk_stubs():
    """Allow importing brain/agent locally when google-adk is not installed."""
    if "google.adk.agents" in sys.modules:
        return
    try:
        import google.adk.agents  # noqa: F401
        return
    except ImportError:
        pass
    google = sys.modules.setdefault("google", types.ModuleType("google"))
    adk = types.ModuleType("google.adk")
    agents = types.ModuleType("google.adk.agents")
    runners = types.ModuleType("google.adk.runners")
    genai = types.ModuleType("google.genai")
    gtypes = types.ModuleType("google.genai.types")

    class FakeAgent:
        def __init__(self, name, model, instruction, generate_content_config=None):
            self.name = name
            self.model = model
            self.instruction = instruction
            self.generate_content_config = generate_content_config

    class FakeRunner:
        def __init__(self, *args, **kwargs):
            pass

    class FakeConfig:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    agents.Agent = FakeAgent
    runners.InMemoryRunner = FakeRunner
    gtypes.GenerateContentConfig = FakeConfig
    gtypes.Content = lambda **kw: kw
    gtypes.Part = lambda **kw: kw
    adk.agents = agents
    adk.runners = runners
    genai.types = gtypes
    google.adk = adk
    google.genai = genai
    sys.modules.update({
        "google.adk": adk,
        "google.adk.agents": agents,
        "google.adk.runners": runners,
        "google.genai": genai,
        "google.genai.types": gtypes,
    })


_install_adk_stubs()

import agent, banner3d, brain, features, linkedin, profile_writer  # noqa: E402


class AgentCoreTests(unittest.TestCase):
    def test_checks_handles_malformed_and_valid_package_json(self):
        cases = [
            ("", None),
            ("{invalid", None),
            ("[]", None),
            ('{"scripts": "bad"}', None),
            ('{"scripts": {"test": "echo \\"Error: no test specified\\" && exit 1"}}', None),
            ('{"scripts": {"build": "vite build"}}', ("node:24-slim", "(npm ci || npm install) && npm run build")),
        ]
        for content, expected in cases:
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "package.json").write_text(content)
                self.assertEqual(agent.checks(Path(d)), expected)

    def test_checks_detects_python_tests(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "test_sample.py").write_text("def test_ok(): assert True\n")
            result = agent.checks(Path(d))
            self.assertIsNotNone(result)
            self.assertEqual(result[0], "python:3.12-slim")

    def test_validate_blocks_traversal_and_protected_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "README.md").write_text("hello world " * 20)
            (root / ".env").write_text("FOO=bar")
            (root / "package.json").write_text("{}")

            with self.assertRaises(ValueError):
                agent.validate(root, [{"path": "../outside.md", "content": "x"}], {"README.md"})
            with self.assertRaises(ValueError):
                agent.validate(root, [{"path": ".env", "content": "FOO=baz"}], {".env"})
            with self.assertRaises(ValueError):
                agent.validate(root, [{"path": "package.json", "content": "{}"}], {"package.json"})
            with self.assertRaises(ValueError):
                agent.validate(root, [{"path": "README.md", "content": "too short"}], {"README.md"})

            with self.assertRaises(ValueError):
                agent.validate(root, [{"path": 123, "content": "x"}], {"README.md"})

            edits = agent.validate(root, [{"path": "notes.md", "content": "new file"}], {"README.md"})
            self.assertEqual(edits, [("notes.md", "new file")])

    def test_build_site_handles_missing_log_and_bad_homepage(self):
        orig_cwd, orig_me = os.getcwd(), dict(agent.ME)
        with tempfile.TemporaryDirectory() as d:
            try:
                Path(d, "portfolio.html").write_text(Path(ROOT, "portfolio.html").read_text(encoding="utf-8"))
                os.chdir(d)
                agent.ME.update({"login": "tester", "name": "Tester", "bio": "", "html_url": "https://github.com/tester"})
                top = [{"name": "proj", "html_url": "https://github.com/tester/proj", "description": None,
                        "language": "Python", "homepage": None, "topics": []}]
                out = agent.build_site(top, top)
                self.assertIn("Tester", out)
                self.assertIn('"demo": ""', out)
            finally:
                os.chdir(orig_cwd)
                agent.ME.clear()
                agent.ME.update(orig_me)

    def test_score_prefers_ai_stars_and_homepage(self):
        basic = {"name": "notes", "description": "", "topics": [], "language": "Text",
                 "stargazers_count": 0, "forks_count": 0, "homepage": "", "size": 50}
        strong = {"name": "ai-agent", "description": "Autonomous agent", "topics": ["llm"],
                  "language": "Python", "stargazers_count": 3, "forks_count": 1,
                  "homepage": "https://example.com", "size": 1500}
        self.assertGreater(agent.score(strong), agent.score(basic))

    def test_secret_regex_detects_synthetic_aiza_and_aq_keys(self):
        fake_aiza = "AIza" + "A" * 35
        fake_aq = "AQ." + "B" * 48
        self.assertTrue(agent.SECRET.search(fake_aiza))
        self.assertTrue(agent.SECRET.search(fake_aq))
        self.assertIsNone(agent.SECRET.search("ordinary variable name = hello_world"))


class BrainHelperTests(unittest.TestCase):
    def test_parse_models_deduplicates_and_preserves_order(self):
        self.assertEqual(
            brain.parse_models("gemini-3.8-flash", "gemini-3.8-flash, gemini-3.6-flash, , gemini-3-flash-preview"),
            ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3-flash-preview"],
        )

    def test_extract_json_handles_fences_and_prose(self):
        self.assertEqual(brain.extract_json('{"ok": true}'), {"ok": True})
        self.assertEqual(brain.extract_json('```json\n{"ok": true}\n```'), {"ok": True})
        self.assertEqual(brain.extract_json('Here is the result:\n{"ok": true}\nThanks!'), {"ok": True})

    def test_error_classifiers(self):
        class _ResourceExhaustedError(Exception):
            pass

        class ServerError(Exception):
            pass

        daily = _ResourceExhaustedError("429 RESOURCE_EXHAUSTED GenerateRequestsPerDayPerProjectPerModel")
        minute = _ResourceExhaustedError("429 RESOURCE_EXHAUSTED per minute limit")
        server = ServerError("503 UNAVAILABLE")
        bad_key = ValueError("401 UNAUTHENTICATED")

        self.assertTrue(brain.is_rate_limit(daily))
        self.assertTrue(brain.is_daily_quota(daily))
        self.assertTrue(brain.is_rate_limit(minute))
        self.assertFalse(brain.is_daily_quota(minute))
        self.assertTrue(brain.is_transient(server))
        self.assertFalse(brain.is_transient(bad_key))

    def test_ask_falls_back_on_timeout_without_slow_retry(self):
        orig_invoke, orig_pace = brain._invoke, brain._pace
        orig_models, orig_exhausted = brain.MODELS, set(brain.EXHAUSTED_MODELS)
        calls = []

        def fake_invoke(target, prompt):
            calls.append(target.model)
            if target.model == "m1":
                raise TimeoutError("timed out")
            return '{"ok": true}'

        try:
            brain.MODELS = ["m1", "m2"]
            brain.EXHAUSTED_MODELS.clear()
            brain._pace = lambda: None
            brain._invoke = fake_invoke
            res = brain.ask("hi")
            self.assertEqual(res, {"ok": True})
            self.assertEqual(calls, ["m1", "m2"])
        finally:
            brain._invoke, brain._pace = orig_invoke, orig_pace
            brain.MODELS = orig_models
            brain.EXHAUSTED_MODELS.clear()
            brain.EXHAUSTED_MODELS.update(orig_exhausted)

    def test_ask_raises_quota_exhausted_when_all_models_hit_daily_limit(self):
        class _ResourceExhaustedError(Exception):
            pass

        orig_invoke, orig_pace = brain._invoke, brain._pace
        orig_models, orig_exhausted = brain.MODELS, set(brain.EXHAUSTED_MODELS)

        def fake_invoke(target, prompt):
            raise _ResourceExhaustedError("429 RESOURCE_EXHAUSTED PerDay limit")

        try:
            brain.MODELS = ["m1", "m2"]
            brain.EXHAUSTED_MODELS.clear()
            brain._pace = lambda: None
            brain._invoke = fake_invoke
            with self.assertRaises(brain.QuotaExhaustedError):
                brain.ask("hi")
            self.assertEqual(brain.EXHAUSTED_MODELS, {"m1", "m2"})
        finally:
            brain._invoke, brain._pace = orig_invoke, orig_pace
            brain.MODELS = orig_models
            brain.EXHAUSTED_MODELS.clear()
            brain.EXHAUSTED_MODELS.update(orig_exhausted)

    def test_ask_retries_and_falls_back_on_bad_json(self):
        orig_invoke, orig_pace = brain._invoke, brain._pace
        orig_models, orig_exhausted = brain.MODELS, set(brain.EXHAUSTED_MODELS)
        responses = iter(["", "[]", '{"ok": true}'])
        calls = []

        def fake_invoke(target, prompt):
            calls.append(target.model)
            return next(responses)

        try:
            brain.MODELS = ["m1", "m2"]
            brain.EXHAUSTED_MODELS.clear()
            brain._pace = lambda: None
            brain._invoke = fake_invoke
            orig_sleep = brain.time.sleep
            brain.time.sleep = lambda _: None
            try:
                self.assertEqual(brain.ask("hi"), {"ok": True})
            finally:
                brain.time.sleep = orig_sleep
            self.assertEqual(calls, ["m1", "m1", "m2"])
        finally:
            brain._invoke, brain._pace = orig_invoke, orig_pace
            brain.MODELS = orig_models
            brain.EXHAUSTED_MODELS.clear()
            brain.EXHAUSTED_MODELS.update(orig_exhausted)


class BannerAndDashboardTests(unittest.TestCase):
    def test_banner3d_all_scenes_and_palettes_emit_valid_svg(self):
        for month in range(len(banner3d.SCENES) * len(banner3d.PALETTES)):
            svg = banner3d.render("Sid", "AI engineering", ["LABS", "Assist", "Devlovers"], month)
            root = ET.fromstring(svg)
            self.assertTrue(root.tag.endswith("svg"))

    def test_banner3d_scenes_accept_empty_projects(self):
        for scene in banner3d.SCENES:
            fragment = scene([], "#000", "#111", "#222", "#fff")
            self.assertIsInstance(fragment, str)

    def test_write_dashboard_sorts_scores_and_counts_leaks(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "health.json").write_text('{"low": 40, "high": 95}')
            (out / "low.md").write_text(
                "# low\n\nHealth: 40/100\n\n## Security\n"
                "- Possible key in `app.py`, line 3\n"
                "- Environment file committed: `.env`\n"
            )
            (out / "high.md").write_text("# high\n\nHealth: 95/100\n\n## Security\n- none found\n")
            (out / "README.md").write_text("ignore me\n## Security\n- Possible key in `fake`\n")
            stats = features.write_dashboard((out, {}))
            self.assertEqual(stats, {"scored": 2, "leaks": 2})
            summary = (out / "SUMMARY.md").read_text()
            self.assertLess(summary.index("`high`"), summary.index("`low`"))
            self.assertNotIn("README.md", summary)

    def test_write_dashboard_handles_corrupt_health_json(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "health.json").write_text("{corrupt")
            self.assertEqual(features.write_dashboard((out, {})), {"scored": 0, "leaks": 0})
            self.assertTrue((out / "SUMMARY.md").is_file())

    def test_clamp_health_and_linkedin_kit_defaults(self):
        self.assertEqual(features._clamp_health(150), 100)
        self.assertEqual(features._clamp_health(-5), 0)
        self.assertEqual(features._clamp_health("bad"), 0)
        body = linkedin.kit_body({"projects": [{"name": "LABS"}, "bad"]})
        self.assertIn("**LABS**", body)
        self.assertIn("No `LINKEDIN_TOKEN`", linkedin.publish(agent.CORE, "hello") if not os.getenv("LINKEDIN_TOKEN") else "No `LINKEDIN_TOKEN`")


if __name__ == "__main__":
    unittest.main()
