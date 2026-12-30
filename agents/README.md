# Agent Compatibility Note

This directory holds Codex-specific metadata in [openai.yaml](openai.yaml).

## Codex Policy (`allow_implicit_invocation: false`)

In [openai.yaml](openai.yaml), `policy.allow_implicit_invocation` is set to `false`. For Codex, this prevents the skill from being triggered automatically based on ambient conversation context—the user must explicitly select or invoke it.

Deliberate selection matters for client proof because proof assets deal with client facts, confidentiality constraints, attribution consent, and external publication risk. Requiring an explicit request helps avoid unintentionally drafting or presenting internal notes, unverified metrics, or unapproved client details as public proof.

## Explicit Request Example

The skill activation key is `agentic-case-study-skill` (matching `$agentic-case-study-skill` in [openai.yaml](openai.yaml)'s `default_prompt`). To request an internal draft explicitly with a synthetic example, use a catalog ID from [references/template-index.json](../references/template-index.json) such as `internal-case-study-brief` (defined in [references/proof-catalog.md](../references/proof-catalog.md)):

```text
Use $agentic-case-study-skill to draft an internal-case-study-brief for a completed synthetic support-triage engagement. Mark public attribution as "not approved for public use", leave unverified measured outcomes as TBD, and keep the draft strictly internal.
```

This matches the structure of `default_prompt` in [openai.yaml](openai.yaml) ("Use $agentic-case-study-skill to choose and draft the right case study, testimonial, or proof asset for a completed agentic development engagement.").

## Other Reported Hosts

The baseline audit also tracks compatibility for these other hosts:

- Claude Code
- Copilot CLI
- Hermes
- OpenClaw
- OpenCode
- Pi

`agents/openai.yaml` is Codex metadata, so `allow_implicit_invocation: false` alone cannot guarantee equivalent invocation behavior across those other hosts. Host discovery and activation mechanisms differ, and no live harness compatibility results are claimed here.

## Portable Workflow and Boundaries

For the host-agnostic workflow and setup instructions, see [SKILL.md](../SKILL.md) and [ONBOARDING.md](../ONBOARDING.md). Regardless of host:

- Require explicit user selection of `agentic-case-study-skill`.
- Use only verified, client-approved facts and distinguish measured outcomes from qualitative observations.
- Preserve client consent, confidentiality, and anonymization requirements.
- Treat generated artifacts as drafts that require explicit external approval before sending or publishing.
