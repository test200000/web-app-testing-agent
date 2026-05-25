# Adversarial Chains

Catalog the Chain Hunter consults to combine individually-low-severity findings into high-severity attack chains.

Each pattern describes:
- **Component findings** — what to look for in the merged findings
- **Chained impact** — what becomes possible when they're combined
- **Severity uplift** — typical (low + low → critical)
- **Mitigation** — root-cause-targeting recommendation

The Chain Hunter scans the merged findings list for these patterns. When it finds a match, it files a new finding with category `chain` that cites the component findings.

---

## 1. Phishing chain

**Components:**
- Open redirect (`?next=https://evil.com` or `?return_to=` not validated against allowlist)
- Reflected XSS or stored XSS on a public page
- OR: branded-looking domain takeover (a subdomain takeover)

**Chained impact:** an attacker crafts a link `https://yourdomain.com/login?next=https%3A%2F%2Fyourdomain.com%2Foops%3Fpayload%3D<img+onerror>...` — victim sees a trusted hostname, lands on the attacker-controlled redirect destination which is *also* on the trusted domain (because the XSS executes), with full session cookies.

**Severity uplift:** low (redirect) + low (XSS in obscure spot) → **critical (account takeover)**.

**Root-cause fix:** an allowlist for redirect destinations is the canonical fix, not "filter angle brackets." The redirect's `next` parameter must be a known internal path or an allow-listed external URL. Combine with strict CSP to mitigate the XSS even if the redirect is exploited.

---

## 2. Enumeration → escalation

**Components:**
- Verbose 4xx/5xx response that distinguishes "user exists" from "user doesn't exist" (e.g., 404 vs 403)
- Predictable / sequential resource IDs
- IDOR on a resource that holds sensitive data

**Chained impact:** the attacker enumerates valid user IDs (1, 2, 3 …) via the responsive 404 vs 403 timing, then uses IDOR to read each user's data.

**Severity uplift:** low (info leak) + low (predictable IDs) + medium (IDOR) → **critical (mass data exfil)**.

**Root-cause fix:** auth checks must return uniform responses regardless of resource existence (always 404, or always 403, never differentiated). Resource IDs should be UUIDs, not sequential. Access control on every read endpoint, not just write endpoints.

---

## 3. CSRF token leak chain

**Components:**
- CSRF token rendered into HTML (typical, expected)
- Reflected XSS that can read the token (e.g., via `document.querySelector('input[name=_csrf]').value`)
- A high-value state-changing endpoint

**Chained impact:** XSS reads the CSRF token; attacker's payload submits the state-changing request with the legitimate token attached, bypassing CSRF protection entirely.

**Severity uplift:** medium (XSS) + N/A (CSRF protection in place) → **critical (CSRF protection nullified)**.

**Root-cause fix:** XSS is the root cause; fix XSS via output encoding at the rendering layer. CSRF tokens alone cannot survive XSS — defense-in-depth requires the XSS gone, not heavier CSRF.

---

## 4. One-click takeover

**Components:**
- State-changing GET endpoint (e.g., `GET /api/account/delete?confirm=true`)
- Missing CSRF protection on that endpoint
- OR: SameSite=None on the auth cookie

**Chained impact:** attacker hosts `<img src="https://yourdomain.com/api/account/delete?confirm=true">`. Victim viewing the attacker's page while logged in triggers the action.

**Severity uplift:** low (GET for state change) + low (missing CSRF) → **critical (one-click destructive action)**.

**Root-cause fix:** state-changing actions must be POST/PUT/PATCH/DELETE, not GET. CSRF protection should be enforced via SameSite=Lax/Strict cookies plus origin/referer validation. The GET-for-state-change is the underlying design flaw — fix that.

---

## 5. Session-fixation chain

**Components:**
- Login does NOT rotate the session cookie (same `Set-Cookie` on landing and after login)
- OR: pre-authentication state is carried into post-authentication session

**Chained impact:** attacker plants a session cookie in victim's browser (via XSS, subdomain takeover, or shared device); victim logs in; attacker now has a logged-in session.

**Severity uplift:** medium (session not rotated) + (any cookie-write vector) → **critical (session fixation)**.

**Root-cause fix:** on every successful authentication, generate and set a new session ID. Invalidate the pre-auth session ID server-side.

---

## 6. Password reset hijack

**Components:**
- Predictable / short-lived but guessable password-reset tokens
- OR: reset link doesn't expire after use
- OR: reset link sent with a `next` redirect parameter that's user-controlled
- OR: timing oracle on token validation

**Chained impact:** attacker hijacks a victim's reset flow — by predicting the token, by replaying a used one, or by tricking the victim into clicking a link that redirects to attacker's domain post-reset.

**Severity uplift:** medium (weak token / no expiry / redirect) → **critical (account takeover)**.

**Root-cause fix:** tokens must be cryptographically random (≥ 128 bits of entropy), single-use, time-limited (≤ 1 hour typically), and tied to the originating IP or session. Reset URL must not accept user-controlled redirects.

---

## 7. Auth bypass via API

**Components:**
- UI hides an admin button / page from non-admin users
- API endpoint backing that button has no server-side authorization check

**Chained impact:** non-admin users invoke admin actions directly via API. The UI gating gives a false sense of security to defenders.

**Severity uplift:** low (UI-only gating noted) + critical (missing server check) → **critical (privilege escalation)**.

**Root-cause fix:** authorization must live at the endpoint, not in the UI. Every state-changing endpoint declares its required role explicitly; the UI is a convenience for legitimate users, not a security boundary.

---

## 8. Stored XSS → admin takeover

**Components:**
- Stored XSS in a user-supplied field that an admin views (e.g., user profile, support-ticket body)
- Admin actions that escalate (suspend other accounts, transfer funds, etc.)

**Chained impact:** attacker creates a profile with XSS payload; when admin views the profile (e.g., responding to a support ticket), the payload runs in admin context and performs admin actions.

**Severity uplift:** medium (stored XSS) → **critical (admin compromise)**.

**Root-cause fix:** output encoding on every render, not just input sanitization (input filtering can be bypassed). Content Security Policy as a second line of defense. Admins should not access user-supplied content in the same origin as admin tools (consider sandboxed iframes for ticket bodies).

---

## 9. Information disclosure → user enumeration → credential stuffing

**Components:**
- Login error reveals "user not found" vs "password wrong"
- OR: signup reveals "email already taken"
- AND: no rate limiting on login

**Chained impact:** attacker enumerates valid email addresses, then attempts credential stuffing (known leaked passwords) against the confirmed accounts. Even small password reuse rates yield successful takeovers.

**Severity uplift:** low (info leak) + medium (no rate limit) → **high (account takeover at scale)**.

**Root-cause fix:** login and signup must surface identical responses regardless of whether the user exists. Rate-limit login attempts per IP, per username, and globally. Add CAPTCHA after N failures. Monitor for credential-stuffing patterns server-side.

---

## 10. Cache poisoning chain

**Components:**
- A user-controlled header (e.g., `X-Forwarded-Host`, `X-Original-URL`) is reflected in a cached response
- The cache key doesn't include that header

**Chained impact:** attacker sends a poisoned request once; cache stores the response with a malicious link / redirect / content; subsequent legitimate users get the poisoned response.

**Severity uplift:** low (reflected header) + low (caching) → **high (mass user redirection / XSS)**.

**Root-cause fix:** every header reflected in a response must be part of the cache key, OR not reflected at all. Use a strict CDN cache configuration that doesn't vary on user-controlled headers.

---

## 11. Subdomain takeover → cookie hijack

**Components:**
- Cookies scoped to `*.yourdomain.com` (no `Domain` restriction)
- A subdomain that's no longer in use (CNAME points to a service that's been deleted)

**Chained impact:** attacker claims the dangling subdomain (Heroku app name, S3 bucket, etc.) and serves arbitrary JavaScript. Victims visiting that subdomain leak their parent-domain cookies because the subdomain is "trusted."

**Severity uplift:** low (broad cookie scope) + low (orphan DNS) → **critical (any logged-in user's cookies stolen)**.

**Root-cause fix:** scope cookies tightly (`Domain=app.yourdomain.com`, not `Domain=yourdomain.com`). Audit DNS records monthly for dangling CNAMEs. Use `__Host-` cookie prefix for the most sensitive cookies.

---

## 12. Race-condition financial exploitation

**Components:**
- API endpoint that performs a balance check + balance update without a transaction
- Idempotency NOT enforced (no Idempotency-Key, no application-level lock)

**Chained impact:** attacker sends 100 concurrent "withdraw $X" requests; the balance check passes for all 100 (the deduction hasn't been committed yet); attacker withdraws 100× the balance.

**Severity uplift:** low (no idempotency key noted) → **critical (financial loss)**.

**Root-cause fix:** wrap balance check + update in a database transaction with appropriate isolation (SERIALIZABLE for financial operations). Enforce idempotency keys for all financial-effect endpoints. Add server-side rate limiting per account.

---

## 13. Token leak via referer

**Components:**
- Auth token, reset token, or other sensitive token is in a URL (query param or path)
- Page links to an external resource (image, script, CDN) OR an outgoing link
- No `Referrer-Policy` header

**Chained impact:** browser sends the full URL with token to the external resource's domain via the Referer header. External party logs it. Token is now leaked.

**Severity uplift:** low (token in URL) + low (no referrer policy) → **high (token leak)**.

**Root-cause fix:** never put sensitive tokens in URLs (use headers or POST bodies). Set `Referrer-Policy: strict-origin-when-cross-origin` or `no-referrer` at the application level.

---

## 14. CORS misconfiguration → cross-origin data theft

**Components:**
- Authenticated endpoint with `Access-Control-Allow-Origin` reflecting the request's Origin header (no allowlist)
- AND `Access-Control-Allow-Credentials: true`

**Chained impact:** attacker's site sends a `fetch(/api/me, {credentials:'include'})` while victim is logged in. Browser sends victim's cookies. Server reflects attacker's Origin in CORS headers. Browser allows the response to be read. Attacker exfiltrates victim's data.

**Severity uplift:** low (CORS reflection) → **critical (cross-origin data theft)**.

**Root-cause fix:** never reflect an unvalidated Origin header. Maintain a strict allowlist. Avoid `Access-Control-Allow-Credentials: true` unless absolutely necessary. Use SameSite cookies as a second layer.

---

## 15. Logic error + missing rate limit = financial drain

**Components:**
- Logic bug: discount code can be applied multiple times
- No rate limit on discount-code application

**Chained impact:** attacker applies a 10% discount, then applies it again, and again — total approaches negative. Either the order succeeds with negative price (refund to attacker) or the math overflow gives free goods.

**Severity uplift:** medium (logic bug) + low (no rate limit) → **critical (financial loss)**.

**Root-cause fix:** discount-application logic must check `code.applied_count < 1 OR code.stacking_allowed`. Track usage server-side. Don't trust the client to remove a code.

---

## 16. Missing feature → user lockout

**Components:**
- Missing-feature finding: no password-reset flow
- AND: account locks after N failed login attempts (good security otherwise)

**Chained impact:** users who forget their password are permanently locked out. Combined with a guessable username scheme, an attacker can lock arbitrary users out by triggering the failed-login count.

**Severity uplift:** medium (no reset) + medium (lockout, otherwise correct) → **high (denial of service by design)**.

**Root-cause fix:** add a password-reset flow with rate limiting and email verification. Lockouts should auto-expire on a timer, not be permanent without admin intervention.

---

## 17. Half-built admin → privilege gap

**Components:**
- Missing-feature finding: admin panel half-built (some pages 404, others stubbed)
- AND: routes leaked via JS bundle that ARE wired up server-side

**Chained impact:** while the UI is incomplete, the underlying endpoints are live. An attacker who finds them via bundle inspection has admin access that the developers haven't even tested yet.

**Severity uplift:** low (incomplete admin) → **high (untested admin endpoints exposed)**.

**Root-cause fix:** don't deploy server-side routes whose UI is incomplete — gate them behind a feature flag. The bundle should not leak references to internal routes (build process should tree-shake them).

---

## How the Chain Hunter writes a chain finding

Each chained finding looks like:

```json
{
  "id": "CHAIN-001",
  "severity": "critical",
  "category": "chain",
  "title": "Phishing chain: open redirect + reflected XSS on login",
  "description": "Two individually low-severity findings combine to enable a full account takeover via phishing...",
  "componentFindings": ["SEC-007 (open redirect)", "SEC-012 (reflected XSS on /login)"],
  "reproduction": ["Step 1: Open https://target.com/login?next=...", "Step 2: ..."],
  "evidence": {
    "screenshots": ["...the full chain..."]
  },
  "rootCauseAnalysis": {
    "rootCause": "The login flow accepts an arbitrary `next` URL without allowlist validation, AND the post-login render injects unvalidated text into the page. Either bug alone is bounded; together they enable phishing under a trusted hostname.",
    "confidence": "high",
    "evidenceForRootCause": ["Network requests showing the redirect destination is user-controlled", "DOM snapshot showing the payload executed"],
    "alternativeExplanations": ["A strict CSP might have blocked the XSS even with the redirect — but no CSP is set"]
  },
  "proposedFix": "Allowlist redirect destinations to known internal paths. Add a strict Content-Security-Policy header (script-src 'self' + nonce). The XSS sink must be fixed via output encoding regardless of the redirect fix. Both fixes are necessary; either alone leaves the chain partially exploitable."
}
```

The chain finding cites the component IDs, explains the synergy, and proposes a fix that addresses the root cause of each component plus a defense-in-depth recommendation.

---

## Anti-patterns when chaining

- **Don't chain unrelated findings.** Two bugs in different parts of the app aren't a chain unless an attacker can actually compose them.
- **Don't inflate severity arbitrarily.** Each chain claim must be defensible — describe the exploit step-by-step. If you can't articulate it in reproduction steps, it's not a real chain.
- **Don't propose fixing only one component.** A real chain has a root cause spanning multiple findings; the fix must address each, OR explain why fixing the linchpin is sufficient.
- **Don't claim chains the Chain Hunter cannot demonstrate.** "These two could be chained" with no concrete demonstration is a hypothesis, not a finding. File it as severity-low with confidence-low.
