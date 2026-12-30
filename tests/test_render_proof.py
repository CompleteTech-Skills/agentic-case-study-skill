"""Offline unit tests for scripts/render_proof.py using synthetic fixtures."""

from __future__ import annotations

import builtins
import contextlib
import importlib.util
import io
import json
import re
import shutil
import sys
import tempfile
import types
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("render_proof", REPO_ROOT / "scripts" / "render_proof.py")
assert SPEC and SPEC.loader
render_proof = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(render_proof)


def run_main(argv: list[str]) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with (
        patch.object(sys, "argv", ["render_proof.py", *argv]),
        contextlib.redirect_stdout(stdout),
        contextlib.redirect_stderr(stderr),
    ):
        code = render_proof.main()
    return code, stdout.getvalue(), stderr.getvalue()


def catalog_headings(catalog_path: Path) -> list[str]:
    text = catalog_path.read_text(encoding="utf-8")
    return re.findall(r"^### ([^\n]+)$", text, flags=re.MULTILINE)


class CatalogAndIndexTests(unittest.TestCase):
    def test_catalog_headings_match_index_ids_uniquely_and_completely(self) -> None:
        templates = render_proof.load_index()
        index_ids = [item["id"] for item in templates]
        headings = catalog_headings(render_proof.CATALOG_MD)

        self.assertTrue(templates)
        self.assertEqual(len(index_ids), len(set(index_ids)), "duplicate IDs in template-index.json")
        self.assertEqual(len(headings), len(set(headings)), "duplicate headings in proof-catalog.md")
        self.assertEqual(set(headings), set(index_ids))
        for item in templates:
            with self.subTest(template_id=item.get("id")):
                for field in ("id", "stage", "type"):
                    self.assertIsInstance(item.get(field), str)
                    self.assertTrue(item[field].strip())

    def test_render_every_template_markdown_only_stays_within_own_section(self) -> None:
        templates = render_proof.load_index()
        all_ids = [item["id"] for item in templates]

        for item in templates:
            template_id = item["id"]
            with self.subTest(template_id=template_id):
                code, stdout, stderr = run_main(["--template", template_id, "--no-pdf"])
                expected = render_proof.extract_template(template_id)

                self.assertEqual(code, 0)
                self.assertEqual(stderr, "")
                self.assertEqual(stdout, expected + "\n")
                self.assertTrue(stdout.startswith("Artifact Type: "))
                self.assertNotIn("\n### ", stdout)
                self.assertFalse(stdout.startswith("### "))
                for other_id in all_ids:
                    if other_id != template_id:
                        self.assertNotIn(f"### {other_id}", stdout)

    def test_extract_template_missing_raises_key_error(self) -> None:
        with self.assertRaises(KeyError):
            render_proof.extract_template("missing-template-id")


class ListingAndFilteringTests(unittest.TestCase):
    def setUp(self) -> None:
        self.templates = render_proof.load_index()

    def test_list_is_deterministic_and_matches_index(self) -> None:
        code1, out1, err1 = run_main(["--list"])
        code2, out2, err2 = run_main(["--list"])
        expected_lines = [f"{item['id']}\t{item['stage']}\t{item['type']}" for item in self.templates]

        self.assertEqual((code1, err1), (0, ""))
        self.assertEqual((code2, err2), (0, ""))
        self.assertEqual(out1, out2)
        self.assertEqual(out1.splitlines(), expected_lines)

    def test_list_filters_by_stage(self) -> None:
        code, out, err = run_main(["--list", "--stage", "approval"])
        expected = [
            f"{item['id']}\t{item['stage']}\t{item['type']}"
            for item in self.templates
            if item["stage"] == "approval"
        ]
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(expected)
        self.assertEqual(out.splitlines(), expected)

    def test_list_filters_by_type(self) -> None:
        code, out, err = run_main(["--list", "--type", "case_study"])
        expected = [
            f"{item['id']}\t{item['stage']}\t{item['type']}"
            for item in self.templates
            if item["type"] == "case_study"
        ]
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(expected)
        self.assertEqual(out.splitlines(), expected)

    def test_list_filters_by_stage_and_type_combined(self) -> None:
        code, out, err = run_main(["--list", "--stage", "sales", "--type", "snippet"])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(), ["micro-proof-snippet\tsales\tsnippet"])

    def test_list_empty_matches(self) -> None:
        for argv in (
            ["--list", "--stage", "no-such-stage"],
            ["--list", "--type", "no-such-type"],
            ["--list", "--stage", "intake", "--type", "case_study"],
        ):
            with self.subTest(argv=argv):
                code, out, err = run_main(argv)
                self.assertEqual(code, 0)
                self.assertEqual(out, "")
                self.assertEqual(err, "")


class CliValidationAndVarsTests(unittest.TestCase):
    def test_missing_list_and_template_exits_with_usage_error(self) -> None:
        stderr = io.StringIO()
        with (
            patch.object(sys, "argv", ["render_proof.py"]),
            contextlib.redirect_stderr(stderr),
            self.assertRaises(SystemExit) as ctx,
        ):
            render_proof.main()
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("--list", stderr.getvalue())
        self.assertIn("--template", stderr.getvalue())

    def test_unknown_template_returns_code_2(self) -> None:
        code, out, err = run_main(["--template", "does-not-exist", "--no-pdf"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Unknown template: does-not-exist", err)

    def test_parse_vars_invalid_syntax(self) -> None:
        for raw in ("missing-equals", "=empty-key", "   =whitespace-key"):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    render_proof.parse_vars([raw])

    def test_parse_vars_preserves_equals_in_value(self) -> None:
        parsed = render_proof.parse_vars([
            "expression=a=b=c",
            " url =https://example.test/?a=1&b=2",
        ])
        self.assertEqual(
            parsed,
            {
                "expression": "a=b=c",
                "url": "https://example.test/?a=1&b=2",
            },
        )

    def test_values_with_equals_and_unknown_placeholders_preserved(self) -> None:
        code, out, err = run_main([
            "--template", "anonymized-case-study",
            "--var", "workflow=support=triage",
            "--var", "before_state=queue=manual",
            "--no-pdf",
        ])
        self.assertEqual((code, err), (0, ""))
        self.assertIn("support=triage", out)
        self.assertIn("queue=manual", out)
        self.assertIn("{industry}", out)
        self.assertIn("{measured_outcomes}", out)
        self.assertIn("{qualitative_observations}", out)


class ReadmeExampleTests(unittest.TestCase):
    def test_readme_anonymized_example_keeps_measured_and_qualitative_distinct(self) -> None:
        code, out, err = run_main([
            "--template", "anonymized-case-study",
            "--var", "workflow=support triage",
            "--var", "before_state=manual queue review",
            "--no-pdf",
        ])
        self.assertEqual((code, err), (0, ""))
        self.assertIn("An anonymized {industry} organization.", out)
        self.assertIn("bounded agentic workflow for support triage", out)
        self.assertIn("Challenge:\nmanual queue review", out)
        self.assertIn("Outcome:\n{measured_outcomes}\n{qualitative_observations}", out)

        measured = "Measured: 92.0% routing accuracy on 50 synthetic tickets."
        qualitative = "Qualitative: Reviewers reported clearer escalation context."
        code2, out2, err2 = run_main([
            "--template", "anonymized-case-study",
            "--var", "industry=distribution",
            "--var", "workflow=support triage",
            "--var", "before_state=manual queue review",
            "--var", f"measured_outcomes={measured}",
            "--var", f"qualitative_observations={qualitative}",
            "--no-pdf",
        ])
        self.assertEqual((code2, err2), (0, ""))
        self.assertNotIn("{", out2)
        self.assertNotIn("}", out2)
        outcome_section = out2.split("Outcome:\n", 1)[1].split("\n\nConfidentiality note:", 1)[0]
        self.assertEqual(outcome_section.splitlines(), [measured, qualitative])


class IsolatedPdfDispatchTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "repo"
        shutil.copytree(REPO_ROOT / "references", self.root / "references")
        (self.root / "assets").mkdir(parents=True)
        self.default_logo = self.root / "assets" / "logo.png"
        self.default_logo.write_bytes(b"synthetic-logo")

        self.orig_sys_path = list(sys.path)
        self.addCleanup(self._restore_sys_path)

        self.patchers = [
            patch.object(render_proof, "ROOT", self.root),
            patch.object(render_proof, "CATALOG_MD", self.root / "references" / "proof-catalog.md"),
            patch.object(render_proof, "INDEX_JSON", self.root / "references" / "template-index.json"),
        ]
        for patcher in self.patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def _restore_sys_path(self) -> None:
        sys.path[:] = self.orig_sys_path

    def _install_recording_pdf_module(self) -> tuple[list[tuple[str, dict, Path]], list[tuple[Path, Path]]]:
        build_calls: list[tuple[str, dict, Path]] = []
        montage_calls: list[tuple[Path, Path]] = []

        fake_module = types.ModuleType("render_pdf")

        def build_pdf(rendered: str, cfg: dict, out_pdf: Path) -> None:
            build_calls.append((rendered, cfg, out_pdf))

        def montage(out_pdf: Path, png_path: Path) -> None:
            montage_calls.append((out_pdf, png_path))

        fake_module.build_pdf = build_pdf  # type: ignore[attr-defined]
        fake_module.montage = montage  # type: ignore[attr-defined]

        patcher = patch.dict(sys.modules, {"render_pdf": fake_module})
        patcher.start()
        self.addCleanup(patcher.stop)
        return build_calls, montage_calls

    def test_markdown_only_needs_no_pdf_imports_or_artifact_writes(self) -> None:
        real_import = builtins.__import__
        blocked = {"render_pdf", "reportlab", "pypdfium2", "PIL"}

        def guarded_import(name: str, *args: object, **kwargs: object):
            top = name.split(".", 1)[0]
            if top in blocked:
                raise AssertionError(f"unexpected PDF import in --no-pdf mode: {name}")
            return real_import(name, *args, **kwargs)

        out_pdf = self.root / "custom" / "ignored.pdf"
        md_out = self.root / "custom" / "ignored.md"
        png_out = self.root / "custom" / "ignored.png"

        before = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*"))
        with (
            patch.object(builtins, "__import__", side_effect=guarded_import),
            patch.dict(sys.modules, {"render_pdf": None}),
        ):
            code, out, err = run_main([
                "--template", "anonymized-case-study",
                "--var", "workflow=triage",
                "--out", str(out_pdf),
                "--markdown-out", str(md_out),
                "--png", str(png_out),
                "--no-pdf",
            ])
        after = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*"))

        self.assertEqual((code, err), (0, ""))
        self.assertIn("bounded agentic workflow for triage", out)
        self.assertEqual(before, after)
        self.assertFalse((self.root / "output").exists())
        self.assertFalse(out_pdf.exists())
        self.assertFalse(md_out.exists())
        self.assertFalse(png_out.exists())

    def test_pdf_default_destination_metadata_logo_and_defaults(self) -> None:
        build_calls, montage_calls = self._install_recording_pdf_module()

        code, out, err = run_main([
            "--template", "anonymized-case-study",
            "--var", "workflow=support triage",
        ])

        expected_pdf = self.root / "output" / "anonymized-case-study.pdf"
        self.assertEqual(code, 0)
        self.assertIn(f"PDF: {expected_pdf}", err)
        self.assertEqual(len(build_calls), 1)
        self.assertEqual(montage_calls, [])

        rendered, cfg, out_pdf = build_calls[0]
        self.assertEqual(out, rendered + "\n")
        self.assertEqual(out_pdf, expected_pdf)
        self.assertTrue(expected_pdf.parent.is_dir())
        self.assertEqual(cfg["logo"], self.default_logo)
        self.assertEqual(cfg["title"], "Anonymized Case Study")
        self.assertEqual(cfg["eyebrow"], "CompleteTech LLC")
        self.assertEqual(cfg["doc_type"], "CASE STUDY")
        self.assertEqual(cfg["subtitle"], "")
        self.assertEqual(cfg["meta"], [("REFERENCE", "ANONYMIZED-CASE-STUDY"), ("DATE", date.today().isoformat())])
        self.assertEqual(cfg["doc_id"], "ANONYMIZED-CASE-STUDY")
        self.assertEqual(cfg["watermark"], "DEMO DRAFT")
        self.assertEqual(cfg["footer"], "CompleteTech LLC - demonstration artifact")
        self.assertTrue(cfg["cover"])

    def test_pdf_explicit_destination_sidecar_meta_logo_watermark_cover_and_png(self) -> None:
        build_calls, montage_calls = self._install_recording_pdf_module()
        custom_logo = self.root / "brand" / "custom-logo.png"
        custom_logo.parent.mkdir(parents=True)
        custom_logo.write_bytes(b"custom-logo")

        out_pdf = self.root / "artifacts" / "custom.pdf"
        md_sidecar = self.root / "artifacts" / "custom.md"
        png_out = self.root / "artifacts" / "preview.png"

        code, out, err = run_main([
            "--template", "anonymized-case-study",
            "--var", "workflow=invoice review",
            "--out", str(out_pdf),
            "--markdown-out", str(md_sidecar),
            "--png", str(png_out),
            "--logo", str(custom_logo),
            "--title", "Synthetic Proof",
            "--doc-type", "INTERNAL DRAFT",
            "--subtitle", "Prepared for Synthetic Client",
            "--meta", "CASE=SYN-042",
            "--meta", "DATE=2026-12-30",
            "--meta", "ignored-without-equals",
            "--watermark", "",
            "--footer", "Synthetic footer",
            "--no-cover",
        ])

        self.assertEqual(code, 0)
        self.assertIn(f"PDF: {out_pdf}", err)
        self.assertEqual(len(build_calls), 1)
        self.assertEqual(montage_calls, [(out_pdf, png_out)])

        rendered, cfg, called_pdf = build_calls[0]
        self.assertEqual(called_pdf, out_pdf)
        self.assertEqual(out, rendered + "\n")
        self.assertTrue(md_sidecar.is_file())
        self.assertEqual(md_sidecar.read_text(encoding="utf-8"), rendered)
        self.assertEqual(cfg["logo"], custom_logo)
        self.assertEqual(cfg["title"], "Synthetic Proof")
        self.assertEqual(cfg["doc_type"], "INTERNAL DRAFT")
        self.assertEqual(cfg["subtitle"], "Prepared for Synthetic Client")
        self.assertEqual(cfg["meta"], [("CASE", "SYN-042"), ("DATE", "2026-12-30")])
        self.assertEqual(cfg["doc_id"], "SYN-042")
        self.assertEqual(cfg["watermark"], "")
        self.assertEqual(cfg["footer"], "Synthetic footer")
        self.assertFalse(cfg["cover"])

    def test_pdf_missing_logo_sets_none(self) -> None:
        build_calls, _ = self._install_recording_pdf_module()
        missing_logo = self.root / "brand" / "missing.png"

        code, _, _ = run_main([
            "--template", "anonymized-case-study",
            "--logo", str(missing_logo),
        ])
        self.assertEqual(code, 0)
        self.assertIsNone(build_calls[0][1]["logo"])

        self.default_logo.unlink()
        code2, _, _ = run_main(["--template", "anonymized-case-study"])
        self.assertEqual(code2, 0)
        self.assertIsNone(build_calls[1][1]["logo"])

    def test_pdf_import_error_skips_gracefully_without_writes(self) -> None:
        with patch.dict(sys.modules, {"render_pdf": None}):
            code, out, err = run_main(["--template", "anonymized-case-study"])

        self.assertEqual(code, 0)
        self.assertIn("[skip PDF]", err)
        self.assertIn("Artifact Type: Anonymized Case Study", out)
        self.assertFalse((self.root / "output").exists())

    def test_index_json_matches_expected_schema_in_isolated_root(self) -> None:
        raw = json.loads((self.root / "references" / "template-index.json").read_text(encoding="utf-8"))
        self.assertIn("templates", raw)
        self.assertEqual(len(raw["templates"]), len(render_proof.load_index()))


if __name__ == "__main__":
    unittest.main()
