"""Contract tests for proof asset references and evidence boundaries."""

from __future__ import annotations

import json
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECISION_TABLE = ROOT / "references" / "use-case-decision-table.md"
TEMPLATE_INDEX = ROOT / "references" / "template-index.json"
PROOF_CATALOG = ROOT / "references" / "proof-catalog.md"

REQUIRED_MAPPINGS = {
    "Internal sales enablement only": "internal-case-study-brief",
    "Public attribution not approved": "anonymized-case-study",
    "Public attribution approved": "public-named-client-case-study",
    "Quote approval": "customer-quote-approval-checklist",
}

TEMPLATE_HEADING_RE = re.compile(r"^### (?P<id>[a-z0-9-]+)\s*$", re.MULTILINE)
DECISION_ROW_RE = re.compile(r"^\|\s*(?P<situation>[^|]+?)\s*\|\s*`(?P<id>[a-z0-9-]+)`\s*\|", re.MULTILINE)


def parse_decision_table(text: str) -> list[tuple[str, str]]:
    """Return (situation, template_id) pairs from the decision table markdown."""
    return [(m.group("situation").strip(), m.group("id").strip()) for m in DECISION_ROW_RE.finditer(text)]


def parse_catalog_sections(text: str) -> tuple[dict[str, str], list[str]]:
    """Return (template_id -> body mapping, duplicate template IDs)."""
    matches = list(TEMPLATE_HEADING_RE.finditer(text))
    counts = Counter(m.group("id") for m in matches)
    duplicates = sorted(tid for tid, count in counts.items() if count > 1)
    sections: dict[str, str] = {}
    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        tid = match.group("id")
        if tid not in sections:
            sections[tid] = text[start:end].strip()
    return sections, duplicates


def replace_catalog_section(text: str, template_id: str, new_body: str) -> str:
    """Return an in-memory copy of the catalog with one template body replaced."""
    matches = list(TEMPLATE_HEADING_RE.finditer(text))
    for i, match in enumerate(matches):
        if match.group("id") == template_id:
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            return f"{text[:start]}\n{new_body.strip()}\n\n{text[end:]}"
    raise KeyError(f"Template section not found: {template_id}")


def validate_contract(decision_text: str, index_data: dict, catalog_text: str) -> list[str]:
    """Validate consistency and evidence safeguards across the three references."""
    errors: list[str] = []

    rows = parse_decision_table(decision_text)
    if not rows:
        errors.append("decision table contains no template rows")
    mapping = dict(rows)

    raw_index_ids = [item["id"] for item in index_data.get("templates", [])]
    index_counts = Counter(raw_index_ids)
    for tid, count in sorted(index_counts.items()):
        if count > 1:
            errors.append(f"duplicate template ID in index: {tid}")
    index_ids = set(raw_index_ids)

    sections, dup_catalog_ids = parse_catalog_sections(catalog_text)
    for tid in dup_catalog_ids:
        errors.append(f"duplicate template heading in catalog: {tid}")

    for situation, tid in rows:
        if index_counts[tid] != 1:
            errors.append(f"decision table ID not uniquely indexed: {tid} ({situation})")
        body = sections.get(tid)
        if not body:
            errors.append(f"decision table ID missing or empty in catalog: {tid} ({situation})")

    for tid in sorted(index_ids):
        if not sections.get(tid):
            errors.append(f"indexed template missing or empty in catalog: {tid}")

    for situation, expected_id in REQUIRED_MAPPINGS.items():
        actual_id = mapping.get(situation)
        if actual_id != expected_id:
            errors.append(f"mapping mismatch for {situation!r}: expected {expected_id}, got {actual_id}")

    anonymized = sections.get("anonymized-case-study", "")
    for forbidden in ("{client_name}", "{approved_client_name}", "{quote}"):
        if forbidden in anonymized:
            errors.append(f"anonymized-case-study must omit {forbidden}")

    named = sections.get("public-named-client-case-study", "")
    if "{approved_client_name}" not in named:
        errors.append("public-named-client-case-study must use {approved_client_name}")

    testimonial = sections.get("testimonial-draft", "")
    if "{approval_status}" not in testimonial:
        errors.append("testimonial-draft must retain {approval_status}")

    snippet = sections.get("micro-proof-snippet", "")
    if "{measured_outcomes}{qualitative_observations}" in snippet:
        errors.append("micro-proof-snippet runs measured and qualitative placeholders together")
    if "Measured outcomes:" not in snippet or "{measured_outcomes}" not in snippet:
        errors.append("micro-proof-snippet must label {measured_outcomes}")
    if "Qualitative observations:" not in snippet or "{qualitative_observations}" not in snippet:
        errors.append("micro-proof-snippet must label {qualitative_observations}")
    if "Allowed channels:" not in snippet or "{approved_channels}" not in snippet:
        errors.append("micro-proof-snippet must retain Allowed channels and {approved_channels}")

    return errors


class ProofCatalogContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.decision_text = DECISION_TABLE.read_text(encoding="utf-8")
        cls.index_data = json.loads(TEMPLATE_INDEX.read_text(encoding="utf-8"))
        cls.catalog_text = PROOF_CATALOG.read_text(encoding="utf-8")

    def test_contract_passes_on_repository_references(self) -> None:
        errors = validate_contract(self.decision_text, self.index_data, self.catalog_text)
        self.assertEqual(errors, [])

    def test_required_approval_and_attribution_mappings(self) -> None:
        mapping = dict(parse_decision_table(self.decision_text))
        for situation, expected_id in REQUIRED_MAPPINGS.items():
            with self.subTest(situation=situation):
                self.assertEqual(mapping.get(situation), expected_id)

    def test_anonymized_named_and_testimonial_safeguards(self) -> None:
        sections, duplicates = parse_catalog_sections(self.catalog_text)
        self.assertEqual(duplicates, [])

        anonymized = sections["anonymized-case-study"]
        for forbidden in ("{client_name}", "{approved_client_name}", "{quote}"):
            self.assertNotIn(forbidden, anonymized)

        self.assertIn("{approved_client_name}", sections["public-named-client-case-study"])
        self.assertIn("{approval_status}", sections["testimonial-draft"])

    def test_micro_proof_snippet_keeps_evidence_types_distinct(self) -> None:
        sections, _ = parse_catalog_sections(self.catalog_text)
        template = sections["micro-proof-snippet"]

        measured = "Cut review time from 4h to 1h in pilot"
        qualitative = "Reviewers reported drafts were easier to audit"
        channel = "sales proposals"
        rendered = template.format_map(
            {
                "client_description": "a regional distributor",
                "workflow": "invoice triage",
                "measured_outcomes": measured,
                "qualitative_observations": qualitative,
                "approved_channels": channel,
            }
        )

        self.assertNotIn(measured + qualitative, rendered)
        self.assertIn(f"Measured outcomes: {measured}", rendered)
        self.assertIn(f"Qualitative observations: {qualitative}", rendered)
        measured_end = rendered.index(measured) + len(measured)
        qual_start = rendered.index("Qualitative observations:")
        self.assertGreater(qual_start, measured_end)
        self.assertTrue(rendered[measured_end:qual_start].strip() == "" and "\n" in rendered[measured_end:qual_start])
        self.assertIn(f"Allowed channels:\n{channel}", rendered)

        snippet_body = rendered.split("Approved snippet:\n", 1)[1].split("Allowed channels:", 1)[0].strip()
        self.assertLessEqual(len(snippet_body.splitlines()), 6)
        self.assertLessEqual(len(snippet_body), 420)

    def test_negative_broken_reference_detected(self) -> None:
        broken_decision = self.decision_text.replace(
            "`micro-proof-snippet`", "`missing-proof-template`", 1
        )
        errors = validate_contract(broken_decision, self.index_data, self.catalog_text)
        self.assertTrue(any("missing-proof-template" in err for err in errors))

    def test_negative_duplicate_catalog_heading_detected(self) -> None:
        dup_catalog = self.catalog_text + "\n### micro-proof-snippet\nDuplicate body.\n"
        errors = validate_contract(self.decision_text, self.index_data, dup_catalog)
        self.assertTrue(any("duplicate template heading in catalog: micro-proof-snippet" in err for err in errors))

    def test_negative_missing_safeguards_detected(self) -> None:
        cases = [
            (
                "anonymized-client-name",
                replace_catalog_section(
                    self.catalog_text,
                    "anonymized-case-study",
                    "Client: {client_name}\nOutcome:\n{measured_outcomes}",
                ),
                "anonymized-case-study must omit {client_name}",
            ),
            (
                "anonymized-quote",
                replace_catalog_section(
                    self.catalog_text,
                    "anonymized-case-study",
                    "Quote: {quote}\nOutcome:\n{measured_outcomes}",
                ),
                "anonymized-case-study must omit {quote}",
            ),
            (
                "named-missing-approved-field",
                replace_catalog_section(
                    self.catalog_text,
                    "public-named-client-case-study",
                    "Client: {client_name}\nResults:\n{measured_outcomes}",
                ),
                "public-named-client-case-study must use {approved_client_name}",
            ),
            (
                "testimonial-missing-status",
                replace_catalog_section(
                    self.catalog_text,
                    "testimonial-draft",
                    'Draft:\n"{quote}"\nAttribution:\n{approved_client_name}',
                ),
                "testimonial-draft must retain {approval_status}",
            ),
            (
                "snippet-run-together",
                replace_catalog_section(
                    self.catalog_text,
                    "micro-proof-snippet",
                    "Approved snippet:\n{measured_outcomes}{qualitative_observations}\n\nAllowed channels:\n{approved_channels}",
                ),
                "micro-proof-snippet runs measured and qualitative placeholders together",
            ),
            (
                "snippet-missing-channels",
                replace_catalog_section(
                    self.catalog_text,
                    "micro-proof-snippet",
                    "Approved snippet:\nMeasured outcomes: {measured_outcomes}\n\nQualitative observations: {qualitative_observations}",
                ),
                "micro-proof-snippet must retain Allowed channels and {approved_channels}",
            ),
        ]
        for label, bad_catalog, expected_error in cases:
            with self.subTest(case=label):
                errors = validate_contract(self.decision_text, self.index_data, bad_catalog)
                self.assertIn(expected_error, errors)


if __name__ == "__main__":
    unittest.main()
