# Edge Case Playbook

The full catalog of "what a senior human tester actually tries." SKILL.md inlines the slice each specialist needs; this file is the full menu for reference.

A specialist who has run out of ideas reads this. A specialist designing a charter consults this. The Wanderer rotates through these in random order.

---

## Section A — Input edges

### A1. Empties
- Empty string `""`
- Single space `" "`
- Multiple spaces `"     "`
- Single tab `"\t"`
- Newline only `"\n"` / `"\r"` / `"\r\n"`
- NUL byte `"\0"`
- Just whitespace control chars (vertical tab, form feed)
- Submit without focusing the field at all

### A2. Length
- 1 character
- max length stated in UI (look for `maxlength="..."`)
- max-1
- max+1 (does the server accept what the UI rejected?)
- max+10
- max*10
- 1 000 chars
- 10 000 chars
- 100 000 chars
- 1 MB string (`"a".repeat(1_000_000)`)

### A3. Unicode breadth
- Emoji: `💀`, `🔥`, `👨‍👩‍👧‍👦` (combining family with ZWJ)
- CJK: `你好世界`, `さようなら`, `안녕하세요`
- Arabic (RTL): `العربية`
- Hebrew (RTL): `עברית`
- Cyrillic: `Привет мир`
- Greek: `Καλημέρα`
- Devanagari: `नमस्ते`
- Thai: `สวัสดี`
- Combining diacritics: `é` (NFC) vs `é` (NFD) — both should round-trip
- Surrogate pairs: `𝕏` (math), `🇺🇸` (flag — regional indicators)
- Zero-width chars: `​` ZWSP, `‌` ZWNJ, `‍` ZWJ
- RTL override: `\u202E` — can make filenames look reversed
- BOM: `﻿`
- Mathematical symbols: `∀x ∈ ℝ`, `∑`, `∫`

### A4. Control characters
- ANSI escapes: `\x1b[31mRED\x1b[0m`
- Backspace: `\b`
- Form feed: `\f`
- Delete: `\x7f`
- C0 control range (`\x00`-`\x1f`)

### A5. Injection meta
- SQL: `' OR 1=1 --`, `'; DROP TABLE users; --`, `1' UNION SELECT NULL--`
- NoSQL: `{"$gt": ""}`, `{"$ne": null}`
- HTML/XSS: `<script>alert(1)</script>`, `"><img src=x onerror=alert(1)>`, `<svg onload=alert(1)>`, `javascript:alert(1)`
- DOM XSS context: backticks, `${alert(1)}`
- LDAP: `*)(uid=*))(|(uid=*`
- XPath: `' or '1'='1`
- Command injection: `; ls`, `| ls`, `` ` ls ` ``, `$(ls)`
- Path traversal: `../../../etc/passwd`, `..\..\..\..\windows\system.ini`, `%2e%2e%2f`
- SSTI (template injection): `{{7*7}}`, `${7*7}`, `<%= 7*7 %>`, `#{7*7}`
- Header injection: `\r\nX-Injected: yes`

### A6. Format edges
- Mixed-case email: `User@EXAMPLE.com` — should normalize for matching but preserve case for display?
- Leading/trailing spaces: `" john@example.com "`
- Leading zero: `007` — does it parse as 7 or stay "007"?
- Scientific notation: `1e10`, `1.5e-3`
- Hex literal: `0x10`
- Negative zero: `-0`
- Infinity: `Infinity`, `-Infinity`
- NaN: `NaN`
- Very small float: `0.00000000001` — does it become 0?
- Float precision: `0.1 + 0.2` (= 0.30000000000000004 in JS)

### A7. Numeric edges
- 0, -0, 1, -1
- INT_MAX (2147483647), INT_MAX+1, INT_MAX*2
- INT_MIN, INT_MIN-1
- Long type bounds (9007199254740991 = `Number.MAX_SAFE_INTEGER`), and above
- Very large negative
- Decimal precision (4 decimals, 8 decimals, 20 decimals)
- Currency: 0.00, 0.01, smallest discount that produces a rounding edge

### A8. Date edges
- Today
- Yesterday
- Tomorrow
- Last second of yesterday vs first second of today
- Year boundary (Dec 31 → Jan 1)
- Leap year Feb 29 (2024, 2000 yes; 1900 no; 2100 no)
- DST transitions in user's timezone
- Far past (1970-01-01, before)
- Far future (2038-01-19 — 32-bit unix epoch overflow; 2106 — 32-bit unsigned overflow)
- Different timezones (user in Pacific, app in UTC)
- Locale-specific formats: `12/31/2024` (US), `31/12/2024` (rest of world), `2024-12-31` (ISO)

### A9. Format inputs
- Email: `a@b.c`, `"quoted"@example.com`, `<spaces>@example.com`, `a@@example.com`, `a@example`, `@example.com`
- URL: `http://`, `://example.com`, `javascript:alert(1)`, `file:///etc/passwd`, `chrome://flags`, `data:text/html,<script>alert(1)</script>`, very long URL, URL with credentials `http://user:pass@host`
- Phone: with country code, without; with separators `+1 (555) 123-4567`; without separators `15551234567`; extension `5551234567 x123`
- Postal code: international formats (Canadian `M5H 2N2`, UK `SW1A 1AA`, India 6 digits, Japan 7 digits)

---

## Section B — Timing edges

### B1. Form submission timing
- Double-click submit (as fast as possible)
- Triple-click + drag while submitting
- Rapid retype mid-validation (faster than typical debounce of 300-500ms)
- Type one char at a time slower than debounce
- Submit while a typed character hasn't propagated through validation

### B2. Navigation timing
- Abandon mid-form (close tab, browser back)
- Navigate away mid-async save — did the save complete? Did it duplicate?
- Browser back during a redirect
- Click-then-immediately-click-back

### B3. Interaction timing
- Hover, page closes before hover-triggered request returns
- Click outside a modal while modal is loading content
- Switch tabs while page is loading
- Browser sleep / OS sleep while app is open (resume from sleep — does session persist? does state recover?)

### B4. Network timing
- Click submit, instantly disconnect network (`navigator.onLine = false`)
- Send a request that takes 30s — does the UI freeze, show progress, time out?
- Send 100 requests in parallel from the UI — do they queue, all fire, or rate-limit?
- Cause the first paint to be after 5s — is there a meaningful loading state?

### B5. Clock drift
- System clock set to past — does the app behave?
- System clock set to future — do timestamps look right?
- System clock set to year 2038 — 32-bit time bug?
- Daylight saving transition — does an event scheduled "tomorrow at 2 AM" land correctly?

---

## Section C — State edges

### C1. Multi-tab
- Open the same resource in two tabs; edit in both; save in both; observe conflict resolution
- Log out in tab B; tab A's next action — what happens?
- Tab A: log in; tab B: navigate to a protected page — does it work or re-prompt?
- Two tabs: tab A creates an item; tab B refreshes its list — does it appear?

### C2. Multi-window / multi-device emulation
- (When testable) Same user logged in on phone and desktop — do they share state?
- Real-time features (chat, dashboards) — do updates propagate?

### C3. Storage manipulation
- Manually mutate localStorage keys (via `browser_evaluate`) — does the app recover gracefully or break?
- Delete a key it relies on
- Set a key to an unexpected value (number where string expected; null; very long string)
- Fill localStorage to its quota (~5MB); does the app crash or degrade?
- Block localStorage entirely (incognito + restrictive settings)

### C4. Cookie manipulation
- Delete the auth cookie mid-session
- Set the auth cookie to a slightly-different value (corrupted)
- Set a cookie that the app didn't set (does it confuse the app?)
- Cookie too large (server may reject the entire request)

### C5. Browser navigation history
- Push a fake state with `history.pushState`
- Go back to a state the app didn't expect
- Navigate to a hash anchor that doesn't exist (`#nonexistent`)

### C6. Lifecycle states
- Refresh during a slow page load (does the app finish loading or restart?)
- Reload after a 500 error — does it persist or recover?
- Open page in incognito (no prior state) — does the first-run UX work?

---

## Section D — Identity edges

### D1. Role boundaries
- As user A, request user B's resource by URL
- As anonymous, request a logged-in user's resource
- As user, request admin-only routes
- As admin, attempt to access "super admin" routes (if hierarchy)
- As deleted/suspended user, try to log in or perform actions

### D2. Token manipulation
- Decode the JWT, modify `role` field, re-encode, send — does server validate signature?
- Swap user A's session cookie with user B's
- Use an expired token — does server reject?
- Use a token signed with a different algorithm (`alg=none`) — does server reject?
- Reuse a one-time-use token (e.g., password reset) — second use should fail

### D3. Resource enumeration
- IDs: `/orders/1`, `/orders/2`, …
- Slugs: `/posts/foo`, `/posts/bar`
- Search-result enumeration: `?q=a`, `?q=b`, … (enumerate users via partial matches)
- Account enumeration via signup error ("email already registered")

### D4. Deletion edges
- Access an item that was just deleted (404? 410 Gone? data leak?)
- Access an item that was never created (predictable next ID)
- Delete an item twice (second delete: 404? 200? error?)
- Delete an item, undo, delete again
- Delete an item whose parent was already deleted (orphan handling)

---

## Section E — Network edges

### E1. Connectivity
- Offline: `await page.context().setOffline(true)` → exercise the app
- Slow-3G: `await page.route('**/*', async r => { await sleep(2000); r.continue(); })`
- Intermittent: route some requests through, drop others randomly
- Disconnect mid-submit

### E2. Response injection
- 500 for one endpoint: `await page.route('**/api/profile', r => r.fulfill({status:500, body:'oops'}))`
- 401 mid-session
- 429 with `Retry-After` header
- 200 with malformed JSON body: `{"x":}`
- 200 with unexpected schema (server returns array where object expected)
- Very large response (10MB JSON)
- Response with wrong Content-Type header (claims JSON, body is HTML)
- Response missing required fields
- Response with extra unexpected fields

### E3. Request manipulation
- Send the same request twice rapidly (idempotency check)
- Send a request with a modified body (server should re-validate)
- Send a request missing CSRF token (server should reject)
- Send a request with a different content-type (multipart vs JSON)
- Send a request with an oversized body (server should 413)

### E4. Headers
- Strip user-agent
- Set unexpected user-agent (mobile, bot, ancient browser)
- Send Origin from another domain
- Send custom headers `X-Forwarded-For` (does server trust?)
- Send `Range` header on regular endpoints

---

## Section F — Browser environment

### F1. Viewports
- 320 × 568 (smallest mobile)
- 414 × 896 (large phone)
- 768 × 1024 (tablet portrait)
- 1024 × 768 (tablet landscape)
- 1280 × 800 (small laptop)
- 1920 × 1080 (standard desktop)
- 2560 × 1440 (HiDPI)
- 3840 × 2160 (4K)
- Portrait/landscape variations
- Very wide (3440 × 1440 ultrawide)

### F2. Zoom & accessibility
- Browser zoom 50%, 100%, 150%, 200%, 300%
- OS-level text size override
- High-contrast mode
- Forced colors (Windows High Contrast)
- Inverted colors

### F3. Locale / language
- English (US), English (UK), German, French, Arabic, Hebrew, Japanese, Chinese (simplified, traditional)
- Currency: USD, EUR, GBP, JPY, BTC
- Number format: 1,234.56 vs 1.234,56 vs 1 234,56
- Date format: MM/DD/YYYY vs DD/MM/YYYY vs YYYY-MM-DD

### F4. Display
- Light mode
- Dark mode (`prefers-color-scheme: dark`)
- prefers-reduced-motion
- prefers-reduced-data
- prefers-contrast: more

### F5. Geolocation
- Empty/blocked
- Spoofed: very far from app's claimed region
- Updated mid-session

### F6. Permissions
- Camera/microphone allow / block / prompt
- Notifications allow / block
- Persistent storage

---

## Section G — Application logic invariants

(Mirrors SKILL.md → Edge-case playbook → Application Logic correctness)

For each invariant, design a probe: state hypothesis, exercise, observe, file finding if refuted.

### G1. Arithmetic
- Cart total = sum(items) + tax − discount
- Average of N values = sum / N
- Percentage adds to 100% across rows
- Currency rounded consistently (banker's rounding? always round-down?)

### G2. Conservation
- Transfer X from A to B → total(A) + total(B) unchanged
- Delete one of N → list shows N-1
- Cancel order → seat count restored

### G3. Idempotency
- Confirm same action twice → state changes once
- Save same content twice → no duplicate revision
- Submit form twice via double-click → one record

### G4. Causality
- Logout → server session invalidated (cookie can't be replayed)
- Delete account → user data deleted (cannot log in; data not visible to other users)
- Password change → other sessions revoked

### G5. Ordering
- Sort by date desc actually shows newest first
- Sort survives pagination
- Sort survives refresh
- Stable sort across ties

### G6. Persistence
- Item exists after refresh
- Item exists after logout/login
- Item visible in another tab opened simultaneously

### G7. Round-trip
- Save unicode → reload → same characters
- Save very long string → reload → no truncation
- Save HTML-like content → reload → preserved as text (not interpreted)

### G8. State coherence
- URL matches visible state
- Copy URL → paste in new tab → same view
- Deep links work even after navigation history was different

### G9. Permission consistency
- UI hides admin button → API also blocks admin action
- UI shows edit → API allows edit
- Read-only role can read but cannot write (and cannot delete via DELETE method)

### G10. Time
- "Tomorrow" calculation uses user's timezone
- "5 minutes ago" updates as time passes
- Expiration times are server-side enforced

### G11. Currency
- Displayed price === charged price
- Discount math correct for edge cases (0%, 100%, > 100%)
- Tax calculated correctly per region

### G12. Counts / availability
- Stock decrements on purchase
- Concurrent purchases don't over-sell
- Returns/cancellations re-credit stock

### G13. Validation parity
- Client rejects X → server also rejects X
- Client max-length 100 → server enforces 100
- Client requires email format → server enforces email format

### G14. Lifecycle invariants
- Cannot ship before paid
- Cannot publish without "Save Draft"
- Cannot complete onboarding without all required fields

---

## Section H — Missing-feature heuristics

(Mirrors SKILL.md → Edge-case playbook → Missing-feature audit)

Use Cartographer's domain classification to pick the relevant block; always run the Universal block.

### Universal (any app)
- Helpful 404 page (not generic)
- Loading state for slow ops
- Empty state with CTA per list view
- Error state with retry per error
- Success confirmation per action
- Form validation visible BEFORE submit
- Keyboard-navigable everything
- Mobile layout
- Page title per route
- Logout when logged in
- 500 page that doesn't leak stack trace

### Auth-having apps
- Sign up
- Sign in
- Sign out (with server invalidation)
- Password reset flow
- Email verification
- Session expiry handling
- 2FA
- Account deletion
- Data export (GDPR)
- Audit log of recent sign-ins
- Change-password while logged in
- Change-email with verification

### Data CRUD apps — Tier-0: CRUD completeness check before anything else

For EVERY entity exposed by the app, verify each of these four exists AND is reachable from the entity's primary list view:

- **Create** — affordance on the primary list view (e.g., "+ New Project" button); success confirmation
- **Read** — list view AND a separate detail view; both navigable; permalink works for detail
- **Update** — edit affordance reachable from detail (and ideally inline-on-list for quick edits)
- **Delete** — affordance ON THE PRIMARY LIST VIEW. Not just in settings. Not just in the detail page. Not "open the detail page, then go to settings, then scroll down, then type the name." On the LIST. The "I added this by mistake, can I remove it now?" test.

For Delete specifically, also verify:
- Soft delete with restore/undo (10s toast pattern is canonical)
- Hard delete with strong confirmation (type-to-confirm for destructive)
- What happens to dependent data (orphaned? cascade? hidden?)
- Bulk delete with multi-select on lists

**Common failure mode:** apps ship C+R+U and quietly omit D on the main list view, leaving users no recovery from mistakes. This is the single most common CRUD gap in early-stage apps. Always check it FIRST, not last.

Then the rest:
- Search per list
- Filter / sort
- Pagination (or infinite scroll)
- Bulk actions (delete, export, archive)
- Export (CSV / JSON / PDF)
- Permalinks
- Recent activity per item

### E-commerce
- Cart persistence across sessions
- Wishlist
- Order history
- Order tracking
- Refunds/returns
- Address book
- Payment methods management
- Gift cards
- Coupon codes (existing, expired, used, invalid)
- Guest checkout
- Tax/shipping calc
- Inventory visibility
- Product reviews
- Recently viewed

### SaaS dashboard
- Onboarding tour
- Billing page
- Plan upgrade/downgrade
- Invoices
- Team/user management
- Invitations
- Role assignment
- API keys
- Webhooks
- Integrations
- Settings
- Profile
- Notification preferences
- In-app search
- Help/docs link
- Status page link
- Changelog

### Banking/finance
- Account list
- Account details
- Transaction list
- Transaction search/filter/export
- Transfer between accounts
- Scheduled transfers
- Statements (PDF)
- Beneficiaries
- Secure messaging
- Fraud alert
- Spending limits
- Multi-factor on transfers
- Last-login indicator

### Blog/CMS
- Drafts (auto-save)
- Scheduled publish
- Revisions / version history
- Preview before publish
- Comments + moderation
- Categories/tags
- Search
- RSS
- sitemap.xml
- robots.txt
- OG tags
- Related posts
- Archive by date

### Social/community
- Profile
- Settings
- Block/mute
- Report
- Follow/unfollow
- Feed
- Notifications
- DMs (read receipts, typing, file send)
- Search users
- Search content
- Hashtags
- Mentions

### Scheduling/calendar
- Timezone handling
- Recurring events
- Conflict detection
- Multi-attendee invites
- Reminders
- ICS export
- Cancellation
- Reschedule
- Multiple calendars

### Forum/discussion
- Thread
- Post
- Quote/reply
- Edit history
- Moderator tools
- Search
- Tags
- Pinned
- Locked
- User reputation
- Spam rate-limit

### Docs/wiki
- Search (with highlights)
- TOC
- Breadcrumbs
- Prev/next page
- Version selector
- Edit/contribute link
- Last-updated date
- "Was this helpful?" feedback

### File storage
- Upload (drag-drop)
- Download
- Rename, move, copy
- Share link (with expiry, password)
- Public vs private
- Preview
- Version history
- Trash + restore
- Storage quota visible

### Chat/messaging
- Typing indicator
- Read receipts
- File/image send
- Message edit
- Message delete
- Search
- Threads/replies
- Mention
- Notifications when offline
- Online/offline status
- Message persistence

---

## How to apply the playbook

1. Identify your scope (which section(s) of A-H apply).
2. Rank entries by likely impact (security > logic > a11y > polish).
3. Sample broadly first (one entry from each subsection), then drill into anything suspicious.
4. After every probe, write `hypothesesTested[]` entry — confirmed or refuted, with evidence.
5. Move on. Don't stay forever on one entry; you have a whole catalog to cover.

Diminishing-returns rule: when 20 minutes have passed without a new finding, your scope is sufficiently covered. Submit.
