<!-- showcase:banner:start -->
<p align="center">
  <img src="docs/images/banner.png" alt="agentic-case-study-skill by CompleteTech LLC" width="100%">
</p>
<!-- showcase:banner:end -->

<!-- showcase:nav:start -->
**CompleteTech LLC Skills** · [Start here](ONBOARDING.md) · [Agent instructions](SKILL.md) · [Skill library](https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill/blob/main/references/skill-family.md) · [Contributing](CONTRIBUTING.md)
<!-- showcase:nav:end -->

<div align="center">

# Agentic Case Study Skill

<!-- showcase:badges:start -->
![Language Python](https://img.shields.io/badge/language-Python-1E3A8A)
![Agent skill](https://img.shields.io/badge/agent%20skill-Claude%20%7C%20Codex-005ADD)
![License MIT](https://img.shields.io/badge/license-MIT-64748B)
<!-- showcase:badges:end -->

<!-- showcase:tagline:start -->
<!-- showcase:tagline:generated sha256=70a47f9ee3da4039a3b3714e75c4d3711b1bfce222f4e986e109bcdb5ccd6fa4 -->
**Create branded CompleteTech LLC case studies, testimonials, and proof assets from client-approved outcomes.**
<!-- showcase:tagline:end -->

</div>

---

A CompleteTech LLC Codex skill for creating case studies, testimonials, and proof assets after agentic development delivery. It guides approval and anonymization checks and can render drafts as branded PDFs.

## About

Part of the CompleteTech LLC agentic services skill library. This skill packages verified delivery outcomes into approved proof assets while preserving confidentiality, attribution boundaries, and brand consistency. Confirm approval status before publishing or sending an artifact externally.

## OpenClaw / ClawHub Metadata

- Skill key: `agentic-case-study-skill`
- Version: `1.0.3` ([SKILL.md](SKILL.md))
- Homepage: https://github.com/CompleteTech-Skills/agentic-case-study-skill
- README: https://github.com/CompleteTech-Skills/agentic-case-study-skill#readme
- Runtime binary: `python3`
- Python packages: `reportlab==4.5.1`, `pyyaml==6.0.3`, `pypdfium2==5.8.0`, `pillow==13.0.0`; `pypdfium2` and `pillow` are only needed for PNG previews.
- Discovery tags: `latest`, `completetech`, `codex-skill`, `agentic-development`, `agentic-workflows`, `case-study`, `testimonials`, `proof-assets`, `pdf`, `pdf-generator`
- License: MIT. The repository is prepared for ClawHub publishing as a text bundle; publishing needs explicit approval (see [CLAW_HUB_PUBLISHING.md](CLAW_HUB_PUBLISHING.md)).
- Brand names, logos, seals, and other brand assets are reserved; see [BRAND_ASSETS.md](BRAND_ASSETS.md).

## Workflow Diagram

Source: [assets/diagrams/workflow.mmd](assets/diagrams/workflow.mmd).

```mermaid
flowchart LR
  A[Verified delivery evidence] --> B[Approval and attribution check]
  B --> C{Public use allowed?}
  C -->|No| D[Anonymized proof asset]
  C -->|Yes| E[Named case study or testimonial]
  D --> F[Sales, website, nurture, or portfolio reuse]
  E --> F
  classDef source fill:#eef6ff,stroke:#3778c2,color:#102a43;
  classDef gate fill:#fff7e6,stroke:#c97a12,color:#3d2600;
  classDef output fill:#eefaf0,stroke:#2f8f46,color:#12351d;
  class A source;
  class B,C gate;
  class D,E,F output;
```

## What It Does

- Selects the right proof artifact by evidence, approval status, and channel.
- Drafts case study intake, client interviews, anonymized/named case studies, before/after summaries, implementation stories, technical notes, risk/control summaries, testimonials, proof libraries, sales one-pagers, website case studies, LinkedIn posts, nurture stories, referral blurbs, portfolio entries, pitches, award submissions, press releases, and approval checklists.
- Helps turn delivered agentic workflow projects into credible sales and marketing assets without inventing proof or exposing sensitive details.
- Keeps proof aligned with practical CompleteTech LLC positioning: bounded agentic workflow implementation, human approval gates, evaluation, monitoring, documentation, support, and handoff.

## Contents

- `SKILL.md` - operating instructions and proof-asset selection guide.
- `references/proof-catalog.md` - reusable case study/testimonial/proof templates.
- `references/use-case-decision-table.md` - quick guide for choosing the right artifact.
- `references/proof-lifecycle.md` - flow from proof intake through approval and reuse.
- `references/proof-positioning.md` - CompleteTech LLC evidence and anonymization guardrails.
- `references/template-index.json` - machine-readable template metadata used by the renderer.
- `scripts/render_proof.py` - deterministic template listing and rendering helper; can also call the PDF renderer.
- `scripts/render_pdf.py` - renders Markdown to a branded PDF and can create an optional PNG preview.
- `scripts/validate_package.py` and `tests/test_package_contract.py` - package validator and contract tests.
- `scripts/validate_quality.py`, `QUALITY.md`, and `.github/workflows/quality.yml` - quality checks and their workflow.
- `assets/examples/` - bundled example Markdown and committed PDF, DOCX, and PNG previews; these are reference files, not output destinations.
- `assets/diagrams/workflow.mmd` - source for the workflow diagram above.
- `assets/` and `docs/images/` - project logos, icon, social preview, banner, and card artwork.
- `agents/openai.yaml` and `skill-package.json` - agent display metadata and package metadata.
- `requirements.txt` - pinned Python packages for PDF rendering and optional PNG preview generation.
- `ONBOARDING.md`, `BRANDING.md`, `BRAND_ASSETS.md`, `CONTRIBUTING.md`, `AGENTS.md`, and `CLAW_HUB_PUBLISHING.md` - setup, brand, contribution, maintainer, and publishing guidance.

## Quick Start

Install dependencies in the checkout's Python environment, then list the available templates:

```bash
python3 -m pip install -r requirements.txt
python3 scripts/render_proof.py --list
```

Render an anonymized case study draft with variables:

```bash
python3 scripts/render_proof.py \
  --template anonymized-case-study \
  --var workflow="support triage" \
  --var before_state="manual queue review"
```

Variables you leave out stay in the output as `{name}` placeholders, such as `{industry}`. Rendered assets are drafts: replace placeholders with verified facts and confirm approval and attribution before external use.

If the PDF packages are installed, the PDF goes to `output/` by default. Use `--out` to choose another path, `--no-pdf` to print only the Markdown, and `--watermark ""` to remove the default `DEMO DRAFT` watermark.

## Example

Example files: [Markdown](assets/examples/example.md) · [PDF](assets/examples/example.pdf) · [DOCX](assets/examples/example.docx) · [PNG preview](assets/examples/example.png).

**Client case study: Northwind Trading Co. — Customer Support Email Triage Agent**

The committed `example.{md,pdf,png}` use curated, realistic demonstration data for the Northwind Trading Co. support-triage pilot.

- Named-client case study with measured outcomes from the pilot evaluation set.
- Separates measured outcomes (93.4% routing accuracy) from qualitative observations.
- Includes an approved customer quote and the safety controls behind the result.
- Is written in custom numbered sections, not the catalog's public named-client template.

Render the bundled Markdown to fresh files under `output/` with:

```bash
python3 -m pip install -r requirements.txt
python3 scripts/render_pdf.py --markdown assets/examples/example.md \
  --out output/example-review.pdf --png output/example-review.png \
  --logo assets/logo.png --title "Customer Support Email Triage Agent" --doc-type "CLIENT CASE STUDY" \
  --subtitle "Northwind Trading Co. × CompleteTech LLC" --meta "CASE NO.=CASE-2026-007" --meta "DATE=2026-07-01"
```

The logo is present in a full checkout. If it is unavailable, the PDF renderer uses a plain “CT” mark; do not fetch or create replacement branding. The optional PNG preview needs `pypdfium2` and `pillow`; PDF output does not.

## Inputs

Provide the proof type and the facts it needs: client approval status, workflow, before state, implementation, controls, evaluation evidence, qualitative observations, measured outcomes, quotes, confidentiality constraints, and allowed attribution. When approval is unknown, use internal or anonymized material and complete the approval and anonymization checks before public use. The renderer takes template variables with `--var key=value` or Markdown input with `scripts/render_pdf.py --markdown`.

## Assets

The bundled text includes templates, references, scripts, and the example Markdown input. A full checkout also contains the logo and committed previews in `assets/examples/`; text-only packages may omit binary logo and preview files. User-provided Markdown or template variables are inputs. Rendered PDFs, optional PNG previews, and Markdown outputs are generated files and should go to fresh paths such as `output/`. `scripts/render_proof.py` uses `assets/logo.png` unless `--logo` is given; when the logo is missing or invalid, the PDF renderer falls back to a plain “CT” mark. PNG preview generation needs `pypdfium2` and `pillow`.

## Brand Notes

Use an evidence-led, careful tone. Keep measured results distinct from qualitative observations; anonymize confidential information when needed; and do not make legal claims, regulated-use assurances, or unsupported claims about ROI, savings, approval, or outcomes. Preserve the CompleteTech LLC emphasis on bounded implementation, human approval gates, evaluation, monitoring, documentation, support, and handoff. CompleteTech LLC names, logos, seals, and other brand assets are reserved under [BRAND_ASSETS.md](BRAND_ASSETS.md); the MIT license does not grant reuse rights for them.

## Runtime Permissions

This skill needs local filesystem access only for the documented renderer workflow. It reads bundled templates, references, examples, `assets/logo.png`, and user-provided Markdown or variables, then writes only to the selected `--out`, `--png`, `--markdown-out`, or default `output/` artifact paths. It runs local Python renderer entry points and does not require network access, credential access, persistence, privilege escalation, or destructive file operations.

## Network Boundary

This skill is local-only. It does not include outbound network helpers, callbacks, or any helper that posts case-study run metadata to an external service. Installing the requirements may use a package index.

## License

Code, templates, and documentation are licensed under the MIT License. CompleteTech LLC names, logos, seals, and brand assets are reserved and are not licensed for reuse except to identify this project. See [LICENSE](LICENSE) and [BRAND_ASSETS.md](BRAND_ASSETS.md).

<!-- showcase:credit:start -->
<!-- generated-by: github-showcase-skill v=1.0.0 std=ct-std-v1 -->
<p align="center"><sub>README styled with <a href="https://github.com/CompleteTech-Skills/github-showcase-skill">github-showcase-skill</a> by CompleteTech LLC · <a href="https://github.com/CompleteTech-Skills/github-showcase-skill#quick-start">Get the skill</a></sub></p>
<!-- showcase:credit:end -->

<!-- showcase:footer:start -->
<p align="center">
  <a href="https://www.complete.tech">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo-dark.png">
      <img src="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo.png" alt="CompleteTech LLC" width="200">
    </picture>
  </a>
  <br>
  Built by <a href="https://www.complete.tech">CompleteTech LLC</a> · Innovation at Every Integration
</p>
<!-- showcase:footer:end -->
