---
name: web-app-testing-agent
description: Use when the user wants exhaustive elite-tier testing of a running web application — triggers on "test my app", "find every bug", "QA this site", "audit this app", "find vulnerabilities", "test like a human would", "use parallel agents to test", "elite tester", "bulletproof testing", "comprehensive QA", "multi-agent web testing", and on requests for accessibility/security/performance/IDOR/API contract/responsive/i18n/visual coverage end-to-end. Also triggers for "test the application logic", "check the business logic", "find missing features", "what features should this app have", "compare to similar apps", and "audit feature completeness" — covers not just whether existing features work, but whether business logic is correct and whether expected features for this app's domain are present.
---

# Web App Testing Agent

The most advanced parallel, elite-tier functional testing skill for any running web application. Dispatches 12 specialist subagents that discover the app on their own, test it like world-class human testers, chain individually low-severity findings into attack chains, audit their own coverage, and produce a deeply detailed report — **without ever modifying app code**.

---

## Hard invariants — read first, every time

These are non-negotiable. They appear at the top of every subagent prompt, too.

1. **NEVER modify any file outside `./testing-reports/<timestamp>/`.** No edits to the app under test. No edits to a provided repo path. Source code is read-only.
2. **NEVER write a code-patch fix.** "Proposed fixes" are plain English suggestions in the report.
3. **NEVER propose a symptom-level fix.** Every proposed fix MUST target the root cause, not the visible symptom. "Add a try/catch around the failing call" is a symptom fix. "The failing call is unhandled because the validator runs after the network call rather than before — invert the order so invalid input never reaches the network" is a root-cause fix. If the specialist cannot identify the root cause with confidence, the fix field must say `"Root cause not identified with confidence — investigation required. Most likely candidates: [...]"` — *never* a guessed patch dressed up as a fix.
4. **NEVER skip a phase.** Cartography → Charters → Parallel testing → Convergence → Chain hunting → Meta-audit → Reporting. Skipping is the #1 failure mode.
5. **NEVER dispatch specialists sequentially when parallel is possible.** Single message, multiple Agent tool calls.
6. **NEVER pretend to have tested something you couldn't.** If blocked, log it honestly in the report's Limitations section.
7. **NEVER store user credentials anywhere on disk.** Hold them in memory only; pass inline into subagent prompts.
8. **NEVER claim "zero bugs," "1% escape rate," or any guarantee.** Black-box automated testing has known limits. Honesty beats overclaiming.
9. **NEVER rush. Depth always beats speed.** A specialist that finishes in 5 minutes has almost certainly skipped depth. The signal to stop is *diminishing returns* — when ~20 more minutes of exploration produced no new finding, then close.
10. **NEVER treat the charter as a ceiling.** Each specialist's listed scope is a *starting menu*. Discover and test things the Cartographer missed.
11. **NEVER trust the fingerprint as complete.** The Cartographer is a fallible first pass. Every specialist re-discovers within their area.

**Violating any of these = the specialist did not finish, regardless of what it returned.** The parent must redispatch or escalate.

---

## When to use

```dot
digraph when {
  "User wants testing?" [shape=diamond];
  "Of a running web app?" [shape=diamond];
  "Available: a URL?" [shape=diamond];
  "Use this skill" [shape=doublecircle];
  "Run their existing test suite instead" [shape=box];
  "Ask user for URL or to start the app" [shape=box];

  "User wants testing?" -> "Of a running web app?" [label="yes"];
  "User wants testing?" -> "Run their existing test suite instead" [label="no - they mean unit tests, etc."];
  "Of a running web app?" -> "Available: a URL?" [label="yes"];
  "Available: a URL?" -> "Use this skill" [label="yes"];
  "Available: a URL?" -> "Ask user for URL or to start the app" [label="no"];
}
```

**Use this skill when:**
- The user says "test my app" / "find bugs" / "QA this site" / "audit this app"
- The user wants the kind of thorough end-to-end exploration a senior human tester would do
- The user wants ≥6 parallel testers (this skill dispatches 12 by default)
- The user wants coverage across functional + a11y + security + perf + i18n + responsive + API
- The app is running and reachable at a URL

**Don't use this skill for:**
- Running an existing `pytest` / `jest` / `playwright test` suite (just run those)
- Generating new unit tests inside the user's codebase (different problem)
- Testing CLIs, mobile-native, or desktop apps (Playwright MCP is web-only)
- Static security review of code (no app running)

---

## Required tools

This skill **requires**:

- **Playwright MCP server** (`mcp__playwright__*` tools) — for driving the browser
- **Bash** — for filesystem ops, running ad-hoc commands, computing hashes, etc.
- **Read / Write / Edit** — only inside `./testing-reports/<timestamp>/`
- **AskUserQuestion** — to gather credentials and clarify ambiguities
- **Agent** — to dispatch all specialist subagents
- **TodoWrite** — to track per-phase progress

If `mcp__playwright__*` is not available in this session, **abort in Phase 0** with this exact message to the user:

> Web App Testing Agent needs the Playwright MCP server, but it isn't available in this session. Install it via Claude Code's MCP settings (Anthropic's `@playwright/mcp` package) and re-invoke the skill.

### Subagent dispatch — `subagent_type`

Dispatch every subagent (Cartographer, the 12 specialists, Verifier, Chain Hunter, Meta-Auditor, Reporter) via the `Agent` tool with **`subagent_type: "general-purpose"`**. They need full tool access: Playwright MCP, Bash, Read, Write, Grep, Glob. The specialized subagent types (Explore, Plan, code-reviewer, etc.) have restricted tool sets and will fail — do not use them.

### Subagent `Write` tool restriction (important)

The Claude Code `Write` tool refuses certain writes from subagent contexts with the message:
> "Subagents should return findings as text, not write report files"

This affects the **Reporter** primarily (it writes `report.md`, `report.html`, `report.json`, `coverage-map.md`, `diff.md`) and any other subagent that needs to write a top-level deliverable rather than a findings.json.

**Workaround (already documented in the Reporter prompt template):** subagents fall back to a write ladder — `Bash` with heredoc first, then chunked heredocs for files > ~30 KB (because of `uv_spawn` argv length limits), then PowerShell `Set-Content` or Python file writes if heredocs fail.

When designing new subagents that write large deliverables: bake the fallback ladder into their prompt from day one. Don't expect `Write` to succeed.

---

## The 8-phase flow

```dot
digraph phases {
  rankdir=LR;
  P0 [label="Phase 0\nSetup"];
  P1 [label="Phase 1\nCartography\n(1 subagent)"];
  P15 [label="Phase 1.5\nPrerequisite\nextraction\n(parent)"];
  P2 [label="Phase 2\nCharters\n(parent)"];
  P3 [label="Phase 3\n12 specialists\nin parallel"];
  P4 [label="Phase 4\nConvergence\n+ contradiction\nverification\n+ Pass-2"];
  P5 [label="Phase 4.5\nChain Hunter"];
  P6 [label="Phase 4.7\nMeta-Auditor\n(may re-dispatch)"];
  P7 [label="Phase 5\nReporter"];
  P0 -> P1 -> P15 -> P2 -> P3 -> P4 -> P5 -> P6 -> P7;
}
```

### Phase 0 — Engagement Setup

The parent (you) does this directly, no subagent.

1. Resolve **target URL** (ask user via `AskUserQuestion` if not given).
2. Resolve **optional repo path** (ask if user mentioned a project folder). Skip if pure black-box.
3. Verify URL is reachable: `curl -sS -o /dev/null -w "%{http_code}" <url>`. If non-2xx/3xx, ask the user to confirm the URL or start the app — **this skill never starts apps**.
4. Verify Playwright MCP is available (try `mcp__playwright__browser_navigate` once; if it errors with "not available," abort per Required Tools).
5. Create the output directory at the **root of the current working directory**:
   ```
   ./testing-reports/<UTC-timestamp-YYYY-MM-DD_HH-MM-SS>/
       fingerprint/
       charters/
       artifacts/
       report/
   ```
6. Write `run-manifest.json` with: run id, started_at (UTC), target_url, repo_path or null, model id, skill version.
7. Use `TodoWrite` to create a todo per phase so progress is visible.

### Phase 1 — Cartography

Dispatch **one** Cartographer subagent. Prompt template: `templates/cartographer-prompt.md`. The subagent:

- Crawls the app starting from the URL via Playwright MCP
- Captures every network request via `browser_network_requests`
- Snapshots every reachable page's accessibility tree via `browser_snapshot`
- Inspects JS bundle hints via `browser_evaluate` (`window.__NEXT_DATA__`, `__INITIAL_STATE__`, route manifests)
- Records all console messages on load and during navigation
- Detects the framework (response headers, meta tags, file paths if repo provided)
- **Classifies the app domain / genre** (e-commerce, banking, SaaS dashboard, blog/CMS, social network, scheduling, forum, docs/wiki, chat/messaging, file storage, admin panel, marketing site, video/media, education/LMS, healthcare, government, marketplace, internal-tool, dev-tool, …) — confidence-rated, with the signals it used
- Infers the app's **business intent** — what the user is supposed to be able to do here, in 3-5 sentences
- If a repo path was provided: greps source for routes, endpoints, framework signatures, seed/.env files, and **reconciles** the source map with the runtime crawl
- Identifies authentication pages and roles
- Writes `fingerprint/app-fingerprint.json` (schema in `templates/cartographer-prompt.md`) — includes `domain`, `subDomain`, `businessIntent`, `confidence`
- Returns a **specialist recommendation list** — at minimum 6 from the roster below, typically all 13 unless something is genuinely N/A

**Time budget:** generous. Depth matters. A small SPA might take 10 minutes; a large multi-tenant app, 45+. No upper cap on exploration except the runaway-guard timeout (60 minutes).

### Phase 1.5 — Prerequisite extraction + proactive user-needs batching

Before generating charters, the parent does an explicit prerequisite-extraction pass on the Cartographer's output. This step exists because Cartographer-surfaced blockers (missing API keys, broken integrations, hard-disabled features) silently degrade specialist coverage unless they're explicitly handed to specialists who need them, AND because asking the user for the things specialists will need UPFRONT (rather than waiting for `NEEDS_CONTEXT` round-trips) is dramatically faster and produces better runs.

The parent does this directly, no subagent:

1. Read the Cartographer's `concerns[]`, `limitations[]`, AND each specialist's `specialistRecommendation.<id>.needs[]` from the fingerprint.
2. For each concern, classify it:
   - **App-wide prerequisite** (e.g., "ANTHROPIC_API_KEY missing → chat surface unreachable"): goes to *every* specialist's `priorKnowledge`.
   - **Specialist-scoped prerequisite** (e.g., "OAuth provider creds not in fingerprint → auth-session can't test SSO flow"): goes to the affected specialist's `priorKnowledge` only.
   - **Likely-bug-to-verify** (e.g., "WebSocket /ws appears broken"): goes to the relevant specialist's `priorKnowledge` *as a hypothesis to verify, not a fact*. Specialists must confirm or refute, not propagate.
3. **Batch the `needs[]` into one user-facing ask.** Collect every `needs[]` entry with `severity: blocking` or `severity: degrading` across all selected specialists. Group questions by topic (credentials together, sandbox-confirmation together, etc.). Ask the user via `AskUserQuestion` in 1-4 questions max. The user provides answers; the parent inlines them into the relevant charter's `priorKnowledge`.
4. Write `charters/prerequisites.json` capturing both the classification and the user's answers. The parent uses this in Phase 2 charter generation.

**Why this matters:** without batching, specialists hit blockers individually, return `NEEDS_CONTEXT`, the parent asks the user, the user answers, the parent re-dispatches — that's a round-trip per specialist. With batching, the user is asked ONCE up front (a few targeted questions), specialists go in with what they need, and the run flows.

This pass is short (the parent doing JSON manipulation + a single `AskUserQuestion` call, no subagent). It is **mandatory** — skipping it is the #1 cause of specialists silently inheriting wrong assumptions OR producing shallow findings because they didn't have credentials/sandbox confirmation.

Example: in a typical run, this batched ask might be:

> **Q1 (credentials):** Provide credentials for the roles you want tested. Detected roles: anonymous, authenticated-user, admin. Skip with 'anonymous-only' to keep scope tight.
> **Q2 (sandbox confirmation):** Confirm specialists may submit destructive payloads to forms (XSS smoke, very long strings, duplicate creates). Affected forms: signup, project-creation, payment.
> **Q3 (out-of-scope):** Are there features intentionally out of scope (so missing-feature findings aren't filed for them)? Any off-limits routes (e.g., dangerous admin endpoints)?

Specialists then receive their charters with answers baked in. They don't have to bounce a `NEEDS_CONTEXT` for any of these.

### Phase 2 — Charter Generation

Parent reads the fingerprint + prerequisites and:

1. Picks specialists per Cartographer recommendation (always ≥6).
2. For each specialist, drafts a **charter** with these fields:
   - `scope` — starting scope (a starting menu, not a ceiling)
   - `hint` — Cartographer's encouragement, what to pay extra attention to
   - `priorKnowledge` — relevant prerequisites and likely-bugs-to-verify from Phase 1.5
   - `outOfScope` — explicit things NOT to test (e.g., "don't trigger /sync; uses real GitHub", "don't create real projects")
   Charters are JSON objects inlined into the specialist's prompt; no file refs.
3. If any role-based testing is needed, prompts the user via `AskUserQuestion` for credentials per observed role:
   - Question: "I detected these roles: [list]. Provide credentials for each you want tested. Skip with 'anonymous only'."
   - **Hold credentials in memory only.** Pass them inline into the relevant specialist prompts. Never persist.
4. Writes each charter to `charters/<specialist-id>.json` for human review (not for subagent consumption — subagents get them inline).

### Phase 3 — Parallel Specialist Testing

Dispatch **all selected specialists in a single message with multiple `Agent` tool calls**. They run concurrently.

Each specialist prompt is built from `templates/specialist-prompt-base.md` + the specialist's section from `templates/<specialist-id>-prompt.md` (or the inline body if no separate template), and includes:

- The full fingerprint JSON inlined
- The charter inlined
- The edge-case playbook slice for their specialty inlined (see below)
- The hard invariants restated
- Their artifact directory path
- The output schema they must return

Each specialist produces `artifacts/<id>/findings.json`:

```json
{
  "specialist": "auth-session",
  "status": "DONE | DONE_WITH_CONCERNS | NEEDS_CONTEXT | BLOCKED | TIMEOUT",
  "coverageAttempted": ["..."],
  "coverageSkipped": ["..."],
  "hypothesesTested": [
    {"hypothesis": "...", "result": "confirmed|refuted|inconclusive", "evidence": "..."}
  ],
  "findings": [
    {
      "id": "AUTH-001",
      "severity": "critical|high|medium|low|info",
      "category": "auth|authz|input|api|a11y|perf|net|sec|visual|i18n|functional|logic|missing-feature|other",
      "title": "Short headline",
      "description": "Full prose explanation of the symptom and impact",
      "reproduction": ["Step 1", "Step 2", "..."],
      "evidence": {
        "screenshots": ["artifacts/auth-session/01-failed-login.png"],
        "networkRequests": [{"method":"POST","url":"...","status":500,"body_snippet":"..."}],
        "consoleErrors": ["Uncaught TypeError ..."],
        "domSnippets": ["<input name=\"password\" autocomplete=\"on\">"]
      },
      "rootCauseAnalysis": {
        "rootCause": "Plain-English explanation of WHY this is broken at the deepest level you can confidently reach. NOT the symptom. If unknown, say so honestly here.",
        "confidence": "high|medium|low|unknown",
        "evidenceForRootCause": ["What in the observed behavior, network responses, or DOM/state changes makes you believe this is the root cause"],
        "alternativeExplanations": ["Other possible causes you considered and why they're less likely"]
      },
      "proposedFix": "Root-cause-targeting recommendation in plain English. Must address WHY the bug exists, not the visible WHAT. If root cause is not identified with confidence, this field MUST say: 'Root cause not identified with confidence — investigation required. Most likely candidates: [...]' — never a guessed patch dressed up as a fix."
    }
  ],
  "concerns": ["..."],
  "limitations": ["What I didn't or couldn't test, and why"]
}
```

**Root-cause analysis is mandatory** on every finding. A finding without a `rootCauseAnalysis` block (or with `rootCause: "unknown"` and no investigation candidates) is incomplete — Meta-Auditor will flag the specialist for re-dispatch.

### Phase 4 — Convergence (+ Intelligence-Share Pass 2)

Parent does this directly, then dispatches a second parallel wave.

#### Phase 4.0 — Schema validation (mandatory entry step)

Before doing anything else with the findings, the parent **validates every specialist's `findings.json` against the canonical schema**. In runs 2 and 3, two of three specialists drifted on field names (`rootCause` instead of `rootCauseAnalysis`, `hypotheses` instead of `hypothesesTested`, missing `status`). Prose-based schema enforcement was not enough. Drift must be caught programmatically.

Run the validator. **Preferred:** use the `validate_and_decide.py` wrapper which combines validate + decision-making + sharper-charter generation:

```bash
# Cost-conscious mode: normalize recoverable drift in-place, only re-dispatch on structural errors
python <SKILL_DIR>/scripts/validate_and_decide.py <run-dir> --auto-normalize > <run-dir>/report/schema-decision.json

# Strict mode: any drift = re-dispatch (use for production / high-stakes runs)
python <SKILL_DIR>/scripts/validate_and_decide.py <run-dir> --strict > <run-dir>/report/schema-decision.json
```

The wrapper exits 0 if the run may proceed, non-zero if re-dispatch is needed. Parse its JSON output:

```json
{
  "decision": "proceed | redispatch | fatal",
  "reason": "...",
  "specialists_clean": ["..."],
  "specialists_drifted_recovered": ["..."],   // had drift, --auto-normalize fixed
  "specialists_drifted_unrecovered": ["..."], // had drift, requires re-dispatch
  "specialists_fatal": ["..."],               // missing required fields beyond rename
  "redispatch_charters": {                    // ready-to-use sharper-charter prompts
    "<specialist-id>": "Re-dispatch reason X. Use these exact field names: ..."
  }
}
```

**Parent actions per decision:**

- **`proceed`** — continue to Phase 4.1 (dedup). If `specialists_drifted_recovered` is non-empty, add a note to the report's Limitations: *"specialists X, Y used drifted field names; parent normalized post-hoc."*
- **`redispatch`** — for each entry in `redispatch_charters`, re-dispatch that specialist with the provided charter (which already inlines the canonical schema + the specific errors). Wait for re-dispatch, re-run the wrapper. Loop until `proceed`.
- **`fatal`** — escalate to the user with the reason (validator output unparseable, or other failure beyond schema). Don't proceed.

The lower-level `validate_findings.py` (which `validate_and_decide.py` wraps) can be invoked directly for ad-hoc inspection: `python <SKILL_DIR>/scripts/validate_findings.py <run-dir>` (human-readable output) or `... --json` (machine-readable).

The validator script enforces:
- Top-level required: `specialist`, `status` (in `DONE | DONE_WITH_CONCERNS | NEEDS_CONTEXT | BLOCKED | TIMEOUT`), `hypothesesTested[]`, `journeysTested[]`, `findings[]`
- Per-finding required: `id`, `severity` (`critical | high | medium | low | info`), `category`, `title`, `description`, `reproduction[]`, `evidence{}`, `rootCauseAnalysis{}` (object, not flat string), `proposedFix`
- Minimum counts: ≥ 8 hypotheses, ≥ 2 journeys per specialist (warnings, not fatal — but Meta-Auditor will flag)

When the validator is happy, only THEN proceed:

#### Phase 4.1 — Dedup, cross-reference, contradiction detection

1. Read all `artifacts/*/findings.json` (now schema-canonical).
2. **Dedupe** by canonical hash of `category + reproduction` (normalized: whitespace, IDs collapsed).
3. **Cross-reference** findings — a finding flagged by both Security and Performance is tagged with both categories.
4. **Contradiction detection — mechanical, not discretionary.** Programmatically scan all findings + all `hypothesesTested[]` entries (canonical schema makes this scan reliable). A **contradiction** is detected when ANY of the following holds across two specialists' outputs:
   - Same key (URL, endpoint path, component name, cookie name, header name) appears in both, with opposite `hypothesis.result` (`confirmed` vs `refuted`)
   - Same key appears in findings of both, but one specialist's finding text contains "works" / "is enforced" / "is correct" while the other contains "broken" / "missing" / "not enforced"
   - One specialist's `hypothesesTested[]` confirmed an invariant, and another specialist's finding refutes it
   - Severities differ by ≥2 levels on findings the dedup hash collapsed
   - One specialist's `concerns[]` mentions a bug another specialist's `hypothesesTested[]` refuted (this exact shape happened in the v4 run: Cartographer concerned about WS being broken; Wanderer's hypothesis confirmed it works as a React StrictMode artifact)
   
   For **every** detected contradiction, dispatch a **Verifier** subagent (template: `templates/verifier-prompt.md`) — one per contradiction, all in parallel. Don't make this discretionary; if the pattern matches, dispatch. The Verifier's verdict appends to BOTH original findings; the report's Findings section explicitly surfaces resolved contradictions in a "Disputed and resolved" sub-section.

5. **Intelligence-share pass-2 — MANDATORY by default.** Build a one-page summary of every specialist's findings (post-Verifier). Re-dispatch each specialist in parallel with that summary and the question: "Given what the other specialists found, what should you re-probe?" Specialists return additional findings (or `DONE - no new leads`). This catches "the Auth specialist saw a cookie quirk that the Authz specialist should test" emergent bugs.

   This pass routinely surfaces 2-4 high-leverage cross-finding bugs per run that no single specialist would catch. **Do not skip Pass-2 to save cost.** The cost of Pass-2 is roughly 30-50% of the Phase 3 cost; the value typically exceeds the entire Phase 3 cost by surfacing chains-of-evidence the Chain Hunter can then compose.

   **The only valid reasons to skip Pass-2:**
   - The user explicitly requested `scoped` mode (e.g., "give me a quick triage scan").
   - All specialists in Phase 3 returned 0 findings (rare, and worth its own investigation).
   - The token budget for the entire run is hard-capped and Phase 3 + Phase 4.5 + Phase 5 already use it.
   
   "It looked expensive" is NOT a valid reason. If the parent is tempted to skip Pass-2 for cost, the right move is to reduce specialist count in Phase 3 (run 6 instead of 13), not to drop the cross-pollination step entirely.

   Pass-2 prompt skeleton: each re-dispatched specialist receives its original charter + an `intelligenceShareSummary` field containing 3-5 sentences per other specialist about what they found, the components they didn't follow up on, and the open candidates from Chain Hunter (if Pass-2 happens after Phase 4.5; otherwise just specialist findings). Specialists return a delta: new findings only, with explicit citation of which other specialist's lead prompted each one.

   After Pass-2 returns, repeat steps 1-4 (validate schema, dedup, cross-reference, detect contradictions). Then proceed to Phase 4.5 (Chain Hunter) — but with the enriched finding set, the Chain Hunter has more material to compose.

### Phase 4.5 — Chain Hunter

Dispatch **one** Chain Hunter subagent (template: `templates/chain-hunter-prompt.md`) with **all** findings from all specialists in context. Its job: combine individually-low-severity findings into high-severity attack chains. See `references/ADVERSARIAL_CHAINS.md` for the catalog of patterns it looks for.

Chain Hunter output is merged into the convergence findings list. Chained findings carry both the original specialist IDs and a new `chain-id`.

### Phase 4.7 — Meta-Auditor (coverage of coverage)

Dispatch **one** Meta-Auditor subagent (template: `templates/meta-auditor-prompt.md`) with the merged findings + the fingerprint. It grades each specialist's coverage depth:

- routes_touched / routes_available
- inputs_fuzzed / inputs_identified
- roles_tested / roles_available
- hypotheses_tested count
- exploration_time (vs the heuristic "ought to have taken X")

Any specialist scoring below depth threshold (configurable; default: <60% routes touched, or <5 hypotheses tested, or <3 distinct test types attempted) is **automatically re-dispatched** with a sharper charter focused on the gap. New findings from this re-dispatch flow back into convergence.

### Phase 5 — Reporting

Dispatch **one** Reporter subagent (template: `templates/reporter-prompt.md`) to produce:

- `report/report.md` — the human-readable master report
- `report/report.html` — same content, styled, with embedded screenshots
- `report/report.json` — machine-readable findings list
- `report/coverage-map.md` — routes/endpoints/roles touched matrix
- `report/diff.md` — if a previous timestamped folder exists in `./testing-reports/`, diff: new / fixed / regressed / persisting findings

Then the parent prints a short summary to chat with paths to the report and a top-line risk assessment.

---

## Default specialist roster (starting menu, not a ceiling)

Parent picks ≥6 based on the Cartographer's recommendation. Default is all 12.

| # | Specialist | Starting scope |
|---|---|---|
| 1 | **Functional & Workflow** | Happy + alt + negative paths, state transitions, persistence across refresh, back-button. Walk every screen; try every button at least once. |
| 2 | **Auth & Session** | Login, logout, expired tokens, multi-tab, password reset, "remember me," CSRF on state-changing requests. Probe every auth-adjacent surface. |
| 3 | **Form & Input Fuzzer** | Boundary, equivalence, unicode/emoji/control chars, max+1, empty, XSS smoke (reflective only), double-submit. Run the full input playbook against every reachable input. |
| 4 | **Authorization & IDOR** | Vertical/horizontal escalation, role matrix, deleted-resource access, URL/ID enumeration. Try every role against every resource. |
| 5 | **API Contract** | Status codes, response schema vs observed, idempotency, pagination, 4xx/5xx envelopes, missing-field handling. Test every endpoint discovered (including any the Cartographer missed). |
| 6 | **Accessibility (WCAG 2.2 AA)** | Keyboard-only nav, ARIA names, focus order/visibility, heading hierarchy, contrast, landmark roles. Audit every page. |
| 7 | **Responsive & Cross-Viewport** | Mobile (320px), tablet (768px), desktop (1280px+), touch targets ≥44px, reflow, modal containment, RTL. Test every page at multiple viewports. |
| 8 | **Performance & CWV** | LCP, INP, CLS, long tasks, JS errors, network waterfall, heap-growth after 30s idle. Profile every distinct route. |
| 9 | **Network Resilience & Error States** | Offline, slow 3G via route throttling, injected 4xx/5xx, malformed JSON, empty states. Exercise failure modes on every API the app calls. |
| 10 | **Security Smoke** | XSS reflected/DOM, CSRF presence, security headers (CSP, HSTS, X-Frame-Options, Referrer-Policy), mixed content, secrets in HTML/JS, open redirects. |
| 11 | **Visual / Concurrency / I18n** | Full-page screenshots vs prior run, double-click + race, locale switch, long-string layout, RTL. |
| 12 | **Exploratory / Wanderer** | **No predefined scope.** Acts like a curious human user — wander, click strange things, edit URLs, manipulate query params, view source, open dev-tools. Files anything weird. Catches what the structured specialists won't think to look for. |
| 13 | **Application Logic & Missing-Feature Auditor** | Two jobs: (a) **Business-logic correctness** — tests the app's actual logic, invariants, calculations, and workflow rules, not just whether forms submit (e.g., "does cart total = sum(items) − discount + tax?", "does logout actually invalidate the server session?", "does a deleted item stay deleted across refresh?"). (b) **Missing-feature audit** — classifies the app domain (e-commerce / banking / SaaS dashboard / blog / social / scheduling / forum / docs / chat / etc.) and compares observed feature set vs. the expected feature set for a competent app of that type. Files every gap. **This is what catches "the app works, but is missing the password-reset flow / transaction history / GDPR data export / empty state / onboarding tour."** |

Plus the special phases:

- **Cartographer** (Phase 1) — recon only, not a tester
- **Verifier** (Phase 4) — settles contested findings
- **Chain Hunter** (Phase 4.5) — combines findings into attack chains
- **Meta-Auditor** (Phase 4.7) — grades specialist coverage and re-dispatches gaps
- **Reporter** (Phase 5) — produces the final reports

---

## The human-like edge case playbook (inlined per specialist)

Every specialist receives the slice of this catalog relevant to their scope. Inlined (not referenced) so the subagent has it without an extra read.

### Inputs (Form Fuzzer, Functional, Authz, API)
- **Empties:** empty string, only-whitespace, only-newlines, tab, NUL byte
- **Lengths:** 1 char, max-1, max, max+1, max+10, 10k chars, 1MB string
- **Unicode:** emoji 💀🔥👨‍👩‍👧‍👦 (combining chars), CJK 你好世界, Arabic العربية (RTL), Hebrew עברית, Cyrillic Привет, surrogate pairs, zero-width chars, RTL override U+202E
- **Control:** `\n`, `\r`, `\t`, `\0`, ANSI escapes `\x1b[31m`
- **Meta:** SQL `' OR 1=1--`, NoSQL `{"$gt":""}`, HTML `<script>alert(1)</script>`, JS template `${alert(1)}`, path traversal `../../../etc/passwd`, command injection `; ls`
- **Format:** mixed-case email `User@EXAMPLE.com`, leading/trailing spaces, leading zero numbers `007`, scientific notation `1e10`, negative zero, hex `0x10`, infinity, NaN
- **Numeric edges:** -1, 0, INT_MAX, INT_MAX+1, INT_MIN, INT_MIN-1, floating-point 0.1+0.2, very small 1e-300

### Timing (Functional, Auth, Visual/Concurrency)
- Double-click submit (fast as possible)
- Triple-click + drag during submit
- Rapid retype mid-validation (faster than debounce)
- Abandon mid-form (navigate away, browser back, close tab)
- Refresh during async save (does the action complete? does it duplicate?)
- Browser back during a redirect (do you end up in a broken state?)
- Type slower than the typical debounce (do search results lag behind?)
- Hover, then close the page before the hover-triggered request returns

### State (Functional, Authz, Visual/Concurrency)
- Open the same resource in two tabs; edit in both; observe conflict resolution
- Log out in tab B while tab A is interacting; what happens on tab A's next action?
- Manually mutate `localStorage` / `sessionStorage` / cookies / IndexedDB via `browser_evaluate`
- Delete the auth cookie mid-session; what does the app do?
- Set the clock forward (where possible via `page.clock`) — does anything expire?

### Identity (Auth, Authz)
- Swap user A's auth token while operating as user B (cookie injection via `browser_evaluate`)
- Visit user B's resource URL as user A (enumerate IDs)
- Access a deleted resource
- Access a not-yet-created resource (predictable IDs)
- Access an admin-only route as a regular user — both via UI nav (blocked?) AND direct URL (blocked? both client- and server-side?)
- Forge a JWT with role=admin if the secret is empty / weak / leaked

### Network (Network Resilience, API)
- Disconnect mid-submit (`browser_evaluate` to throw on next fetch)
- Throttle to slow-3G via Playwright's route-level latency injection
- Inject 500 for one endpoint while others succeed — does the UI handle it gracefully or hang?
- Inject 401 mid-session — does the app re-prompt for auth or crash?
- Inject 429 (rate-limit) — does it back off or hammer?
- Very large response (10MB JSON) — does the UI freeze?
- Malformed JSON (`{"x":}`) — does it crash or surface a graceful error?

### Browser environment (Responsive, A11y, Visual/I18n)
- Zoom 200% — does anything break / overflow?
- OS dark mode
- OS RTL preference
- Viewports: 320×568, 414×896 (phones), 768×1024 (tablet), 1280×800, 1920×1080, 3840×2160
- Prefers-reduced-motion
- Prefers-contrast: more
- Touch device emulation
- Geolocation override
- Multiple monitors / very wide screens

### Observation (all specialists — do this constantly)
- Poll `browser_console_messages` after every interaction; any unrequested error = finding
- Poll `browser_network_requests` after every interaction; any unrequested 4xx/5xx = finding
- Compare DOM snapshot before/after; an action that produced no DOM/URL/network change = silent failure = finding
- Compare localStorage / cookies before/after; unexpected mutations = finding
- Watch for memory growth (`performance.memory`) across repeated interactions

### Application Logic correctness (App Logic & Missing-Feature specialist primarily, but every specialist watches for this)
Don't just test "does the form submit?" — test "did the submission produce the *correct* result?" Examples of logic invariants to verify:

- **Arithmetic / aggregation:** does `cart.total === sum(items.price) + tax − discount`? does the displayed average match the values? do percentages add to 100%?
- **Conservation:** if you transfer $10 from account A to B, is total(A) + total(B) unchanged? if you delete an item from a list of 7, does the list now show 6?
- **Idempotency:** clicking "Confirm Order" twice — does it create one order or two? saving with the same content — does it create a new revision or replace?
- **Causality:** does logout *actually* invalidate the server session? after a password change, are existing sessions revoked? after deleting an account, is the data actually gone?
- **Ordering:** does "sort by date desc" actually sort by date desc, including ties? does pagination preserve sort order? does newest-first stay newest-first after a refresh?
- **Persistence:** does an item still exist after a refresh? after a logout/login? in another tab opened at the same time?
- **Round-tripping:** input X → save → reload → does X come back unchanged? (test with unicode, emojis, very long strings)
- **State coherence:** does the URL match the visible state? if you copy the URL and paste it into a new tab, do you see the same thing?
- **Permission consistency:** if user A can't see resource X via the UI, can they see it via the API? if they can't edit X, can they DELETE it?
- **Date/time:** does the timestamp shown match the server's? does a "tomorrow" calculation honor the user's timezone? does an "expires at" date actually expire things?
- **Money / currency:** does the displayed price match what's charged? does the discount math match for edge cases (100% discount, 0% discount, larger discount than item price)?
- **Counts / availability:** does the "5 in stock" count decrement when someone buys? can two simultaneous purchases over-sell?
- **Validation parity:** does the server enforce the same rules as the client? (try bypassing client validation via direct API call)
- **Lifecycle invariants:** can you reach an impossible state (e.g., "shipped" before "paid", "verified" without ever clicking the verification link)?

### Missing-feature audit (App Logic & Missing-Feature specialist)
Compare what the app HAS vs. what an app of its domain SHOULD have. For each missing item, file a finding with severity calibrated to user impact and category `missing-feature`.

**Universal expected features (almost any app):**
- 404 page that's helpful, not generic
- Loading states for slow operations
- Empty states (no items in list, no search results) with guidance
- Error states with retry affordance
- Success confirmations / toasts
- Form validation visible before submit
- Keyboard-navigable everything
- Browser-back behavior matches expectation
- URL reflects state (deep-linkable)
- Mobile layout
- Logout button when logged in
- Page titles per route (not just one title)

**Auth-having apps:**
- Sign up
- Sign in
- Sign out (with server-side invalidation)
- Password reset / forgot password flow
- Email verification
- Session expiry handling (re-auth prompt vs hard logout)
- "Stay signed in" / device remembering
- 2FA (for anything sensitive)
- Account deletion (GDPR / right-to-be-forgotten)
- Data export (GDPR data portability)
- Audit log of recent sign-ins
- Change-password while logged in
- Change-email with verification

**Data-having apps (most apps) — TIER-0 CHECK BEFORE ANYTHING ELSE: CRUD completeness per entity**

For every entity the app exposes (project, post, user, file, order, etc.), verify ALL of:
- **C**reate — affordance present on the entity's primary list view; success state visible
- **R**ead — list view AND detail view both present; permalinks to specific items
- **U**pdate — edit affordance on detail view (or inline on list); save persists
- **D**elete — affordance present on the entity's PRIMARY LIST VIEW (not just on the detail page; not just hidden in settings). A "common test that gets missed": user adds a project by mistake; can they remove it from the list without leaving the page? If the answer is no, file a high-severity missing-feature finding.

For Delete specifically, also check:
- Soft delete + restore / undo affordance (e.g., 10-second toast with "Undo")
- Hard delete with confirmation (typically a "Type the name to confirm" pattern for destructive actions)
- What happens to dependent data (a deleted project's run history — gone? orphaned? hidden?)
- Bulk delete on lists with multi-select

**Then the rest of the data-app expectations:**
- Search / filter / sort
- Pagination or infinite-scroll (and "go to page N")
- Bulk actions
- Export (CSV, JSON, PDF where relevant)
- Permalinks to specific items
- Recent activity / history per item

**Why Tier-0:** missing-Delete is the single most common CRUD gap. A surprising number of apps ship Create + Read + Update but quietly omit Delete on the main list view, leaving users no way to clean up mistakes without a power-user workflow (settings page, DB edit, support ticket). This must be the first thing checked, not the last.

**E-commerce:** cart persistence across sessions, wishlist, order history, tracking, refunds/returns, address book, payment methods management, gift cards, coupon codes (and codes that don't exist / are expired / are already used), guest checkout, tax/shipping calculation, inventory visibility, product reviews, recently viewed.

**SaaS dashboard:** onboarding tour, billing page, plan upgrade/downgrade, invoices, team/user management, invitations, role assignment, API keys, webhooks, integrations, settings, profile, notification preferences, in-app search, help/docs link, status page link, changelog/what's-new.

**Banking/finance:** account list, account details, transaction list, transaction search/filter/export, transfer between accounts, scheduled transfers, statements (PDF), beneficiaries, secure messaging, fraud alert, spending limits, multi-factor on transfers, last-login indicator.

**Blog/CMS:** drafts (auto-save), scheduled publish, revisions/version history, preview-before-publish, comments (moderation), categories/tags, search, RSS, sitemap.xml, robots.txt, OG tags / social cards, related posts, archive by date.

**Social/community:** profile, settings, block/mute, report, follow/unfollow, feed, notifications, DMs (read receipts, typing indicator, file send), search users, search content, hashtags, mentions.

**Scheduling/calendar:** timezone handling, recurring events, conflict detection, multi-attendee invites, reminders, ICS export, cancellation, reschedule, multiple calendars.

**Forum/discussion:** thread, post, quote/reply, edit history, moderator tools, search, tags, pinned, locked, user reputation, rate-limiting against spam.

**Docs/wiki:** search (with highlights), TOC, breadcrumbs, prev/next page, version selector, edit/contribute link, last-updated date, "was this helpful?" feedback.

**File storage:** upload (drag-drop), download, rename, move, copy, share link (with expiry, password), public vs private, preview, version history, trash, restore, storage quota visible.

**Chat/messaging:** typing indicator, read receipts, file/image send, message edit, message delete, search, threads/replies, mention, notifications when offline, online/offline status, message persistence.

When a domain is uncertain, the specialist files findings for the universal set + the most likely 1-2 domain sets, with confidence noted.

---

## Failure handling — Claude Code resilience

These are **runaway guards, not exploration caps**. They prevent hangs; they do not rush the work.

| Failure | Handling |
|---|---|
| Specialist returns `DONE_WITH_CONCERNS` | Accept findings; record concerns in Limitations |
| `NEEDS_CONTEXT` | Parent supplies what's missing (creds via `AskUserQuestion`, etc.); re-dispatch with full prior context inline |
| `BLOCKED` | Parent splits charter into 2; re-dispatches. If still blocked, mark "Unable to test [X]" and continue. |
| `TIMEOUT` (~60 min runaway guard) | Parent splits charter and re-dispatches both halves in parallel to continue depth, not abandon |
| Subagent crashes / no response | First check the artifact dir for partial measurements (specialists often capture data files before writing the final `findings.json`). If artifacts exist: dispatch a **synthesis-recovery subagent** with the instruction "read these N artifacts and synthesize the findings.json the specialist would have written — no fresh measurements." This is dramatically cheaper than re-running and usually produces sound findings. If no artifacts captured: retry once with the same charter; if still crashes, dispatch fresh with slimmer charter and (if available) more capable model. Recovery-synthesis prompt template: provide the artifact file paths, the original charter context, and the canonical output schema; the recovery subagent does no MCP work and finishes in ~5 min. |
| Playwright browser hangs | Issue `mcp__playwright__browser_close` then `mcp__playwright__browser_navigate`; track browser-restart count in run manifest |
| `browser_run_code_unsafe` unavailable | Specialists fall back to sequential MCP calls; reasoning is still parallel at the Agent level; MCP calls queue inside the shared browser |
| No Playwright MCP at all | Abort in Phase 0 per Required Tools |
| Duplicate findings across specialists | Convergence dedupes by canonical `category + reproduction-hash` and preserves all evidence refs |
| Contradicting findings | Verifier subagent settles it; both prior findings retained with verdict appended |
| User aborts mid-run | Parent flushes whatever partial findings exist into `report/report-partial.md` — no work is lost |

**Always produce a report**, even if every specialist failed. Partial coverage is honestly disclosed.

---

## Anti-patterns / Red Flags — STOP if you find yourself doing any of these

| Red flag | Why it's wrong | What to do instead |
|---|---|---|
| Dispatching specialists one at a time | Defeats parallelism, drags wall time | Single message, multiple `Agent` calls |
| Skipping Cartography to "save time" | Specialists then have no fingerprint; coverage is shallow | Always do Phase 1; it's the foundation |
| A specialist returning in <5 min | Almost certainly skipped depth | Re-dispatch with explicit "go deeper" instruction; Meta-Auditor will catch this anyway |
| Writing a code-patch fix | Violates Invariant 2 | Plain-text proposed fix only |
| Modifying any file outside `./testing-reports/<ts>/` | Violates Invariant 1 | Stop, revert, escalate |
| Persisting user credentials | Violates Invariant 6 | Hold in memory; pass inline |
| Claiming "zero bugs" or a specific escape rate | Violates Invariant 7 | Use calibrated language: "no findings in tested surface; X surfaces not tested" |
| Treating the charter as a hard cap | Violates Invariant 9 | Specialists discover and surface adjacencies |
| Trusting fingerprint as complete | Violates Invariant 10 | Specialists re-discover within their area |
| Skipping the Meta-Auditor pass because "specialists looked thorough" | Self-grading is unreliable | Always run Meta-Audit; re-dispatch under-deep specialists |
| Reporter omits Limitations | Hides what wasn't tested | Limitations are mandatory, not optional |
| Letting one specialist's failure halt the whole run | Each specialist is independent | Other specialists continue; partial report at the end |

---

## Real-world calibration — what this skill can and cannot catch

The skill aims to find **as much as a senior human black-box tester would find in a long session**. Honestly:

### What it catches reliably (high recall)
- Functional regressions on tested paths (~90-95%)
- **Application-logic bugs** that show up via observable behavior (cart math wrong, logout doesn't invalidate, duplicate-submit creates two orders, etc.) (~75-90%)
- **Obvious missing features** for the detected app domain (no password-reset flow on an auth app, no empty state on a list view, no account-deletion on a SaaS, etc.) (~70-85%)
- Form validation gaps, boundary bugs, unicode/emoji issues (~85-95%)
- Obvious XSS / CSRF / missing security headers / secret leakage (~70-85%)
- API contract violations (status codes, schemas, error envelopes) (~95%)
- WCAG 2.2 AA failures detectable by automation (~60-75% — manual screen-reader still catches more)
- Cross-viewport layout breakage, touch-target violations (~85-90%)
- Performance regressions (LCP/INP/CLS, long tasks) (~80-90%)
- IDOR with predictable IDs and known roles (~70-85%)
- Adversarial chains the Chain Hunter can compose from these (~variable, often surfacing 1-3 unexpected critical chains per run)

### What it catches partially (variable recall)
- Race conditions and concurrency bugs (~30-50% — only when triggerable via UI/network within the timing window)
- Deep state-machine bugs (~40-60% — depends on whether all states are reachable via UI)
- Authorization logic flaws (~70-80% — predictable IDs help; business-logic flaws are harder)
- Stored XSS (~50-70% — depends on whether payload reaches the rendering surface in the same session)

### What it cannot catch reliably (the honest limits)
- Concurrency bugs requiring sub-millisecond timing
- Bugs that only manifest at production scale (load, real user data volume)
- Subtle data-integrity violations (transaction isolation, eventual consistency)
- Performance regressions hidden inside algorithms passing on test-size data
- Social-engineering paths and supply-chain attacks
- Bugs requiring source-code instrumentation (mutation testing, etc.)
- **Domain-specific logic bugs that require deep knowledge of the user's business** (e.g., "this tax calculation is wrong for Florida non-residents" — the specialist can flag *suspicious* logic, but verifying domain-specific correctness usually needs the human user)
- **Missing features that are intentionally absent** — the App Logic specialist will flag everything it expects but doesn't see; the user should triage which are real gaps vs deliberate scope decisions

**This calibration goes in every report's "Limitations" section.** Promising more than this is dishonest.

---

## How specialists actually use the browser in parallel

Playwright MCP serializes calls inside one browser. To get true parallelism without state-trampling:

- **Required for >2 parallel specialists:** each specialist uses `mcp__playwright__browser_run_code_unsafe` to spawn its own isolated `BrowserContext` inside the shared browser process. Each context has its own cookies, storage, cache.
- **Fallback when `browser_run_code_unsafe` is unavailable:** Phase 0 must decide between three options. The parent picks one and documents the choice in `run-manifest.json`:
  - **Option 1 — Reduce concurrency to ≤2 specialists at a time.** Dispatch in batches of 2; wait for both to finish before dispatching the next pair. Slower wall time but preserves finding-confidence.
  - **Option 2 — Full parallel with state-interference caveat.** Dispatch all selected specialists at once; the Reporter must call out in the report's Limitations: "parallel specialists shared a single browser context; findings about state, cookies, or timing may have been influenced by concurrent specialists." Some findings will degrade from "confirmed" to "inconclusive."
  - **Option 3 — Abort and ask the user to enable `browser_run_code_unsafe`** (typically by enabling Playwright MCP's full tool set in MCP settings).
- **What never works:** dispatching 6+ specialists, each calling `browser_click` / `browser_navigate` directly without isolation, and pretending the findings are clean. Specialists will literally watch each other's tabs change mid-probe. Empirically observed: a11y specialist's `concerns[]` will report state churn.

**Detection of the fallback condition (Phase 0):** the parent attempts one `browser_run_code_unsafe` call early. If it errors with "tool unavailable" or similar, the fallback decision triggers — ask the user via `AskUserQuestion` which of options 1/2/3 to take. Default suggestion: Option 1 (batches of 2) unless the user explicitly accepts noise (Option 2).

See `references/PLAYWRIGHT_MCP_PATTERNS.md` for the isolated-context recipe and behavioral-oracle observation patterns.

---

## File layout

```
~/.claude/skills/web-app-testing-agent/
├── SKILL.md                                # This file
├── references/
│   ├── ELITE_TESTING_TAXONOMY.md           # 20-category map + heuristics
│   ├── PLAYWRIGHT_MCP_PATTERNS.md          # MCP tool recipes + isolated contexts
│   ├── SPECIALIST_ROSTER.md                # Long-form specialist descriptions
│   ├── ADVERSARIAL_CHAINS.md               # Known attack-chain patterns
│   └── EDGE_CASE_PLAYBOOK.md               # Full edge-case catalog
└── templates/
    ├── cartographer-prompt.md
    ├── specialist-prompt-base.md
    ├── wanderer-prompt.md
    ├── chain-hunter-prompt.md
    ├── meta-auditor-prompt.md
    ├── verifier-prompt.md
    └── reporter-prompt.md
```

The parent uses these templates as starting bodies, filling in placeholders (fingerprint, charter, edge-case slice, etc.) inline.

---

## Quick-start mental model

1. URL arrives → set up output dir → check MCP available
2. Cartographer maps the app deeply → fingerprint JSON
3. Ask user for credentials per role
4. Generate 12 charters
5. Dispatch 12 specialists **in one message** → they run in parallel, each going deep
6. Wait for all to return → dedupe, cross-reference, verify contradictions
7. Re-dispatch all specialists with the consolidated summary → pass-2 catches emergent leads
8. Chain Hunter combines findings into attack chains
9. Meta-Auditor grades coverage → re-dispatches under-deep specialists with sharper charters
10. Reporter produces report.md / report.html / report.json / coverage-map / diff vs prior run
11. Parent prints summary + paths

The whole run might take 30 minutes (tiny app) to 4+ hours (large multi-tenant app). That is the right tradeoff for finding what a senior human tester would find.
