# Changelog

All notable changes to the `web-app-testing-agent` skill. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.4.0] — 2026-05-25

First public release. Battle-tested across 4 internal runs against a meta-tool web app, surfacing a critical chain (silent data loss with success-feedback), 2 critical individual bugs (chat agent CWD, SSE silent-drop), and 16+ high-severity findings that no single specialist would catch alone.

### Added
- **`scripts/validate_findings.py`** — programmatic schema validator for specialist `findings.json` outputs. Detects field-name drift, missing required fields, malformed `rootCauseAnalysis` (must be nested object, not flat string), severity-out-of-range, etc. Supports `--normalize` for cost-conscious recovery of recoverable drift.
- **`scripts/validate_and_decide.py`** — parent-side wrapper that runs the validator, parses output, and emits a structured decision (`proceed | redispatch | fatal`) with ready-to-use sharper-charter prompts for any specialist needing re-dispatch.
- **Phase 4.0 — Schema validation** as an explicit mandatory entry step before Convergence. Documented in [SKILL.md](SKILL.md).
- **Crash-recovery synthesis pattern** in failure-handling: if a specialist crashes after capturing measurement artifacts, dispatch a recovery synthesis subagent (~5 min, no fresh measurements, just synthesis from existing files). Documented in SKILL.md failure table.
- **Subagent `Write`-tool restriction** prominently documented in SKILL.md. Fall back to Bash heredoc, chunked heredoc for files > ~30 KB (avoids `uv_spawn` argv limit), then PowerShell/Python for last resort. The Reporter prompt template has the full fallback ladder.
- **Pass-2 default-on**: the intelligence-share pass-2 is now mandatory by default, not optional. Skip only on explicit `scoped` mode. Routinely surfaces 30-50% additional findings.
- **Pass-2 minimum-screenshot rule** for specialists: at least 1 screenshot per Pass-2 finding with a visible UI symptom (was historically 0-1 vs Pass-1's 5-18).

### Changed
- **Renamed from `web-app-testing-by-david`** to `web-app-testing-agent` for OSS release.
- **`status` field validation enforced**: missing/None `status` in a specialist's output is now flagged by the validator and triggers re-dispatch in strict mode (or auto-inference in `--normalize` mode).
- **`hypothesesTested[]` and `journeysTested[]` are complementary, not alternative**: a specialist that ran 10 journeys with 0 hypotheses didn't think; one with 20 hypotheses and 0 journeys didn't test. Both required. Documented in [templates/specialist-prompt-base.md](templates/specialist-prompt-base.md).
- **Invariant-shaped hypotheses now the explicit standard**: hypotheses must quantify over a surface (e.g., "every entity has an in-UI deletion affordance reachable from its primary list view") rather than probe a single instance. Good/bad examples in specialist-prompt-base.md.
- **Isolated `BrowserContext` is now the default** for any state-touching probe (cookies, storage, multi-tab, URL state). Sharing requires explicit justification in `concerns[]`. Strengthens the Phase 0 fallback decision tree.

### Architecture
- **8-phase pipeline** (Phase 0 → 1 → 1.5 → 2 → 3 → 4 → 4.5 → 4.7 → 5), expanded from the original 5-phase design with Phase 1.5 (prerequisite extraction + batched user-question) and Phase 4.0 (schema validation).
- **13 specialists** in the default roster, up from 12: added `app-logic-missing-features` (tests business-logic invariants AND audits for domain-expected features that are missing).
- **Chain Hunter** subagent in Phase 4.5 — composes cross-specialty findings into attack chains. Routinely produces 5-6 chains per run, several at higher severity than any component.
- **Meta-Auditor** subagent in Phase 4.7 — grades coverage depth + schema compliance, auto-re-dispatches shallow or schema-drifted specialists.

### Documented limitations
- Concurrency bugs requiring sub-millisecond timing are below detection threshold.
- Bugs that only manifest at production scale are out of scope.
- Subtle transaction-isolation / eventual-consistency violations require source-code instrumentation, not covered by black-box.
- Domain-specific business-logic bugs require user verification — the skill can flag suspicious logic but not confirm domain-specific correctness.
- The skill does not start your app — provide a running URL.

### Specialist roster (final)
1. functional-workflow
2. auth-session
3. form-input-fuzzer
4. authorization-idor
5. api-contract
6. accessibility (WCAG 2.2 AA)
7. responsive-cross-viewport
8. performance-cwv
9. network-resilience
10. security-smoke
11. visual-concurrency-i18n
12. wanderer (no fixed scope — curious-user mode)
13. app-logic-missing-features (business logic + missing-feature audit)

Plus phase-specific specialists: Cartographer, Verifier, Chain Hunter, Meta-Auditor, Reporter.

---

## Pre-release history (internal)

### [1.3] — 2026-05-25 (internal)
- Phase 4 contradiction auto-detection + Verifier dispatch
- Phase 1.5 prerequisite extraction + batched user-question round
- `priorKnowledge` / `outOfScope` charter fields

### [1.2] — 2026-05-25 (internal)
- Added `app-logic-missing-features` 13th specialist
- Tier-0 CRUD-Delete check elevated to first in missing-feature playbook
- End-to-end journey testing mandated for every specialist
- Thoroughness pre-flight checklist before specialists can return DONE

### [1.1] — 2026-05-25 (internal)
- Self-driving specialist persona (charter is floor, not ceiling)
- Aggressive `NEEDS_CONTEXT` usage over silent `limitations[]`
- Cartographer predicts per-specialist `needs[]` upfront

### [1.0] — 2026-05-25 (internal)
- Initial design: 5-phase pipeline, 12 specialists, Cartographer + Chain Hunter + Meta-Auditor + Reporter
- 11 hard invariants
- Hypothesis-driven + root-cause-mandatory output schema
