---
name: agentic-case-study-skill
description: >-
  Turn verified outcomes from completed agentic development engagements into case studies, testimonials, and other proof assets. Use for intake, interviews, internal or public proof, sales and marketing drafts, quote approval, and anonymization. Keep facts, attribution, quotes, and client approval within their evidence and permission boundaries; do not invent proof or expose confidential details.
version: 1.0.3
metadata:
  openclaw:
    skillKey: agentic-case-study-skill
    homepage: https://github.com/CompleteTech-Skills/agentic-case-study-skill
    requires:
      bins:
        - python3
    install:
      - kind: uv
        package: reportlab==4.5.1
      - kind: uv
        package: pypdfium2==5.8.0
      - kind: uv
        package: pillow==13.0.0
      - kind: uv
        package: pyyaml==6.0.3
---

# Agentic Case Study Skill

## Purpose

Create case studies, testimonials, and proof assets after CompleteTech LLC agentic development delivery, using only verified and client-approved facts.

## System Boundary

This skill owns approved outcome packaging and reusable proof after delivery. Use `agentic-delivery-skill` for raw delivery evidence, `agentic-customer-success-skill` for relationship and approval routing, and `agentic-email-skill` only for messages that request approval or share the proof. Do not turn internal notes, unapproved metrics, private client details, or speculative outcomes into public proof.

## Core Workflow

Identify the requested proof and audience, collect verified source facts and permissions, then use `references/use-case-decision-table.md` to choose a matching artifact. Consult `references/proof-positioning.md` for evidence and anonymization rules and `references/proof-catalog.md` for the full set of templates. Keep measured results separate from qualitative observations. Never invent facts, metrics, ROI, savings, approvals, quotes, legal conclusions, or regulated-use assurances.

### Short example

Suppose verified synthetic inputs say an anonymized retail team manually sorted support requests, tested a bounded triage workflow on a documented evaluation set, and observed fewer handoffs without a measured percentage. Select `anonymized-case-study` because client naming approval is absent; retain the qualitative observation and leave measured results unclaimed. Render a draft, inspect its claims and placeholders, then hand off the artifact path, evidence source, anonymization status, approval owner/status, and unresolved blockers. Stop and ask the responsible owner when outcome evidence is missing, attribution is unapproved, or a quote lacks explicit approval. A rendered file or anonymization does not grant permission to publish or send it.

## Proof Asset Selection Guide

- Starting proof collection: use `case-study-intake-questionnaire`.
- Interviewing client stakeholders: use `client-outcome-interview-guide`.
- Internal sales enablement: use `internal-case-study-brief`.
- Confidential client or sensitive details: use `anonymized-case-study`.
- Client approved public attribution: use `public-named-client-case-study`.
- Show process change: use `before-after-workflow-summary`.
- Tell delivery narrative: use `implementation-story`.
- Technical buyer proof: use `technical-implementation-note`.
- Governance proof: use `risk-control-summary`.
- Approval workflow proof: use `human-approval-gate-summary`.
- Evaluation evidence: use `evaluation-results-summary`.
- Ask for testimonial: use `testimonial-request`.
- Draft testimonial for approval: use `testimonial-draft`.
- Build reusable proof snippets: use `proof-point-library`.
- Sales handout: use `sales-one-pager`.
- Website page: use `website-case-study`.
- Social post: use `linkedin-post`.
- Nurture campaign: use `email-nurture-story`.
- Referral ask: use `referral-enablement-blurb`.
- Portfolio listing: use `portfolio-entry`.
- Speaking or podcast outreach: use `speaker-podcast-pitch`.
- Award entry: use `award-submission-draft`.
- Press announcement: use `press-release-draft`.
- Quote approval: use `customer-quote-approval-checklist`.
- Confidentiality review: use `confidentiality-and-anonymization-checklist`.
- Short proof for proposal/email reuse: use `micro-proof-snippet`.
- Internal proof QA: use `proof-approval-status-tracker`.

When several artifacts fit, choose the safest asset that matches approval status. If client approval is unknown, use internal or anonymized artifacts and run the approval/anonymization checklist before public use.

## Quality Rules

- Use only verified, client-approved facts.
- Separate measured outcomes from qualitative observations.
- Preserve confidential details and anonymize when required.
- Keep the CompleteTech LLC frame: bounded workflow implementation, human approval gates, evaluation, monitoring, documentation, support, and handoff.
- Do not imply regulated-use approval, legal conclusions, or guaranteed outcomes.
- Use `TBD`, "not approved for public use", or "client approval required" where facts or permissions are missing.

## Resource Guide

- `references/proof-positioning.md`: load for evidence rules, brand language, and anonymization boundaries.
- `references/use-case-decision-table.md`: load when choosing a proof artifact.
- `references/proof-lifecycle.md`: load for flow from outcome collection through public proof approval.
- `references/proof-catalog.md`: load for the near-exhaustive proof asset templates.
- `references/template-index.json`: machine-readable template metadata used by the renderer.
- `scripts/render_proof.py`: list proof assets or render a draft with placeholders.

## Runtime Permissions

Bundled text resources are the templates, references, examples, and renderer scripts. In a full checkout, `assets/logo.png` and the committed example previews are available; text-only packages may omit these binary assets. User-provided Markdown or variable values are inputs. Generated Markdown, PDFs, and optional PNG previews are output artifacts, written only to the user-selected `--out`, `--png`, `--markdown-out`, or default `output/` paths. Choose fresh output paths to preserve committed examples.

The skill needs local filesystem access only for its documented renderer workflow:

- Reads bundled templates, references, examples, `assets/logo.png`, and user-provided Markdown or variable inputs.
- Writes only to the user-selected `--out`, `--png`, `--markdown-out`, or default `output/` artifact paths.
- Runs local Python entry points `scripts/render_proof.py` and `scripts/render_pdf.py`.
- Does not require network access, credential access, persistence, privilege escalation, or destructive file operations.

## Renderer

```bash
python3 scripts/render_proof.py --list
python3 scripts/render_proof.py --stage case_study --list
python3 scripts/render_proof.py --template anonymized-case-study --var workflow="support triage"
```

Rendered artifacts are drafts. Replace placeholders with verified facts and confirm approval status before publishing or sending externally.

## Rendering to a Branded PDF

Artifacts from this skill are delivered as branded CompleteTech LLC **PDF** documents, not raw Markdown. The renderer emits the PDF (and prints the Markdown) in **one command**, using the same reportlab branding engine as the contract skill:

```bash
pip install -r requirements.txt
python3 scripts/render_proof.py --template anonymized-case-study \
  --out output/synthetic-case-study.pdf \
  --title "Customer Support Email Triage Agent" --doc-type "CLIENT CASE STUDY" \
  --subtitle "Synthetic demonstration" --meta "REFERENCE=SYNTHETIC-01" \
  --var industry="retail" --var workflow="support request triage" \
  --var before_state="staff manually sorted incoming support requests" \
  --var measured_outcomes="No measured outcome supplied." \
  --var qualitative_observations="The evaluation notes fewer handoffs in the synthetic example."
```

- `--no-pdf` emits Markdown only; `--no-cover` drops the cover page. If the checkout logo is missing or unreadable, the PDF renderer uses a plain `CT` mark. PNG previews are optional and require `pypdfium2` and `pillow`; PDF output requires `reportlab`.
- Already drafted the Markdown yourself? Render it directly to a new path: `python3 scripts/render_pdf.py --markdown input.md --out output/direct-draft.pdf --logo assets/logo.png --title "Synthetic demonstration"`. The direct renderer also falls back to a plain `CT` mark when no usable logo is provided.
- The PDF supports a Markdown subset: `#`/`##`/`###` headings, paragraphs, `-` bullets, tables, `>` callouts, `**bold**`, and `[PAGE_BREAK]`. See `assets/examples/` for a rendered example.

## Network Boundary

This skill is local-only. It does not include outbound network helpers, callbacks, or any helper that posts case-study run metadata to an external service.
