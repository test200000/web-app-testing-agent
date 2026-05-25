# Contributing to `web-app-testing-agent`

Thanks for your interest. This is a Claude Code skill — most of the codebase is markdown prompts read by Claude at runtime, plus two small Python scripts that the parent agent invokes between phases.

## Quick orientation

- **The skill itself** is the contents of this repo. Installation is a `git clone` into `~/.claude/skills/web-app-testing-agent/`.
- **The behavior** lives in markdown files: `SKILL.md` is the entry point Claude reads when triggered; `references/` are loaded on demand; `templates/` are inlined into subagent prompts.
- **The tooling** is in `scripts/`: a schema validator + a parent-side decision wrapper. Plain Python 3.8+, no dependencies beyond the stdlib.

## How to test changes

Because the skill is a behavior, not a binary, the best test is to run it against a real web app and observe what changes. Recommendations:

1. Pick a small target app you have running on localhost.
2. Copy the skill into `~/.claude/skills/web-app-testing-agent/` (or symlink your dev clone).
3. Start a Claude Code conversation in any directory.
4. Say "test the app at http://localhost:PORT" to trigger.
5. Observe: did specialists return schema-clean? did Pass-2 surface emergent findings? did Chain Hunter compose chains? did Meta-Auditor catch any drift?

You can also run the validator scripts standalone against any prior run's output dir:

```bash
python scripts/validate_findings.py /path/to/testing-reports/<timestamp>/
python scripts/validate_and_decide.py /path/to/testing-reports/<timestamp>/ --auto-normalize
```

## Where to start if you want to contribute

### Easy / well-scoped

- **Add a domain to the Missing-Feature playbook.** `references/EDGE_CASE_PLAYBOOK.md` has expected-feature checklists for e-commerce, SaaS, banking, blog, etc. Adding a new domain (e.g., "video streaming", "education/LMS", "fintech-trading") is mostly a new section with the universal features + domain-specific expectations.
- **Add an attack-chain pattern.** `references/ADVERSARIAL_CHAINS.md` catalogs 17+ known patterns the Chain Hunter consults. New patterns are welcome — each entry needs: component findings, chained impact, severity uplift rationale, mitigation.
- **Add a known field-name drift to the validator.** If specialists routinely use a field name your prompt doesn't anticipate, add it to `scripts/validate_findings.py` in either `FINDING_RENAMES` (strict alias — rename to canonical) or `FINDING_SOFT_ALIASES` (preserve original AND copy to canonical).

### Medium / requires familiarity with the skill flow

- **Improve a specialist's starting hypotheses.** Each specialist's `templates/<id>-prompt.md` or section in `references/SPECIALIST_ROSTER.md` has starting hypotheses. Better invariant-shaped hypotheses → better finding quality. Test by running the specialist against an app and comparing finding counts/quality.
- **Add a new specialist.** 13 is the current default; the architecture supports more. New specialists need: a starting scope, hypothesis list, edge-case playbook slice, and an entry in the Cartographer's `specialistRecommendation` schema. See `references/SPECIALIST_ROSTER.md` for the template.
- **Reduce Reporter cost.** Phase 5 is the single biggest phase (~25% of total tokens). Smarter chunking, better template re-use, or pre-generating sections from a deterministic transformer would help.

### Hard / requires deep familiarity

- **Add a new orchestration phase.** Phase 4.5 (Chain Hunter) and Phase 4.7 (Meta-Auditor) were added in v1.0 and v1.2 respectively. Adding another phase (e.g., a "Risk Triage" phase between Phase 5 and the user) needs careful design — see how Phase 4.5 was integrated.
- **Multi-browser support.** Currently the skill uses Playwright MCP which is Chromium-only by default. Adding Firefox/WebKit specialists would need plumbing in the parallelism mode logic.

## Style

- **Prefer behavior changes over schema changes.** The schema is what specialists must produce; the validator enforces it. Changing the schema means changing the validator, the renames table, all 7 prompt templates, the Reporter, and the Meta-Auditor. Keep schema stable; iterate on behavior.
- **Add red-flag examples liberally.** Many of the skill's improvements have come from observing what specialists drift toward and adding explicit anti-patterns. Specific concrete examples ("do X, not Y") outperform abstract rules.
- **Cite the data when proposing prompt changes.** "Specialists keep doing X" is more convincing with a run-log showing 3 specialists across 2 runs doing X. The `testing-reports/` dir you generate during testing is a goldmine of evidence.

## What we don't accept

- **Removing hard invariants.** The 11 invariants in SKILL.md are non-negotiable — they exist because each one corresponds to a failure mode observed in development. Tightening them: yes. Removing: no.
- **Changes that bypass the user.** This skill is designed to test apps the user owns and authorizes. Don't add features that scan the broader internet, scrape third-party sites, or run without explicit user consent.
- **Anything that modifies the app under test.** Read-only is a hard invariant. Proposed fixes go in the report as plain English, never as code patches.

## Reporting bugs / issues

Open an issue with:

- The skill version (see `CHANGELOG.md`)
- The Claude Code version
- A `testing-reports/<timestamp>/` directory if relevant (you may sanitize URLs / credentials)
- What you expected vs what happened

## Reporting findings about the skill itself

If you run this skill against an app and the run itself surfaces a problem with the skill (e.g., a specialist drifted, Pass-2 didn't fire, Reporter's HTML had a broken link), please share:

- The `run-manifest.json`
- The relevant `findings.json` files (the schema validator's output is especially helpful)
- Which improvement you'd propose

These have been the most valuable contributions to the skill's evolution.

## License

By contributing, you agree your contributions will be licensed under the Apache License 2.0 (see [LICENSE](LICENSE)).
