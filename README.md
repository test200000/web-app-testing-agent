# Web App Testing Agent

A Claude Code skill that performs **exhaustive, elite-tier functional testing** of any running web application by dispatching 13 specialist subagents in parallel — each one self-driving, hypothesis-driven, and rooted in root-cause analysis. Composes individually-low-severity findings into high-impact attack chains, audits its own coverage, and produces a deeply detailed report. **Never modifies your code.**

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)

---

## What it does

Given a running web app at a URL, this skill:

1. **Maps the app** — a Cartographer subagent crawls every reachable route, captures network traffic, inspects JS bundles, classifies the app's domain (e-commerce / SaaS / banking / blog / chat / etc.), and predicts what each downstream specialist will need.
2. **Asks you the right questions upfront** — credentials per role, destructive-probe authorization, sandbox status. One batched question round in Phase 1.5, so specialists don't bounce `NEEDS_CONTEXT` mid-run.
3. **Dispatches up to 13 specialists in parallel** — functional-workflow, auth-session, form-input-fuzzer, authorization-idor, api-contract, accessibility, responsive-cross-viewport, performance-cwv, network-resilience, security-smoke, visual-concurrency-i18n, exploratory wanderer, application-logic & missing-features. Each one self-directs in its area, runs end-to-end journeys, tests invariant-shaped hypotheses, and files root-cause-targeting findings.
4. **Cross-pollinates** — after pass-1, every specialist gets a summary of the others' findings and re-probes for emergent leads. This routinely surfaces 30-50% additional findings that no single specialist would catch.
5. **Composes attack chains** — a Chain Hunter subagent reads all findings and composes individually-low-severity bugs into high-severity exploit/UX-failure chains.
6. **Audits its own work** — a Meta-Auditor grades each specialist on coverage depth and schema compliance, automatically re-dispatching shallow specialists.
7. **Produces a report** — a Reporter subagent writes `report.md`, `report.html` (self-contained, no CDN), `report.json`, `coverage-map.md`, and `diff.md` (vs the previous run if any).

Everything is written to `./testing-reports/<UTC-timestamp>/` in the directory where you invoke it. Nothing else is modified.

## Why it matters

Most test tooling either runs the test suite you already wrote (which only catches regressions in the cases you thought of), or runs static analyzers (which only catch syntactic patterns). This skill behaves like a senior human tester: it explores, hypothesizes, probes for invariant violations across the surface, and composes findings into attack chains. In four real test runs against a meta-tool web app, it found:

- A critical chain where the Settings PATCH endpoint silently lies (returns HTTP 200 echoing values that were already overwritten by concurrent writes, with no toast/aria-live/peer-tab signal anywhere) — composed from 6 individually-medium-or-lower findings nobody would have prioritized alone.
- A critical bug where the chat agent operated against the backend's CWD instead of the project workspace, breaking every test run — caught only because a specialist actually ran the cold-start journey end-to-end.
- An architectural root cause where one missing AbortController + missing Idempotency-Key in the request factory explained five visibly distinct bugs across three different specialists.

## Requirements

- **[Claude Code](https://docs.claude.com/claude-code)** — this is a Claude Code skill
- **Playwright MCP server** ([@playwright/mcp](https://github.com/anthropics/playwright-mcp)) — for driving the browser. Install via Claude Code's MCP settings.
- **Python 3.8+** — for the schema validator script
- **Optional but recommended:** the `browser_run_code_unsafe` Playwright MCP tool, for isolated `BrowserContext` per specialist (true parallelism without state interference). Without it, specialists run in a shared browser with documented degradation.

## Install

```bash
# Clone next to your other Claude Code skills
cd ~/.claude/skills
git clone https://github.com/test200000/web-app-testing-agent.git
```

Then start a new Claude Code conversation in any directory and the skill will auto-discover.

## Usage

In any directory, say something like:

> "Test the app at http://localhost:3000"

Or any of the trigger phrases:

- "find every bug in this site"
- "QA this app comprehensively"
- "use parallel agents to audit https://staging.example.com"
- "what features should this app have that it doesn't?"
- "find vulnerabilities in this dev server"

The skill will:

1. Verify the URL is reachable.
2. Ask you for any creds / sandbox confirmations / out-of-scope notes.
3. Run end-to-end. Total wall time depends on app size: small SPA ~30-60 min, large multi-tenant app 4+ hours. Token budget proportionate.
4. Open `./testing-reports/<timestamp>/report/report.html` in your browser when done.

## Architecture (8-phase pipeline)

```
Phase 0   Setup            (parent)         — output dir, manifest, MCP check
Phase 1   Cartography      (1 subagent)     — app fingerprint + specialist predictions
Phase 1.5 Prerequisites    (parent)         — batched user-question round
Phase 2   Charters         (parent)         — focused starting scope per specialist
Phase 3   Specialists      (13 in parallel) — self-driving, hypothesis-driven, E2E journeys
Phase 4   Convergence      (parent + script + Pass-2)
          ↳ Schema validate (programmatic — auto-recovers drift OR triggers re-dispatch)
          ↳ Dedup + contradiction detect → Verifier dispatch if needed
          ↳ Intelligence-share Pass-2 (default ON — typically surfaces 30-50% additional findings)
Phase 4.5 Chain Hunter     (1 subagent)     — composes findings into attack chains
Phase 4.7 Meta-Auditor     (1 subagent)     — grades coverage, may re-dispatch
Phase 5   Reporter         (1 subagent)     — produces .md / .html / .json / coverage / diff
```

Full architecture in [SKILL.md](SKILL.md).

## What this skill cannot do

This is **black-box** testing — even with optional repo access for static reconciliation, it does NOT instrument your code. It can't catch:

- Concurrency bugs requiring sub-millisecond timing
- Bugs that only manifest at production scale (real data volume, real traffic)
- Subtle transaction-isolation / eventual-consistency violations
- Performance regressions hidden inside algorithms that pass on test-size data
- Bugs requiring source-code instrumentation (mutation testing, etc.)
- Domain-specific logic bugs requiring deep knowledge of your business (the skill can flag *suspicious* logic but the user must verify domain-specific correctness)

Every report includes a `## Limitations` section that honestly enumerates what wasn't tested.

## File layout

```
web-app-testing-agent/
├── SKILL.md                         # The main skill instructions Claude reads
├── README.md                        # This file
├── LICENSE                          # Apache 2.0
├── CHANGELOG.md                     # Version history
├── CONTRIBUTING.md                  # How to contribute
├── .gitignore
├── references/                      # Long-form domain knowledge Claude loads on demand
│   ├── ELITE_TESTING_TAXONOMY.md    # The 22-category map of what world-class testers cover
│   ├── PLAYWRIGHT_MCP_PATTERNS.md   # MCP tool recipes + isolated context patterns
│   ├── SPECIALIST_ROSTER.md         # Long-form description of each of the 13 specialists
│   ├── ADVERSARIAL_CHAINS.md        # 17+ known cross-finding attack-chain patterns
│   └── EDGE_CASE_PLAYBOOK.md        # Full human-like edge-case heuristics catalog
├── templates/                       # Subagent prompt templates
│   ├── cartographer-prompt.md
│   ├── specialist-prompt-base.md    # Shared skeleton — all 13 specialists derive from this
│   ├── wanderer-prompt.md
│   ├── chain-hunter-prompt.md
│   ├── meta-auditor-prompt.md
│   ├── verifier-prompt.md
│   └── reporter-prompt.md
└── scripts/
    ├── validate_findings.py         # Programmatic schema validator for specialist outputs
    └── validate_and_decide.py       # Wrapper: validate + auto-decide proceed/re-dispatch
```

## Hard invariants the skill enforces

1. NEVER modify any file outside `./testing-reports/<timestamp>/`. Your repo is read-only.
2. NEVER write code-patch fixes. Proposed fixes are plain English targeting **root cause**, never symptom.
3. NEVER skip a phase to save time.
4. NEVER dispatch specialists sequentially when parallel is possible.
5. NEVER pretend to have tested what wasn't tested — Limitations sections are mandatory.
6. NEVER store user credentials on disk. Memory-only, passed inline to subagents.
7. NEVER claim "zero bugs" or any specific escape-rate guarantee.
8. NEVER rush. Depth > speed. Specialists stop on diminishing returns, not wall-clock time.
9. Charter is a starting menu, not a ceiling. Specialists extend into adjacencies.
10. Cartographer fingerprint is fallible. Specialists re-discover within their area.
11. Cartographer concerns are hypotheses to verify, not facts to propagate.

## Acknowledgements

Inspired by the structure of [Anthropic's superpowers](https://github.com/anthropics/superpowers) skill collection — particularly the dispatching-parallel-agents and subagent-driven-development patterns.

Built and battle-tested against the [Universal App Testing Agent v4](https://github.com/test200000/universal-app-testing-agent) — a meta-app whose own testing surface stress-tested this skill across four runs.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Issues and PRs welcome.

## License

Apache License 2.0 — see [LICENSE](LICENSE).
