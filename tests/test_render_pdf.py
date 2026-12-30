"""Synthetic tests for scripts/render_pdf.py and its documented Markdown subset."""
from __future__ import annotations

import ast
import base64
import importlib.util
import math
import re
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "render_pdf.py"

try:
    import reportlab  # noqa: F401
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import LETTER
    from reportlab.pdfgen import canvas as pdf_canvas
    from reportlab.platypus import ListFlowable, PageBreak, Paragraph, Spacer, Table

    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

HAS_PYPDFIUM2 = importlib.util.find_spec("pypdfium2") is not None
HAS_PIL = importlib.util.find_spec("PIL") is not None


def _load_render_pdf():
    spec = importlib.util.spec_from_file_location("render_pdf_under_test", SCRIPT_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _extract_pdf_streams_text(pdf_path: Path) -> str:
    """Decode raw, FlateDecode, and ASCII85Decode+FlateDecode PDF streams."""
    raw = pdf_path.read_bytes()
    chunks: list[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\n?endstream", raw, re.DOTALL):
        data = match.group(1)
        decoded = data
        if data.rstrip().endswith(b"~>"):
            try:
                decoded = base64.a85decode(data.strip(), adobe=True)
            except Exception:
                pass
        try:
            decoded = zlib.decompress(decoded)
        except zlib.error:
            pass
        chunks.append(decoded.decode("latin-1", errors="ignore"))
    return "\n".join(chunks)


def _extract_pdf_text_pdfium(pdf_path: Path) -> list[str]:
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(str(pdf_path))
    try:
        return [doc[i].get_textpage().get_text_range() for i in range(len(doc))]
    finally:
        doc.close()


def _make_colored_pdf(pdf_path: Path, page_colors: list[tuple[float, float, float]]) -> None:
    """Create a small multi-page PDF where each page is filled with a solid RGB color."""
    w, h = LETTER
    c = pdf_canvas.Canvas(str(pdf_path), pagesize=LETTER)
    for idx, (r, g, b) in enumerate(page_colors):
        if idx > 0:
            c.showPage()
        c.setFillColorRGB(r, g, b)
        c.rect(0, 0, w, h, stroke=0, fill=1)
    c.save()


def _pdf_info_bytes(pdf_path: Path) -> bytes:
    return pdf_path.read_bytes()


class RenderPdfUsageTests(unittest.TestCase):
    def test_docstring_names_scripts_render_pdf(self):
        source = SCRIPT_PATH.read_text(encoding="utf-8")
        self.assertIn("python scripts/render_pdf.py", source)
        self.assertNotIn("render_branded_pdf.py", source)


@unittest.skipUnless(HAS_REPORTLAB, "reportlab is required for renderer tests")
class MarkdownSubsetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rp = _load_render_pdf()
        cls.pal = cls.rp.palette()
        cls.styles = cls.rp.make_styles(cls.pal)
        cls.available = LETTER[0] - 1.44 * 72

    def test_inline_markup_bold_and_literal_special_chars(self):
        out = self.rp.inline_markup("A & B <tag> > **bold** and __strong__<br/>next")
        self.assertIn("A &amp; B &lt;tag&gt; &gt;", out)
        self.assertIn("<b>bold</b>", out)
        self.assertIn("<b>strong</b>", out)
        self.assertIn("<br/>next", out)
        self.assertNotIn("<tag>", out)

    def test_numbered_heading_markup(self):
        numbered = self.rp.numbered_heading_markup("2. Evaluation & Controls", self.pal)
        self.assertIn(">02</font>", numbered)
        self.assertIn("Evaluation &amp; Controls", numbered)

        plain = self.rp.numbered_heading_markup("Overview", self.pal)
        self.assertEqual(plain, "Overview")

    def test_table_parsing_skips_separator_and_computes_widths(self):
        lines = [
            "| Metric | Value |",
            "| :--- | ---: |",
            "| Latency | **< 2s** & steady |",
            "| Cost | $10 |",
        ]
        self.assertTrue(self.rp.is_table_sep([":---", "---:"]))
        self.assertFalse(self.rp.is_table_sep(["Metric", "Value"]))
        rows = self.rp.parse_table_rows(lines)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0], ["Metric", "Value"])
        self.assertEqual(rows[1], ["Latency", "**< 2s** & steady"])

        self.assertEqual(self.rp.col_widths([["a"]], 100), [100])
        self.assertEqual(self.rp.col_widths([["a", "b"]], 100), [34.0, 66.0])
        self.assertEqual(self.rp.col_widths([["a", "b", "c"]], 90), [30.0, 30.0, 30.0])

    def test_markdown_to_story_covers_documented_subset(self):
        md = (
            "# Title & Scope\n\n"
            "## 1. Summary\n\n"
            "### Subheading\n\n"
            "First line with trailing spaces  \n"
            "second line with **bold** and <literal> & symbols.\n\n"
            "- Bullet one\n"
            "- Bullet **two**\n\n"
            "| Step | Owner |\n"
            "| --- | --- |\n"
            "| Review | Operator |\n\n"
            "> Callout note with **emphasis** & <angle>.\n"
            "> Continued line.\n\n"
            "[PAGE_BREAK]\n\n"
            "After break paragraph.\n"
        )
        story = self.rp.markdown_to_story(md, self.styles, self.available, self.pal)

        titles = [f for f in story if isinstance(f, Paragraph) and f.style.name == "Title"]
        h2s = [f for f in story if isinstance(f, Paragraph) and f.style.name == "Heading2"]
        h3s = [f for f in story if isinstance(f, Paragraph) and f.style.name == "Heading3"]
        bodies = [f for f in story if isinstance(f, Paragraph) and f.style.name == "Body"]
        lists = [f for f in story if isinstance(f, ListFlowable)]
        tables = [f for f in story if isinstance(f, Table)]
        breaks = [f for f in story if isinstance(f, PageBreak)]
        spacers = [f for f in story if isinstance(f, Spacer)]

        self.assertEqual(len(titles), 1)
        self.assertEqual(len(h2s), 1)
        self.assertEqual(len(h3s), 1)
        self.assertEqual(len(bodies), 2)
        self.assertEqual(len(lists), 1)
        self.assertEqual(len(tables), 2)  # data table + callout box
        self.assertEqual(len(breaks), 1)
        self.assertGreaterEqual(len(spacers), 1)

        self.assertIn("Title &amp; Scope", titles[0].text)
        self.assertIn("01", h2s[0].text)
        self.assertIn("Summary", h2s[0].text)
        self.assertIn("trailing spaces<br/>second line", bodies[0].text)
        self.assertIn("<b>bold</b>", bodies[0].text)
        self.assertIn("&lt;literal&gt; &amp; symbols", bodies[0].text)
        self.assertEqual(bodies[1].text, "After break paragraph.")

        data_table, callout = tables
        self.assertEqual(len(data_table._cellvalues), 2)  # header + 1 body row (separator skipped)
        self.assertEqual(data_table._cellvalues[0][0].text, "Step")
        self.assertEqual(data_table._cellvalues[1][1].text, "Operator")
        self.assertEqual(data_table._colWidths, [self.available * 0.34, self.available * 0.66])
        self.assertEqual(len(callout._cellvalues), 1)
        self.assertIn("Callout note", callout._cellvalues[0][0].text)
        self.assertIn("<b>emphasis</b>", callout._cellvalues[0][0].text)
        self.assertIn("&lt;angle&gt;", callout._cellvalues[0][0].text)


@unittest.skipUnless(HAS_REPORTLAB, "reportlab is required for PDF build tests")
class PdfRenderingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rp = _load_render_pdf()

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.tmp = Path(self.tmpdir.name)
        self.sample_md = (
            "# Synthetic Case Study\n\n"
            "## 1. Context\n\n"
            "Workflow with **approved** facts & <safe> characters.\n\n"
            "- Item alpha\n"
            "- Item beta\n\n"
            "| Field | Detail |\n"
            "| --- | --- |\n"
            "| Status | Verified |\n\n"
            "> Client approval required before publishing.\n\n"
            "[PAGE_BREAK]\n\n"
            "## 2. Second Page\n\n"
            "Follow-up evaluation notes.\n"
        )

    def _base_cfg(self, **overrides):
        cfg = {
            "logo": None,
            "title": "Synthetic Proof Title",
            "eyebrow": "CompleteTech LLC",
            "doc_type": "CASE STUDY",
            "subtitle": "Prepared for <b>Example Co.</b>",
            "meta": [("CASE NO.", "CASE-2026-001"), ("DATE", "2026-07-01")],
            "doc_id": "CASE-2026-001",
            "watermark": "DEMO DRAFT",
            "footer": "Synthetic Footer Notice",
            "disclaimer": "Synthetic test disclaimer.",
            "cover": True,
        }
        cfg.update(overrides)
        return cfg

    def test_build_pdf_with_cover_watermark_metadata_footer_and_fallback_ct(self):
        out = self.tmp / "with-cover.pdf"
        self.rp.build_pdf(self.sample_md, self._base_cfg(), out)
        self.assertTrue(out.exists())
        raw = _pdf_info_bytes(out)
        self.assertTrue(raw.startswith(b"%PDF-"))
        self.assertIn(b"Synthetic Proof Title", raw)
        self.assertIn(b"CompleteTech", raw)

        streams = _extract_pdf_streams_text(out)
        self.assertIn("DEMO DRAFT", streams)
        self.assertIn("Synthetic Footer Notice", streams)
        self.assertIn("CASE-2026-001", streams)
        self.assertIn("2026-07-01", streams)
        self.assertIn("CT", streams)
        self.assertIn("Page 1", streams)
        self.assertIn("Page 3", streams)

        if HAS_PYPDFIUM2:
            pages = _extract_pdf_text_pdfium(out)
            self.assertEqual(len(pages), 3)  # cover + 2 content pages
            self.assertIn("Synthetic Proof Title", pages[0])
            self.assertIn("CASE-2026-001", pages[0])
            self.assertIn("Synthetic Case Study", pages[1])
            self.assertIn("Second Page", pages[2])

    def test_build_pdf_without_cover_and_disabled_watermark(self):
        out = self.tmp / "no-cover.pdf"
        cfg = self._base_cfg(cover=False, watermark="", logo=self.tmp / "missing-logo.png")
        self.rp.build_pdf(self.sample_md, cfg, out)
        self.assertTrue(out.exists())

        streams = _extract_pdf_streams_text(out)
        self.assertNotIn("DEMO DRAFT", streams)
        self.assertIn("Synthetic Footer Notice", streams)
        self.assertIn("CASE-2026-001", streams)
        self.assertIn("CT", streams)
        self.assertIn("Page 1", streams)
        self.assertIn("Page 2", streams)
        self.assertNotIn("Page 3", streams)

        if HAS_PYPDFIUM2:
            pages = _extract_pdf_text_pdfium(out)
            self.assertEqual(len(pages), 2)
            self.assertIn("Synthetic Case Study", pages[0])
            self.assertIn("Second Page", pages[1])

    def test_draw_logo_falls_back_to_ct_for_missing_or_invalid_file(self):
        bad_logo = self.tmp / "corrupt.png"
        bad_logo.write_bytes(b"not a real image")
        pal = self.rp.palette()

        for candidate in (None, self.tmp / "nope.png", bad_logo):
            with mock.patch.object(pdf_canvas.Canvas, "drawCentredString") as draw_centered:
                c = pdf_canvas.Canvas(str(self.tmp / "logo-check.pdf"), pagesize=LETTER)
                self.rp.draw_logo(c, 10, 10, 40, candidate, pal)
                c.save()
                draw_centered.assert_called_once()
                self.assertEqual(draw_centered.call_args.args[2], "CT")

    def test_draw_watermark_noop_when_empty(self):
        c = mock.MagicMock()
        self.rp.draw_watermark(c, 612, 792, "")
        c.drawCentredString.assert_not_called()

        self.rp.draw_watermark(c, 612, 792, "DRAFT")
        c.drawCentredString.assert_called_once_with(0, 0, "DRAFT")

    def test_brand_contact_preserved(self):
        self.assertEqual(self.rp.BRAND["contact"], "complete.tech")
        self.assertEqual(self.rp.BRAND["brand_name"], "CompleteTech")

    def test_cli_pdf_only_works_without_preview_modules(self):
        tree = ast.parse(SCRIPT_PATH.read_text(encoding="utf-8"))
        top_level_imports: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                top_level_imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_level_imports.add(node.module.split(".")[0])
        self.assertNotIn("pypdfium2", top_level_imports)
        self.assertNotIn("PIL", top_level_imports)

        md_path = self.tmp / "input.md"
        out_pdf = self.tmp / "cli.pdf"
        md_path.write_text("# CLI Test\n\nBody text.\n", encoding="utf-8")

        blocker = (
            "import importlib.abc, runpy, sys\n"
            "class Block(importlib.abc.MetaPathFinder):\n"
            "    def find_spec(self, fullname, path, target=None):\n"
            "        if fullname.split('.')[0] == 'pypdfium2':\n"
            "            raise ModuleNotFoundError(f'blocked {fullname}')\n"
            "        return None\n"
            "sys.meta_path.insert(0, Block())\n"
            f"sys.argv = [{str(SCRIPT_PATH)!r}, '--markdown', {str(md_path)!r}, "
            f"'--out', {str(out_pdf)!r}, '--title', 'CLI Proof', '--no-cover']\n"
            f"runpy.run_path({str(SCRIPT_PATH)!r}, run_name='__main__')\n"
        )
        proc = subprocess.run([sys.executable, "-c", blocker], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertTrue(out_pdf.exists())
        self.assertTrue(out_pdf.read_bytes().startswith(b"%PDF-"))
        self.assertIn("PDF:", proc.stdout)

    def test_logo_flowable_handles_missing_logo(self):
        pal = self.rp.palette()
        flow = self.rp.LogoFlowable(self.tmp / "missing.png", pal, size=100)
        w, h = flow.wrap(200, 200)
        self.assertEqual(w, 100)
        self.assertAlmostEqual(h, 52.0)

        out = self.tmp / "flowable.pdf"
        c = pdf_canvas.Canvas(str(out), pagesize=LETTER)
        flow.canv = c
        flow.draw()
        c.save()
        self.assertIn("CT", _extract_pdf_streams_text(out))

    def test_hex_color_fallback_on_invalid_input(self):
        fallback = self.rp.hex_color("not-a-color", "#1E3A8A")
        self.assertEqual(fallback, colors.HexColor("#1E3A8A"))


@unittest.skipUnless(
    HAS_REPORTLAB and HAS_PYPDFIUM2 and HAS_PIL,
    "reportlab, pypdfium2, and pillow are required for PNG montage tests",
)
class MontageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rp = _load_render_pdf()

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.tmp = Path(self.tmpdir.name)

    def test_multipage_montage_order_scale_and_cols(self):
        from PIL import Image
        import pypdfium2 as pdfium

        pdf_path = self.tmp / "colors.pdf"
        _make_colored_pdf(pdf_path, [(1, 0, 0), (0, 1, 0), (0, 0, 1)])

        # Compute rendered single-page dimensions at scale=0.5
        scale = 0.5
        gutter = 20
        cols = 2
        doc = pdfium.PdfDocument(str(pdf_path))
        try:
            page = doc[0]
            try:
                pw, ph = page.render(scale=scale).to_pil().size
            finally:
                page.close()
        finally:
            doc.close()

        png_path = self.tmp / "montage.png"
        self.rp.montage(pdf_path, png_path, scale=scale, cols=cols, gutter=gutter)
        self.assertTrue(png_path.exists())

        with Image.open(png_path) as img:
            cell_w, cell_h = pw + 2, ph + 2
            rows = math.ceil(3 / cols)
            expected_w = gutter + cols * (cell_w + gutter)
            expected_h = gutter + rows * (cell_h + gutter)
            self.assertEqual(img.size, (expected_w, expected_h))

            def tile_center(row: int, col: int) -> tuple[int, int, int]:
                x = gutter + col * (cell_w + gutter) + cell_w // 2
                y = gutter + row * (cell_h + gutter) + cell_h // 2
                return img.getpixel((x, y))

            p1 = tile_center(0, 0)
            p2 = tile_center(0, 1)
            p3 = tile_center(1, 0)
            empty = tile_center(1, 1)

            self.assertGreater(p1[0], 200)
            self.assertLess(p1[1], 50)
            self.assertGreater(p2[1], 200)
            self.assertLess(p2[0], 50)
            self.assertGreater(p3[2], 200)
            self.assertLess(p3[0], 50)
            self.assertEqual(empty, (244, 246, 251))

        # Verify cols=3 lays out all 3 pages in one row
        png_row = self.tmp / "montage-3col.png"
        self.rp.montage(pdf_path, png_row, scale=0.25, cols=3, gutter=10)
        with Image.open(png_row) as img_row:
            self.assertGreater(img_row.size[0], img_row.size[1])

        # Verify default cols (None) works for 3 pages -> 2 columns
        png_default = self.tmp / "montage-default.png"
        self.rp.montage(pdf_path, png_default, scale=0.25, cols=None, gutter=gutter)
        with Image.open(png_default) as img_def:
            doc = pdfium.PdfDocument(str(pdf_path))
            try:
                page = doc[0]
                try:
                    pw_s, ph_s = page.render(scale=0.25).to_pil().size
                finally:
                    page.close()
            finally:
                doc.close()
            self.assertEqual(img_def.size[0], gutter + 2 * (pw_s + 2 + gutter))
            self.assertEqual(img_def.size[1], gutter + 2 * (ph_s + 2 + gutter))


if __name__ == "__main__":
    unittest.main()
