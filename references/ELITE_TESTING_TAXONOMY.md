# Elite Testing Taxonomy

The map of what world-class testers cover. Use as a reference when designing charters and when a specialist asks "have I gone deep enough in my area?"

This document is the **breadth** reference. The `EDGE_CASE_PLAYBOOK.md` is the **depth** reference. Together they describe what to test.

---

## Table of contents

1. Functional / workflow
2. Boundary & equivalence
3. State machine / lifecycle
4. Forms & input
5. Auth & session
6. Authorization & IDOR
7. Data integrity & persistence
8. Application logic / business rules
9. Missing-feature audit
10. Accessibility (WCAG 2.2 AA)
11. Responsive & cross-viewport
12. Cross-browser
13. Performance & Core Web Vitals
14. Network resilience
15. Internationalization (i18n) & L10n
16. Security smoke
17. API contract
18. Visual regression
19. Error states & empty states
20. Concurrency & race conditions
21. Persistence edge cases (unicode, length, format)
22. Observability (console errors, network silently failing)

---

## 1. Functional / workflow testing

What it covers: does the app do what it advertises for the primary user journeys?

Concrete checks:
- Every advertised workflow end-to-end (signup → onboard → primary use → result)
- Happy path completes without error
- Each alternate path (e.g., "what if I skip the optional step?") completes correctly
- Negative paths (cancel, abandon, invalid input) produce graceful states
- Back-button at every step preserves or correctly discards state
- Refresh at every step preserves or correctly discards state
- Browser tab close at every step
- Browser open in a new tab mid-workflow

Playwright tools: `browser_navigate`, `browser_click`, `browser_fill_form`, `browser_navigate_back`, `browser_press_key`, `browser_snapshot` (action targeting), `browser_evaluate` (window/document state).

Hypothesis-shaped: "I expect that completing this workflow leaves the user at /success with an order in their history." Test, observe, file findings if the expectation was wrong or if the success-state can't be reached.

---

## 2. Boundary & equivalence-class

What it covers: catches off-by-one, integer overflow, length-limit, and class-boundary bugs.

Concrete checks:
- For numeric inputs: -1, 0, 1, max-1, max, max+1, INT_MAX, INT_MIN
- For length-bounded text: empty, 1, max-1, max, max+1, max*10
- For enum-like inputs: each valid value + several invalid + close-to-valid (typo, casing)
- For date/time: leap year (Feb 29), DST transition, year boundary, far past, far future
- For currency: 0.00, 0.01, max precision, larger than balance, negative

Playwright tools: `browser_fill_form`, `browser_evaluate` (set input.value directly to bypass UI limits), `browser_network_requests` (observe how the server responds).

Bug shapes to watch for: client allows but server rejects with 500 (validation parity bug), server accepts boundary value but UI shows wrong result (display bug), accepted value persists but reload shows different (round-trip bug).

---

## 3. State machine / lifecycle

What it covers: does the app correctly enforce its state transitions?

Concrete checks:
- Enumerate all visible states (logged-out, logged-in-unverified, logged-in-verified, premium, churned, deleted)
- Map all transitions (signup→unverified, verify→verified, …)
- Try every illegal transition (can a churned user re-activate? can a deleted account log in?)
- Check that "impossible" states aren't reachable via URL manipulation
- Check that intermediate states (loading, pending, mid-async) don't allow conflicting actions
- Verify "rollback" — if step 3 of 5 fails, do steps 1-2 get undone or do you end up in a partial state?

Playwright tools: `browser_navigate` (force URLs for states), `browser_evaluate` (inspect window state, redux store, etc.), `browser_network_requests` (catch the server's reaction).

---

## 4. Forms & input

What it covers: every form, every field.

Concrete checks per form:
- Submit empty (does each required field surface its error?)
- Submit with one required field empty (do the others retain their values?)
- Submit valid data (does the success state appear?)
- Submit invalid data per field type (email, URL, number, date, phone, postal code)
- Cross-field validation (password ≠ email, end-date > start-date)
- Server-side validation parity (use `browser_evaluate` to POST directly with invalid data — does the server enforce the same rules?)
- Double-click submit (does it create one record or two?)
- Submit, then navigate away mid-async (is the action completed? duplicated?)
- Type at machine-gun speed (does debounced validation keep up?)
- Type slower than the debounce (does the validation lag confuse the user?)
- Paste oversized content (does it accept or truncate or reject?)
- Paste from rich-text source (does it strip formatting or include HTML?)

For autofill: does it work? do hidden fields get auto-filled (CSRF token leak)? autocomplete on password fields (`autocomplete="off"` on sensitive fields)?

Edge inputs: see `EDGE_CASE_PLAYBOOK.md` § Inputs.

Playwright tools: `browser_fill_form` (batch), `browser_type` (per field with delays), `browser_evaluate` (direct value setting + dispatchEvent to bypass UI guards), `browser_network_requests` (observe what got POSTed).

---

## 5. Auth & session

What it covers: login, logout, session lifecycle, token handling.

Concrete checks:
- Login with valid creds (success state? cookie set with `Secure; HttpOnly; SameSite`?)
- Login with invalid creds (error message doesn't leak whether username exists)
- Login with locked / disabled account
- Login attempt rate limit (does brute force get blocked?)
- Password reset flow end-to-end (request → email → reset → login with new password)
- Email verification flow
- "Remember me" — does it actually remember after browser close?
- Session expiry — set the clock forward or manually expire the cookie; does the next action re-prompt?
- Logout — does the server actually invalidate the session? (try replaying the cookie after logout)
- Multi-tab logout — log out in tab B; does tab A reflect?
- Concurrent login from different devices (does the older session get killed?)
- Token storage — is the auth token in localStorage (XSS-readable) or HttpOnly cookie (XSS-safe)?
- CSRF — for every state-changing request, is a CSRF token present and enforced?
- Auth bypass via direct URL navigation to authenticated pages while logged out
- Auth bypass via direct API calls without the auth header

Playwright tools: `browser_navigate`, `browser_evaluate` (cookie/localStorage manipulation), `browser_network_request` (replay headers), `browser_tabs` (multi-tab scenarios).

---

## 6. Authorization & IDOR

What it covers: can users access things they shouldn't?

Concrete checks:
- For every observed role, list all routes/endpoints they can access via UI
- For each role pair (A, B), test: can A access B's resources?
  - Vertical: regular user → admin-only routes
  - Horizontal: user A's order → user B's order via URL ID swap
- ID enumeration: change `/orders/123` to `/orders/124` — accessible? exists?
- Predictable IDs: are user IDs sequential (1, 2, 3) or UUID (hard to enumerate)?
- Object access after deletion (404 vs 403 vs leaked-data-but-deleted-state)
- Object access before creation (predictable next ID)
- API parity: even if the UI hides a button, can you POST/DELETE via the API?
- Role-elevation via cookie/JWT manipulation (forge a JWT with role=admin; does the server reject?)
- Insecure direct object reference in nested paths (`/orgs/MY/users/THEIR`)

Playwright tools: `browser_evaluate` (manipulate token), `browser_network_request` (direct API call), `browser_navigate` (try URL with different ID).

---

## 7. Data integrity & persistence

What it covers: data round-trips and survives.

Concrete checks:
- Save data → refresh page → is it still there?
- Save data → logout/login → still there?
- Save data → open another tab → see the same data?
- Save data with unicode/emoji → reload → exact same characters?
- Save very long content (10K, 100K chars) → reload → no truncation?
- Save during slow network → does the UI lie about success?
- Save the same content twice rapidly → one record or two?
- Concurrent edit (two tabs editing same record) — last-write-wins? conflict? merge?
- Cancel mid-save — does the partial state persist?
- Save → refresh during the save → consistent state?
- Database constraints surface gracefully (duplicate unique key → 409, not 500)

Playwright tools: `browser_evaluate` (read storage / IndexedDB), `browser_network_requests`, `browser_navigate` (refresh = navigate to current URL).

---

## 8. Application logic / business rules

What it covers: does the app's actual logic produce correct results?

This is the difference between "the form submits" (functional) and "the form submits *the right thing*" (logic). See SKILL.md → Edge-case playbook → Application Logic for the canonical invariant list. Highlights:

- **Arithmetic correctness:** totals, averages, percentages, taxes, discounts. Try math edge cases: 0%, 100%, larger discount than item, fractional pennies.
- **Conservation:** if you move $X from A to B, total balance is unchanged. If you delete one of N, the count is N-1.
- **Idempotency:** repeat the same action; the state shouldn't differ from doing it once.
- **Causality:** an action's stated consequence actually happens (logout → session invalidated; delete → data gone; password change → other sessions revoked).
- **Ordering:** sort orders are stable and survive operations like pagination and refresh.
- **Persistence:** stored data survives refresh, navigation, logout, time.
- **Round-trip:** input X → save → reload → X comes back unchanged.
- **State coherence:** URL ↔ visible state; copy-paste URL → same view.
- **Permission consistency:** UI hides X = API blocks X.
- **Time/timezone:** dates are correct in the user's timezone; expiry works.
- **Currency:** prices displayed = prices charged; decimals don't round wrongly.
- **Counts/availability:** stock, seats, credits decrement correctly even under concurrent action.
- **Validation parity:** server enforces what client enforces.
- **Lifecycle invariants:** can't reach impossible states (shipped before paid).

For each, the specialist designs a probe: state hypothesis, exercise the app, observe result, file finding if hypothesis was wrong.

Playwright tools: heavy use of `browser_evaluate` (read state, do math, compare). `browser_network_requests` (observe what the server returns and compare to what the UI displays).

---

## 9. Missing-feature audit

What it covers: features the user would reasonably expect but the app doesn't have.

See SKILL.md → Edge-case playbook → Missing-feature audit for the full per-domain checklists. Approach:

1. From Cartographer's `domain` classification, fetch the expected feature set
2. From observed routes + interactions, build the actual feature set
3. Compute `expected \ actual = missing`
4. For each missing item, assess severity by user impact (a SaaS without password reset = critical; a docs site without an RSS feed = low)
5. File findings with category `missing-feature`

Universal expected features apply to almost every app (404 page, loading states, empty states, error states, mobile layout, page titles, logout, etc.). Domain-specific layers stack on top.

The specialist should also flag **half-built features**: a "Settings" link in the nav that 404s, an admin route that's stubbed, a button that does nothing when clicked.

---

## 10. Accessibility (WCAG 2.2 AA)

What it covers: usable by people with disabilities; required by law in many jurisdictions.

Concrete checks per page:
- Keyboard-only navigation: Tab through every interactive element. Can you reach all of them? Activate them with Enter/Space? Escape closes modals?
- Focus indicator visible at all times (not `outline: none` without a replacement)
- Focus order is logical (matches visual order, not DOM scramble)
- Skip links present for main content
- Headings form a hierarchy (h1 → h2 → h3, no skipping)
- One h1 per page
- Landmarks present: `<header>`, `<nav>`, `<main>`, `<footer>` or ARIA equivalents
- Form labels: every input has a `<label for=...>` or `aria-label` or `aria-labelledby`
- Error messages are programmatically associated with their input (`aria-describedby`)
- Required fields announced (not just `*` in the label)
- Buttons have accessible names ("Submit", not just an icon)
- Links have descriptive text (not "click here")
- Images have alt text (or empty alt for decorative)
- Color contrast ≥ 4.5:1 for normal text, ≥ 3:1 for large text
- Color is not the only signifier (error states use icon + text, not just red)
- ARIA roles are correct (don't `role="button"` on a `<div>` if you can use `<button>`)
- Live regions announce dynamic content (`aria-live="polite"` on status, `assertive` on alerts)
- Reduced motion is honored (`prefers-reduced-motion`)
- Time-limits can be extended or disabled

Playwright tools: `browser_snapshot` (accessibility tree dump), `browser_press_key` (Tab navigation), `browser_evaluate` (DOM inspection for ARIA), `browser_take_screenshot` (visual contrast check).

---

## 11. Responsive & cross-viewport

What it covers: works on all the screens users actually use.

Concrete checks at each viewport (320×568, 414×896, 768×1024, 1280×800, 1920×1080, 3840×2160):
- No horizontal scroll (except in explicitly scrollable elements)
- No content cut off
- Touch targets ≥ 44×44 px on touch viewports
- Buttons / links / form controls are usable with a finger
- Modals fit within the viewport
- Nav collapses to mobile-friendly (hamburger or similar) at narrow widths
- Tables reflow or scroll horizontally cleanly
- Long content (long product titles, long usernames) doesn't overflow
- Images scale appropriately
- Hover states have a touch equivalent (or aren't critical)
- Sticky elements don't cover content

Playwright tools: `browser_resize`, `browser_take_screenshot` (per viewport), `browser_evaluate` (`document.documentElement.scrollWidth > clientWidth` = overflow).

---

## 12. Cross-browser

What it covers: works in Chromium, Firefox, WebKit.

Concrete checks:
- Layout renders identically (subjective; visual diff helps)
- Form controls behave the same (date pickers, file pickers differ by engine)
- CSS features used: are they supported? (CSS Grid, container queries, `:has()`)
- JS features used: are they supported in the lowest target version?
- Polyfills loaded when needed
- Font rendering doesn't break (Safari is fussy about variable fonts)
- Scroll behavior is consistent
- Touch events work in WebKit/iOS
- Service workers / PWA features work where claimed

Playwright tools: in MCP context, only the configured engine is available — flag cross-browser gaps as limitations if only Chromium is reachable.

---

## 13. Performance & Core Web Vitals

What it covers: feels fast for real users.

Concrete checks per route:
- **LCP** (Largest Contentful Paint): < 2.5s good, < 4s OK
- **INP** (Interaction to Next Paint): < 200ms good, < 500ms OK
- **CLS** (Cumulative Layout Shift): < 0.1 good, < 0.25 OK
- **FCP** (First Contentful Paint): < 1.8s
- **TTFB** (Time to First Byte): < 800ms
- Long tasks (>50ms blocking main thread)
- JS error rate on load
- Network waterfall — any blocking requests that should be deferred?
- Bundle size of critical JS
- Images: are large images served at appropriate size? lazy-loaded below the fold? properly compressed?
- Fonts: FOIT (flash of invisible text) or FOUT (flash of unstyled text)?
- Memory: leave the page open 60s and watch `performance.memory` — heap shouldn't grow unbounded
- Repeated interactions don't slow over time (event listener accumulation)

Playwright tools: `browser_evaluate` (`performance.getEntriesByType("navigation")`, `PerformanceObserver`), `browser_network_requests` (waterfall), `chrome-devtools-mcp` if available (`performance_start_trace` / `performance_stop_trace` / `performance_analyze_insight`).

---

## 14. Network resilience

What it covers: graceful degradation under network failure.

Concrete checks:
- Offline mode (DevTools / `navigator.onLine=false`) — does the app degrade or crash?
- Slow 3G (Playwright route latency injection) — does the UI show loading states for slow operations?
- 4xx for one endpoint while others work — does the UI surface it gracefully?
- 5xx for one endpoint — does it retry? show error? crash?
- 429 (rate limit) — does it back off?
- 401 mid-session — re-prompt or hard logout?
- Malformed JSON response — does it crash or surface a graceful error?
- Very large response (10 MB JSON) — does the UI freeze?
- Slow response (30s) — is there a loading indicator? timeout?
- Disconnect during a save — does the UI lie about success? duplicate on retry?
- Reconnect — does pending state recover correctly?

Playwright tools: `browser_evaluate` (override `fetch` / `XMLHttpRequest`), `browser_run_code_unsafe` if available for `page.route()` interception.

---

## 15. Internationalization (i18n) & L10n

What it covers: works for users in other languages and regions.

Concrete checks:
- Language switcher (if present) — actually switches text?
- Long-string layouts (German compounds, long Arabic words) — overflow? line break?
- RTL layouts (Arabic, Hebrew) — direction, alignment, icons that imply direction (arrows)
- Date formats (12/31/2024 vs 31/12/2024 vs 2024-12-31) — correct for locale?
- Number formats (1,234.56 vs 1.234,56) — correct for locale?
- Currency — correct symbol, correct position, correct decimals?
- Pluralization — "1 item" vs "0 items" vs "5 items" (CLDR plural rules vary by language)
- Timezone — is the user's timezone used for "x minutes ago"?
- Calendar — Gregorian vs Hijri vs Buddhist (if claimed to support)
- Hardcoded English strings (find untranslated content)

Playwright tools: `browser_evaluate` (force locale), `browser_resize` + `browser_take_screenshot` for layout audit.

---

## 16. Security smoke

What it covers: low-effort, high-value security checks (NOT a full pen-test).

Concrete checks:
- **XSS — reflected:** put `<script>document.title='X'</script>` in every query param and form field; observe if `document.title === 'X'`
- **XSS — DOM:** content injected via `innerHTML` from URL fragments or postMessage
- **XSS — stored:** put payload in a savable field, view it on another page; observe execution
- **CSRF:** state-changing endpoints — is a token required? does the server validate the Origin/Referer header?
- **Security headers:** CSP, HSTS, X-Frame-Options (or CSP `frame-ancestors`), Referrer-Policy, Permissions-Policy
- **Cookie flags:** Secure, HttpOnly, SameSite on auth cookies
- **Mixed content:** any `http://` resources on `https://` pages
- **Open redirect:** `?next=https://evil.com` — does it redirect off-domain after login?
- **Secrets in HTML:** API keys, internal URLs, debug info in HTML comments or `__NEXT_DATA__` blobs
- **Secrets in JS bundle:** source map exposed in production? hardcoded credentials?
- **Path traversal in upload/download:** `../../etc/passwd`
- **Server-info leak:** Server, X-Powered-By headers
- **Verbose errors:** stack traces in 500 responses
- **CORS misconfig:** `Access-Control-Allow-Origin: *` on authenticated endpoints
- **Subresource Integrity:** third-party scripts have SRI hashes

Playwright tools: `browser_evaluate` (inject payloads, read DOM), `browser_network_requests` (header inspection), `browser_navigate` (test redirects).

This is a SMOKE test, not a full audit. Findings get filed; deep pen-testing is out of scope.

---

## 17. API contract

What it covers: every endpoint behaves as advertised.

Concrete checks per endpoint discovered:
- Status code is appropriate (200/201/204 for success, 4xx for client error, 5xx never normal)
- Response schema is stable (compare to first sample)
- Error envelope is consistent
- Pagination: `?page=1` returns page 1, page 0 is handled, page beyond last is handled (empty? 404?)
- Sort/filter params: does `?sort=date_desc` actually sort? does it survive pagination?
- Idempotency: POST with same idempotency key twice → same result, no duplicate
- Required fields: omit each, observe 4xx with field name in error
- Type validation: send string where number expected → 4xx
- Auth: omit token → 401; wrong-role token → 403
- Rate limit headers: present? sane?
- CORS: appropriate `Access-Control-Allow-*`
- Compression: gzip/brotli responses where appropriate

Playwright tools: `browser_network_request` (replay endpoints with modifications), `browser_evaluate` (call fetch directly with crafted bodies).

---

## 18. Visual regression

What it covers: changes in appearance that may or may not be intentional.

Concrete checks:
- Full-page screenshot of every distinct page (logged-out + logged-in + per-role)
- Compare against previous run's screenshots (Reporter does the diff)
- Modal states screenshotted
- Hover states (where reachable in MCP)
- Empty states
- Error states
- Loading states (where capturable)

Note: visual regression alone doesn't tell you whether a change is good or bad — Reporter surfaces the diff; the user judges. Findings should describe the change, not declare bad/good.

Playwright tools: `browser_take_screenshot` (full page), `browser_evaluate` (capture page state context).

---

## 19. Error states & empty states

What it covers: graceful behavior when there's nothing to show or things went wrong.

Concrete checks:
- 404 page — helpful or generic?
- 403 page — explains the situation?
- 500 page — generic message (don't leak stack trace)?
- Empty lists — message + CTA to add an item?
- Empty search — "no results" + suggestion?
- Empty cart, empty inbox, empty calendar — first-run experience?
- Loading state for slow operations — spinner? skeleton?
- Error after submit — retry? clear what went wrong?
- Timeout — fail gracefully or hang?
- Form rejection — preserve user input (don't make them re-type)

Playwright tools: `browser_navigate` (force broken URLs), `browser_evaluate` (clear data to force empty state), `browser_network_requests` (inject errors).

---

## 20. Concurrency & race conditions

What it covers: bugs that show up only under timing pressure.

Concrete checks:
- Double-click submit
- Triple-click + drag during submit
- Two tabs editing the same record
- Rapidly switch between tabs while async operations are in flight
- Submit a form, immediately navigate away
- Refresh during a save
- Race between two API calls that both modify the same resource

Hard to catch reliably black-box. Flag as "intermittent" if you suspect but can't reproduce.

---

## 21. Persistence edge cases

What it covers: data that survives the boundary cases.

Concrete checks per text field:
- Save unicode (emoji, CJK, Arabic, Hebrew)
- Save with leading/trailing whitespace
- Save with newlines, tabs, null bytes
- Save very long content (10K, 100K chars)
- Save HTML-like content (`<b>bold</b>` — preserved? escaped? rendered?)
- Save SQL-like content (`'; DROP TABLE--` — escaped? rendered? no effect on the DB?)
- Save URL-like content (`javascript:alert(1)` — preserved? renderable as a link? blocked?)
- Save → reload → exact same bytes?

Playwright tools: `browser_evaluate` (set field value with edge content), `browser_network_requests` (observe what got sent), `browser_navigate` (refresh).

---

## 22. Observability

What it covers: the app's own signals — silent failures, console errors, performance flags.

Concrete checks:
- Console errors on load (any = finding)
- Console errors during normal use
- Console warnings (lower severity but document)
- Network requests that return 4xx/5xx without UI feedback (silent failure)
- Memory leaks (heap growth across repeated interactions)
- Source map availability (good in dev, leak in prod)
- Frontend telemetry (if visible — Sentry, Datadog, etc.) firing on visible bugs

Every specialist should poll these continuously; the Observability checks aren't a separate phase, they're a constant background.

Playwright tools: `browser_console_messages` (read all levels), `browser_network_requests` (full waterfall), `browser_evaluate` (`performance.memory`).

---

## Cross-cutting techniques (good testers use all of these)

- **Hypothesis-driven:** state expectation, run probe, compare. See SKILL.md → Advanced features.
- **Behavioral oracle:** after every action, snapshot DOM/URL/network/storage; compare to before; any unexpected delta = finding.
- **Differential:** same action as different roles → compare results; same action as same role twice → compare results.
- **Mutation:** modify the action slightly (one field different); does the result change as expected?
- **Property-based mindset:** "for any input in this class, the output should satisfy this invariant." Try ~10 random inputs, check the invariant.
- **Self-critique:** before submitting findings, ask "what didn't I test? what would a more careful tester catch?" Honest limitations beat false confidence.
