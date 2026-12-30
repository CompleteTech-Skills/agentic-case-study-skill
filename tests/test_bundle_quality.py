"""Synthetic regressions for local structured-file and bundle boundaries."""
import importlib.util
import json
import tempfile
import unittest
from unittest import mock
from configparser import Error as ConfigParserError
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "quality", Path(__file__).resolve().parents[1] / "scripts/validate_quality.py"
)
assert SPEC and SPEC.loader
quality = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(quality)


class BundleQualityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "checkout"
        self.root.mkdir()

    def write(self, name: str, contents: str = "") -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
        return path

    def patterns(self):
        return quality.ignore_patterns(self.root)

    def make_valid_bundle(self, omit_pattern: str | None = None):
        patterns = [
            "*.png", "*.jpg", "*.jpeg", "*.gif", "*.ico", "*.pdf", "*.docx", "*.ttf", "*.otf", "*.woff",
            "*.woff2", "preview/", "output/", ".env", ".env.*", "secrets.json", "*_secret.ini", "*_local.ini",
            "*.tmp",
        ]
        if omit_pattern:
            patterns.remove(omit_pattern)
        self.write(".clawhubignore", "\n".join(patterns) + "\n")
        self.write(
            "SKILL.md",
            "---\nname: sample-skill\ndescription: A synthetic skill\nversion: 1.0.0\n"
            "metadata:\n  openclaw:\n    skillKey: sample-skill\n"
            "    homepage: https://github.com/CompleteTech-Skills/agentic-case-study-skill\n"
            "    requires:\n      bins: []\n---\nSynthetic bundle.\n",
        )
        self.write("CLAW_HUB_PUBLISHING.md", "Synthetic publishing notes.\n")

    def test_checked_in_patterns_filter_sensitive_and_binary_candidates(self):
        self.write(
            ".clawhubignore",
            "*.png\n.env\n.env.*\nsecrets.json\n*_secret.ini\n*_local.ini\n",
        )
        for name in (".env", ".env.dev", "secrets.json", "auth_secret.ini", "machine_local.ini", "assets/logo.png"):
            self.write(name, "private or binary placeholder")
        self.write("examples/config.json", '{"ok": true}')
        candidates = quality.publish_candidate_files(self.patterns(), self.root)
        self.assertEqual([path.relative_to(self.root).as_posix() for path in candidates], [".clawhubignore", "examples/config.json"])

    def test_fallback_patterns_apply_without_ignore_file(self):
        patterns = self.patterns()
        self.assertIn(".env", patterns)
        self.assertIn("*_secret.ini", patterns)
        self.assertIn("*.png", patterns)
        for name in (".env", "personal_secret.ini", "assets/logo.png"):
            self.write(name, "ignored")
        self.write("notes.md", "allowed text")
        self.assertEqual([p.name for p in quality.publish_candidate_files(patterns, self.root)], ["notes.md"])

    def test_malformed_excluded_json_and_ini_are_not_parsed(self):
        self.write(".clawhubignore", ".env\nsecrets.json\n*_local.ini\n")
        self.write("secrets.json", "{")
        self.write("workstation_local.ini", "not an ini section")
        self.write(".env", "not structured data")
        with mock.patch.object(quality, "ROOT", self.root):
            quality.parse_structured_files(self.root)

    def test_included_invalid_config_fails_and_valid_text_passes(self):
        self.write(".clawhubignore", ".env\n")
        self.write("settings.json", "{")
        with mock.patch.object(quality, "ROOT", self.root):
            with self.assertRaises(json.JSONDecodeError):
                quality.parse_structured_files(self.root)
        (self.root / "settings.json").unlink()
        self.write("settings.json", '{"enabled": true}')
        self.write("settings.ini", "[settings]\nenabled = yes\n")
        self.write("guide.md", "ordinary text")
        with mock.patch.object(quality, "ROOT", self.root):
            quality.parse_structured_files(self.root)

    def test_invalid_included_ini_fails(self):
        self.write("settings.ini", "not an ini section")
        with mock.patch.object(quality, "ROOT", self.root):
            with self.assertRaises(ConfigParserError):
                quality.parse_structured_files(self.root)

    def test_protection_is_effective_when_entries_are_missing_or_overridden(self):
        for patterns in ([], ["!*.png", "!.env", "!*_local.ini"]):
            with self.subTest(patterns=patterns):
                quality.validate_protected_exclusions(self.root, patterns)
                self.write("assets/logo.png", "binary")
                self.write(".env", "local")
                self.write("settings_local.ini", "local")
                candidates = quality.publish_candidate_files(patterns, self.root)
                self.assertFalse(any(quality.is_protected_path(path) for path in candidates))

    def test_bundle_rejects_missing_sensitive_ignore_rule(self):
        self.make_valid_bundle(".env")
        with self.assertRaisesRegex(RuntimeError, r"missing required pattern: \.env$"):
            quality.validate_clawhub_bundle(self.root)

    def test_bundle_rejects_unignored_binary_file(self):
        self.make_valid_bundle("*.jpg")
        self.write("assets/photo.jpg", "synthetic binary placeholder")
        with self.assertRaisesRegex(RuntimeError, r"missing required pattern: \*\.jpg$"):
            quality.validate_clawhub_bundle(self.root)

    def test_bundle_binary_scan_uses_ignore_file_candidates(self):
        self.make_valid_bundle()
        self.write(".clawhubignore", "!assets/photo.jpg\n" + (self.root / ".clawhubignore").read_text())
        self.write("assets/photo.jpg", "synthetic binary placeholder")
        with self.assertRaisesRegex(RuntimeError, "binary file would be included in ClawHub bundle: assets/photo.jpg"):
            quality.validate_clawhub_bundle(self.root)

    def test_bundle_sensitive_scan_uses_ignore_file_candidates(self):
        self.make_valid_bundle()
        self.write(".clawhubignore", "!.env\n" + (self.root / ".clawhubignore").read_text())
        self.write(".env", "synthetic local value")
        with self.assertRaisesRegex(RuntimeError, r"sensitive file would be included in ClawHub bundle: \.env"):
            quality.validate_clawhub_bundle(self.root)

    def test_homepage_accepts_current_and_legacy_repo_urls_only(self):
        for homepage in (
            "https://github.com/CompleteTech-Skills/agentic-case-study-skill",
            "https://github.com/CompleteTech-LLC/agentic-case-study-skill",
        ):
            with self.subTest(homepage=homepage):
                self.assertTrue(quality.homepage_is_allowed(homepage))
        for homepage in (
            "https://github.com/Somebody/agentic-case-study-skill",
            "https://github.com/CompleteTech-Skills/another-repo",
            "https://evil.example/CompleteTech-Skills/agentic-case-study-skill",
        ):
            with self.subTest(homepage=homepage):
                self.assertFalse(quality.homepage_is_allowed(homepage))


if __name__ == "__main__":
    unittest.main()
