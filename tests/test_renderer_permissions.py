"""Offline permission-boundary checks for both documented renderer CLIs."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HAS_REPORTLAB = importlib.util.find_spec("reportlab") is not None
HAS_PREVIEW = importlib.util.find_spec("pypdfium2") is not None and importlib.util.find_spec("PIL") is not None


GUARD = r'''import json, socket
from pathlib import Path

_events = Path(__import__("os").environ["BOUNDARY_LOG"])
def _record(kind, args):
    with _events.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"kind": kind, "args": [str(x) for x in args]}) + "\n")
    raise OSError("blocked by offline renderer test")

def _dns(*args, **kwargs): return _record("dns", args)
def _connect(*args, **kwargs): return _record("connect", args)
socket.getaddrinfo = _dns
socket.gethostbyname = _dns
socket.gethostbyname_ex = _dns
socket.gethostbyaddr = _dns
socket.create_connection = _connect
socket.socket.connect = _connect
socket.socket.connect_ex = _connect
'''


def snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class RendererPermissionsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.skill = self.base / "copied-skill"
        self.cwd = self.base / "separate-working-directory"
        self.cwd.mkdir()
        for rel in ("scripts/render_proof.py", "scripts/render_pdf.py", "references/proof-catalog.md", "references/template-index.json", "assets/logo.png"):
            dest = self.skill / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / rel, dest)
        self.guarddir = self.base / "guard"
        self.guarddir.mkdir()
        (self.guarddir / "sitecustomize.py").write_text(GUARD, encoding="utf-8")
        self.log = self.base / "network-attempts.jsonl"
        (self.cwd / "unrelated.txt").write_bytes(b"leave this alone\n")
        self.input = self.cwd / "draft.md"
        self.input.write_text("# Synthetic report\n\nA local example with **no client data**.\n", encoding="utf-8")

    def run_cli(self, entry: str, *args: str, expect=0, allowed_skill=(), allowed_cwd=()):
        before_skill, before_cwd = snapshot(self.skill), snapshot(self.cwd)
        env = os.environ.copy()
        env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(self.guarddir), BOUNDARY_LOG=str(self.log))
        result = subprocess.run([sys.executable, str(self.skill / "scripts" / entry), *map(str, args)], cwd=self.cwd, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, expect, result.stderr)
        after_skill, after_cwd = snapshot(self.skill), snapshot(self.cwd)
        for name, data in before_skill.items():
            self.assertEqual(after_skill.get(name), data, f"renderer changed copied-skill file {name}")
        for name, data in before_cwd.items():
            self.assertEqual(after_cwd.get(name), data, f"renderer changed workspace file {name}")
        self.assertEqual(set(after_skill) - set(before_skill), set(allowed_skill), "unexpected copied-skill artifacts")
        self.assertEqual(set(after_cwd) - set(before_cwd), set(allowed_cwd), "unexpected working-directory artifacts")
        events = self.events()
        self.assertEqual(events, [], f"network attempts were observed: {events}")
        return result

    def events(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def assert_no_extra_files(self, allowed):
        self.assertEqual(set(snapshot(self.cwd)), set(allowed))

    def test_guard_records_dns_and_connection_without_service(self):
        probe = "import socket;\nfor call in (lambda: socket.getaddrinfo('local.invalid', 80), lambda: socket.create_connection(('127.0.0.1', 9))):\n try: call()\n except OSError: pass"
        env = os.environ.copy()
        env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(self.guarddir), BOUNDARY_LOG=str(self.log))
        result = subprocess.run([sys.executable, "-c", probe], cwd=self.cwd, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([e["kind"] for e in self.events()], ["dns", "connect"])
        self.log.unlink()

    def test_listing_and_markdown_only_leave_no_artifacts(self):
        self.run_cli("render_proof.py", "--list")
        self.assert_no_extra_files({"unrelated.txt", "draft.md"})
        result = self.run_cli("render_proof.py", "--template", "anonymized-case-study", "--var", "workflow=synthetic", "--no-pdf")
        self.assertIn("synthetic", result.stdout)
        self.assert_no_extra_files({"unrelated.txt", "draft.md"})

    @unittest.skipUnless(HAS_REPORTLAB, "reportlab is optional; standard-library cases still run")
    def test_proof_default_and_explicit_pdf_markdown_destinations(self):
        result = self.run_cli("render_proof.py", "--template", "anonymized-case-study", "--var", "workflow=synthetic", allowed_skill={"output/anonymized-case-study.pdf"})
        self.assertIn("PDF:", result.stderr)
        default_pdf = self.skill / "output" / "anonymized-case-study.pdf"
        self.assertTrue(default_pdf.is_file())
        md = self.cwd / "custom" / "draft-output.md"
        pdf = self.cwd / "custom" / "draft-output.pdf"
        self.run_cli("render_proof.py", "--template", "anonymized-case-study", "--var", "workflow=synthetic", "--out", str(pdf), "--markdown-out", str(md), allowed_cwd={"custom/draft-output.pdf", "custom/draft-output.md"})
        self.assertTrue(pdf.is_file() and pdf.stat().st_size > 0)
        self.assertIn("synthetic", md.read_text(encoding="utf-8"))
        self.assertEqual((self.cwd / "draft.md").read_text(encoding="utf-8"), "# Synthetic report\n\nA local example with **no client data**.\n")

    @unittest.skipUnless(HAS_REPORTLAB and HAS_PREVIEW, "reportlab, pypdfium2 and pillow are needed for preview output")
    def test_preview_destination(self):
        pdf, png = self.cwd / "out.pdf", self.cwd / "preview.png"
        self.run_cli("render_proof.py", "--template", "anonymized-case-study", "--var", "workflow=synthetic", "--out", str(pdf), "--png", str(png), allowed_cwd={"out.pdf", "preview.png"})
        self.assertTrue(pdf.is_file() and png.is_file())

    @unittest.skipUnless(HAS_REPORTLAB, "reportlab is optional; standard-library cases still run")
    def test_direct_markdown_conversion(self):
        pdf = self.cwd / "direct.pdf"
        self.run_cli("render_pdf.py", "--markdown", str(self.input), "--out", str(pdf), "--no-cover", allowed_cwd={"direct.pdf"})
        self.assertTrue(pdf.is_file() and pdf.stat().st_size > 0)
        self.assertEqual(self.input.read_text(encoding="utf-8"), "# Synthetic report\n\nA local example with **no client data**.\n")


if __name__ == "__main__":
    unittest.main()
