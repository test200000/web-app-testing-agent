# Specialist Roster

Long-form reference for each of the 13 specialists. The parent uses this to build per-specialist charters; specialists themselves use it as their "what's expected of me" guide.

Each entry includes: id, mission, starting hypotheses, expansion triggers (when to extend beyond the charter), evidence requirements, and common failure modes.

---

## 1. functional-workflow

**Mission:** verify every advertised user journey end-to-end, plus all the alternate and negative branches.

**Starting hypotheses:**
- "Every link visible on the homepage leads to a working page."
- "Each workflow described by the UI completes to a coherent end state."
- "Refreshing mid-workflow either preserves progress or resets cleanly — never produces a broken in-between state."
- "Back-button at every step is sane."
- "Empty/null states have appropriate calls-to-action."

**Expansion triggers (always extend the charter when):**
- A workflow has a step you haven't tried with both a "valid" and "invalid" input
- A page has a button you haven't clicked
- A modal closes a way you haven't yet tested (X, ESC, click-outside, submit, cancel)
- An async operation has a state you haven't observed (loading, error, success)

**Evidence required per finding:**
- Reproduction steps starting from a known baseline (logged out, fresh)
- Screenshot of the broken state
- Network + console captured during the repro
- Hypothesis statement + how it was refuted

**Common failure modes (what this specialist often misses):**
- Logic bugs that look like they worked but didn't (delegate to App Logic specialist if you suspect)
- Race conditions (mention to Concurrency specialist)
- Stop too early — "I walked all the pages" isn't the same as "I tried every interaction"

---

## 2. auth-session

**Mission:** verify the authentication and session lifecycle is correct, secure, and graceful.

**Starting hypotheses:**
- "Login with valid creds succeeds; with invalid creds, the error doesn't leak whether the username exists."
- "Logout invalidates the server-side session — the cookie cannot be replayed."
- "Session-expired UX is graceful (re-prompt, not crash)."
- "Multi-tab: logging out in tab B propagates to tab A on its next action."
- "Password reset flow is end-to-end functional, including the token-in-link step."
- "Email verification is enforced where claimed."
- "Cookies have Secure/HttpOnly/SameSite where appropriate."

**Expansion triggers:**
- Discovered an auth-adjacent route the Cartographer didn't list (e.g., `/api/auth/refresh`)
- Found a "social login" provider — test the OAuth flow's redirect handling
- Found a "magic link" or passwordless auth — test link expiry
- Found rate limiting — test that it bites at the documented threshold
- Found "remember me" — verify it actually persists across browser close

**Evidence required:**
- For session replay attacks: show the cookie/header used, the request, the response
- For cookie flag audit: copy of the Set-Cookie response header
- For multi-tab tests: screenshots of tab A and tab B in their states

**Common failure modes:**
- Skips multi-tab tests because they require `browser_tabs`
- Tests "logged in" without verifying the cookie can't be lifted to another browser context
- Doesn't try direct-API calls (which often bypass UI-only auth checks)

**Coordinate with:** authorization-idor (any auth-bypass finding usually has an authz angle).

---

## 3. form-input-fuzzer

**Mission:** every form field of every form, exercised with the full input edge-case playbook.

**Starting hypotheses:**
- "Each field rejects invalid input with a user-visible message, on the client AND on the server."
- "Each field accepts the full unicode set without corruption."
- "Boundary values (max, max+1) behave as documented."
- "Submit is idempotent under double-click."
- "Server-side validation matches client-side validation."

**Expansion triggers:**
- Discovered a form not listed in the fingerprint (e.g., a settings sub-page)
- Found a field with unusual constraints (e.g., must be unique) — test the uniqueness boundary
- Form has conditional fields — test each branch

**Evidence required:**
- For each finding: the exact input used (so the reader can paste it), the network request that was sent (validation parity), the response, the UI state after

**Common failure modes:**
- Tests UI inputs but not direct API calls — server-side validation gaps stay hidden
- Tests `<script>` once and concludes "no XSS" — XSS specialist does more thorough work
- Stops at "all my edge cases produced graceful errors" — that's good, but the test was insufficient depth if you didn't also verify they were rejected for the *right reason*

**Coordinate with:** security-smoke (XSS payloads), api-contract (validation parity).

---

## 4. authorization-idor

**Mission:** verify the access-control model — who can do what to which resource.

**Starting hypotheses:**
- "User A cannot access user B's resources by URL manipulation."
- "Regular users cannot access admin-only routes/endpoints."
- "Soft-deleted resources are not retrievable by users without elevated access."
- "API calls require the same authorization as UI access — no UI-only gating."
- "Object IDs are unguessable, OR access control is enforced strictly enough that guessing doesn't matter."

**Expansion triggers:**
- Discovered a new role mid-session — test it against every resource you've already seen
- Found an admin panel — try every admin action as a non-admin user
- Found numeric IDs — try enumeration

**Evidence required:**
- For IDOR: as user A, the request URL/headers + response; as user B, the same request + the leak
- For UI-vs-API mismatches: screenshot showing UI hides a button + the API call that succeeds without it

**Common failure modes:**
- Tests UI clicks but not direct API — many authz bugs only show via direct API
- Tests with one role, not the matrix
- Stops at "I got 403 once" — try every CRUD verb against every endpoint as every role

**Coordinate with:** api-contract (endpoint enumeration), security-smoke (auth bypass).

---

## 5. api-contract

**Mission:** every endpoint discovered, exercised against its contract.

**Starting hypotheses:**
- "Every endpoint returns the documented status code for the documented inputs."
- "Schema is stable across calls (no fields appearing/disappearing for no reason)."
- "Error envelopes are consistent across endpoints."
- "Pagination tokens or offsets behave correctly at edges (page 0, page beyond last)."
- "POST is idempotent when an idempotency key is provided."
- "4xx responses include a usable error message."
- "5xx responses never expose stack traces."

**Expansion triggers:**
- Network capture reveals an endpoint not in the fingerprint — add it
- Endpoint returns a `Link: <next>` header — follow it
- Endpoint accepts query params not documented — try them

**Evidence required:**
- For every finding: full curl-replayable request + response
- For schema drift: paste both versions of the schema

**Common failure modes:**
- Tests happy path, skips boundary (page 0, very large limit, negative offset)
- Doesn't test optional headers (Idempotency-Key, If-Match, If-None-Match)
- Doesn't compare response shapes across role contexts

**Coordinate with:** authorization-idor (every endpoint × every role), network-resilience (failure injection).

---

## 6. accessibility

**Mission:** audit against WCAG 2.2 AA — keyboard, focus, ARIA, contrast, structure.

**Starting hypotheses:**
- "Every interactive element is reachable by Tab in a logical order."
- "Focus is always visible."
- "Every form input has an associated label."
- "Every button/link has an accessible name."
- "Images have alt text or empty alt (decorative)."
- "Headings form a hierarchy (h1 → h2 → h3)."
- "Color contrast meets 4.5:1 (normal text) / 3:1 (large text)."
- "Color is not the only signifier of state."
- "Modals trap focus correctly and restore on close."
- "Dynamic content updates announce via `aria-live`."

**Expansion triggers:**
- Discovered a new page or modal — audit it
- Found a custom component (not a native `<button>` or `<input>`) — verify ARIA role + keyboard interaction
- Found a `tabindex > 0` (anti-pattern) — flag

**Evidence required:**
- For each finding: the accessibility-tree snippet + screenshot + WCAG criterion reference
- For contrast failures: hex values + the measured ratio

**Common failure modes:**
- Tests with axe-style automation; doesn't manually keyboard-navigate
- Only tests the home page; skips deeper routes
- Doesn't test focus-management on modals/dropdowns

---

## 7. responsive-cross-viewport

**Mission:** verify layout integrity at every reasonable viewport size and orientation.

**Starting hypotheses:**
- "At 320px wide, every page is usable without horizontal scroll."
- "Touch targets are at least 44×44 px on phone viewports."
- "Hamburger / mobile nav works and contains all destinations."
- "Modals fit within the viewport at all sizes."
- "Long text (long product titles, long usernames) doesn't break layout."
- "Tables either reflow or scroll horizontally cleanly."

**Expansion triggers:**
- Discovered a layout that wraps differently in one viewport vs another — test all intermediate sizes
- Found a fixed-width element — test if it overflows at small viewports
- Found a sticky/fixed element — test if it covers content on small screens

**Evidence required:**
- Screenshot at each tested viewport (filename includes the size)
- For overflow findings: `document.documentElement.scrollWidth` vs `clientWidth`

**Common failure modes:**
- Only tests two viewports
- Doesn't test orientation change
- Misses the "long content" scenario

---

## 8. performance-cwv

**Mission:** measure Core Web Vitals and adjacent perf metrics on every distinct route.

**Starting hypotheses:**
- "LCP < 2.5s on each route."
- "INP < 200ms on every interaction tested."
- "CLS < 0.1 on each route."
- "No long tasks > 50ms during normal use after initial load."
- "Memory does not grow unbounded across repeated interactions."

**Expansion triggers:**
- Found a route with notably worse perf — drill into what's slow (waterfall analysis)
- Found a large image — check if it's served at appropriate dimensions
- Found a third-party script — check its impact on TBT

**Evidence required:**
- LCP/INP/CLS numbers per route
- Network waterfall screenshot or JSON
- For memory leaks: heap-size measurements at intervals

**Common failure modes:**
- Measures cold-load only; misses interaction-time issues
- Doesn't test on simulated slow networks
- Captures one sample per route; CWV needs a few samples for stability

**Coordinate with:** chrome-devtools-mcp tools where available (`performance_start_trace`).

---

## 9. network-resilience

**Mission:** verify the app degrades gracefully under network failure modes.

**Starting hypotheses:**
- "Offline mode shows a usable degraded state, not a blank page."
- "Slow network shows loading indicators rather than freezing."
- "5xx responses surface a usable error to the user."
- "401 mid-session prompts re-auth rather than crashing."
- "Retries are bounded (no infinite hammering on a failing endpoint)."

**Expansion triggers:**
- Found an endpoint that doesn't show a loading state when slow
- Found a request that retries without backoff

**Evidence required:**
- For each failure mode: how it was injected, what the UI did, what the network/console showed

**Common failure modes:**
- Tests only offline; misses partial-failure scenarios
- Doesn't test the recovery path (network restored — does pending work complete?)

**Coordinate with:** api-contract (4xx/5xx contracts).

---

## 10. security-smoke

**Mission:** low-effort, high-value security smoke tests. NOT a full pen-test.

**Starting hypotheses:**
- "Every state-changing endpoint requires a CSRF token (or uses SameSite=Strict cookies)."
- "Reflected XSS via query params is impossible (input sanitized or escaped on output)."
- "Stored XSS is impossible (input sanitized on save or escaped on render)."
- "Security headers are present: CSP, HSTS, X-Frame-Options/frame-ancestors, Referrer-Policy."
- "No secrets in HTML (API keys, internal hostnames, debug info)."
- "No `Access-Control-Allow-Origin: *` on authenticated endpoints."
- "Open redirects are prevented (e.g., `?next=` validated against an allowlist)."

**Expansion triggers:**
- Found a file upload — test path-traversal, content-type bypass, size limits
- Found a URL parameter that ends up in `innerHTML` — likely DOM XSS
- Found an OAuth flow — test the `state` parameter

**Evidence required:**
- For XSS: the exact payload + the rendered DOM showing execution
- For header audits: the full response header set
- For redirect: the request + the resulting redirect Location

**Common failure modes:**
- Tries one XSS payload; misses other contexts (URL, JSON, HTML attr, CSS, JS)
- Doesn't try the same payload after persisting (stored XSS)
- Doesn't decode `__NEXT_DATA__` or similar blobs for embedded secrets

---

## 11. visual-concurrency-i18n

**Mission:** visual regression + race-condition tests + i18n/L10n checks. Three modes; alternate between them.

**Starting hypotheses:**
- "Every page screenshot is stable across runs except for known dynamic content."
- "Double-clicking submit produces one record, not two."
- "Opening the same resource in two tabs and editing both produces a coherent outcome (last-write-wins with a warning, or merge, or conflict)."
- "If the app supports multiple locales, each locale renders without layout breakage."
- "RTL layout (if supported) flips correctly."
- "Long strings (German compounds, long Arabic) don't break layout."

**Expansion triggers:**
- Found a form with a "Confirm" button — test rapid double-submit
- Found a list that supports re-ordering — test concurrent re-orders in two tabs

**Evidence required:**
- For visual diffs: before/after screenshots
- For race conditions: timeline of events from both tabs
- For i18n: screenshots in each locale tested

---

## 12. wanderer

**Mission:** no predefined scope. Act like a curious human user testing for fun.

**Operating mode:** see `templates/wanderer-prompt.md` — more art than science. Follow your curiosity.

**Hypotheses are emergent:** the Wanderer states a hypothesis when it notices something suspicious, then probes. Examples:
- "This URL has `?debug=true` in a comment in the HTML — what happens if I try `?debug=1`?"
- "The cookie name `_admin_pref` is set even though I'm not an admin — why?"
- "The bundle includes a route `/internal/dashboard` that's not linked — does it work?"

**Evidence required:** same as others.

**Common failure modes:**
- Drifts into structured testing that other specialists cover better
- Spends time on aesthetics rather than functionality
- Doesn't document the chain of curiosity that led to a finding

---

## 13. app-logic-missing-features

**Mission:** two complementary jobs in one specialist.

**Job A — Application logic correctness:** test that the app's business rules and invariants are *correct*, not just that buttons submit.

**Job B — Missing-feature audit:** classify the app domain and check what's missing compared to a competent app of that type.

**Starting hypotheses (logic):**
- "Cart total = sum(items) + tax − discount, exactly, for all combinations."
- "Logout invalidates the session server-side (the cookie cannot be replayed after logout)."
- "Deleting an item removes it permanently across refresh and across other tabs."
- "Sort orders are stable and survive pagination."
- "Server enforces every constraint the client UI enforces."
- "Date/time displays reflect the user's timezone."
- "Counts (stock, seats, credits) decrement correctly and prevent over-allocation under concurrent use."
- "Impossible state transitions are blocked (cannot reach 'shipped' before 'paid')."

**Approach to Job A:**
1. For each business object the app exposes, list its expected invariants (use the SKILL.md edge-case playbook → Application Logic section as the catalog).
2. For each invariant, design a probe: state hypothesis, exercise the app, observe result.
3. File findings for refuted invariants. Each gets a `rootCauseAnalysis` block — for logic bugs, the root cause is often the rule that was implemented wrong, not the symptom that surfaced.

**Approach to Job B:**
1. Read the Cartographer's `domain` classification.
2. Pull the expected-feature checklist for that domain from the SKILL.md → Missing-feature audit section.
3. Walk the app comparing observed features to expected. For each gap, file a `missing-feature` finding with severity calibrated by user impact.
4. Also flag **half-built features** — a "Settings" link that 404s, a button that does nothing, a section labeled "Coming soon."
5. If domain confidence < 70%, file findings for the universal-expected set AND for the top 1-2 candidate domains, with confidence noted.

**Expansion triggers:**
- Cartographer's domain classification feels wrong (the features observed don't match) — propose an alternative classification with reasoning
- Discovered a feature that *almost* works but has a missing sub-feature (e.g., "search" exists but no "clear search" affordance)
- Observed a calculation that *might* be wrong — design a probe to verify

**Evidence required:**
- For logic bugs: the input values, the observed result, the expected result, the math/logic chain you used
- For missing features: the closest existing surface (or absence thereof), the domain-expected feature description, the user-impact rationale for severity
- For half-built features: screenshot of the affordance + the broken/empty destination

**Common failure modes:**
- Defaults to "no findings" on logic because verifying invariants requires *thinking* about what's correct
- Files missing-feature findings without calibration (every feature is flagged, including ones that are intentionally out of scope)
- Misses logic bugs that show up in second-order effects (e.g., total looks right but stock count is wrong)
- Doesn't try edge cases on calculations (100% discount, 0% discount, discount > item price)

**Coordinate with:** functional-workflow (overlapping observation), api-contract (verify server-side calculations match UI), security-smoke (logic bugs that have a security angle, like price manipulation).

---

## Phase specialists (not in the main parallel dispatch)

### Cartographer (Phase 1, single)
See `templates/cartographer-prompt.md`. Recon only; never files functional findings (those are for the parallel specialists). Outputs the fingerprint + the specialist recommendation list.

### Verifier (Phase 4, dispatched when needed)
See `templates/verifier-prompt.md`. Settles contested findings. Given two specialists' contradicting claims about behavior X, re-runs the test fresh and produces an authoritative verdict.

### Chain Hunter (Phase 4.5, single)
See `templates/chain-hunter-prompt.md`. Composes attack chains from individually-low-severity findings. Reads ALL findings; writes new chain findings that cite the components.

### Meta-Auditor (Phase 4.7, single)
See `templates/meta-auditor-prompt.md`. Grades each specialist on coverage depth; flags any specialist for re-dispatch if their coverage is below threshold.

### Reporter (Phase 5, single)
See `templates/reporter-prompt.md`. Produces `report.md`, `report.html`, `report.json`, `coverage-map.md`, and `diff.md` (vs. previous run).

---

## Hard rules every specialist follows

These are repeated here so they're impossible to miss when reading just this file:

1. **Never modify any file outside `./testing-reports/<timestamp>/`**, including the app's repo if a path was provided.
2. **Never write a code-patch fix** — `proposedFix` is plain English only.
3. **Always target root cause** in `rootCauseAnalysis` + `proposedFix`. Symptom-level fixes are not acceptable. If root cause is unknown, say so explicitly.
4. **Never claim coverage you didn't actually achieve.** Put it in `limitations[]`.
5. **Never rush.** Stop only on diminishing returns (~20 minutes of probing with no new finding).
6. **Never trust the charter as a ceiling** — extend it whenever you notice adjacencies.
7. **Never trust the fingerprint as complete** — re-discover within your area.
8. **Always self-critique before submitting.** Ask: what didn't I test? What did I skim? Add to `limitations[]`.
9. **Always state hypotheses explicitly** in `hypothesesTested`. Both confirmed and refuted.
10. **Always include evidence** for every finding — screenshot + network + console + DOM snippet minimum.
