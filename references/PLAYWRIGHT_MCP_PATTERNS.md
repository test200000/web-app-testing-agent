# Playwright MCP Patterns

How specialists actually drive the browser. Read this when designing a probe.

## Tool inventory (Anthropic `@playwright/mcp`)

The relevant tools, grouped by use.

### Navigation & lifecycle
| Tool | When to use |
|---|---|
| `browser_navigate(url)` | Go to a URL. Also used to "refresh" (re-navigate to current URL). |
| `browser_navigate_back()` | Browser back button — useful for state-preservation tests. |
| `browser_close()` | Close the browser cleanly. Used in failure recovery. |
| `browser_tabs(action)` | Open/list/close tabs. Critical for multi-tab race tests. |
| `browser_resize(width, height)` | Set viewport. Loop through 320, 414, 768, 1280, 1920, 3840. |

### Inspection (use these constantly)
| Tool | When to use |
|---|---|
| `browser_snapshot()` | Accessibility-tree dump. **Prefer over screenshots for action targeting** — gives you semantic refs (`[ref=e5]`) that won't break when styles change. |
| `browser_take_screenshot(fullPage:true)` | Visual evidence. Capture for every finding. |
| `browser_console_messages(level)` | Read console. Poll after every action — silent JS errors are findings. |
| `browser_network_requests()` | Get the request waterfall. Look for 4xx/5xx, slow requests, unexpected calls. |
| `browser_network_request(method, url, ...)` | Capture a *specific* request's body/headers. |
| `browser_evaluate(code)` | Run JS in the page. Power tool — see "Behavioral oracle" below. |

### Interaction
| Tool | When to use |
|---|---|
| `browser_click(target, ref)` | Click an element. Use `ref` from a recent `browser_snapshot`. |
| `browser_type(target, ref, text)` | Type into a field. |
| `browser_fill_form([{ref,value}])` | Fill multiple fields in one call. |
| `browser_press_key(key)` | Tab, Enter, Escape, arrow keys. Critical for keyboard a11y. |
| `browser_select_option(target, ref, value)` | Pick from a dropdown. |
| `browser_hover(target, ref)` | Trigger hover state. |
| `browser_drag(from, to)` | Drag and drop. |
| `browser_file_upload(files)` | File input. |
| `browser_handle_dialog(action)` | Confirm/dismiss alert/prompt/confirm. |

### Wait & sync
| Tool | When to use |
|---|---|
| `browser_wait_for(text or condition, time)` | Wait for text to appear/disappear, or for an interval. **Avoid arbitrary waits**; prefer text/condition. |

### Power tool
| Tool | When to use |
|---|---|
| `browser_run_code_unsafe(code)` | Execute arbitrary Playwright code in the browser's Node context. **Only available in some MCP configurations.** Required for true isolated `BrowserContext` parallelism, route interception, network throttling, geolocation override, clock control. If unavailable, fall back to `browser_evaluate` for what can be done in-page. |

---

## Pattern: minimize round-trips

Every MCP call has latency. A specialist that calls 1000 tools will be slow. Patterns to reduce round-trips:

- **Batch via `browser_fill_form`** instead of N `browser_type` calls.
- **Read state in bulk via `browser_evaluate`**: pull DOM, storage, cookies, URL, network state in one call returning a JSON blob.
- **Use `browser_snapshot` once** per page, then act on the refs — re-snapshotting after each click is rarely needed unless the page has dramatically changed.
- **Run multi-step JS sequences via `browser_evaluate`**: setup → action → readback in one call instead of three.

### Example: state-snapshot helper
```js
// browser_evaluate body that returns a comprehensive state blob
() => ({
  url: location.href,
  title: document.title,
  bodyText: document.body.innerText.slice(0, 2000),
  cookies: document.cookie,
  localStorage: Object.fromEntries(Object.entries(localStorage)),
  sessionStorage: Object.fromEntries(Object.entries(sessionStorage)),
  performance: {
    nav: performance.getEntriesByType('navigation')[0],
    memory: performance.memory && { used: performance.memory.usedJSHeapSize, total: performance.memory.totalJSHeapSize }
  },
  visibleText: [...document.querySelectorAll('h1,h2,h3,button,a,label,[role=heading]')].slice(0, 100).map(e => e.innerText)
})
```

Call this once before an action and once after; diff them. That's a behavioral oracle in two MCP calls.

---

## Pattern: behavioral oracle (the heart of "did anything happen?")

After every interaction, capture the world's state and compare to before. If the action's *expected* effect happened, log a `confirmed` hypothesis. If it didn't, log a `refuted` hypothesis (= finding).

Pseudocode for one probe:
```
before = browser_evaluate(state_snapshot)
hypothesis = "clicking submit will navigate to /success and set a 'last_order_id' cookie"
browser_click(submitButton)
browser_wait_for("Success", time:5)
after = browser_evaluate(state_snapshot)
diff = (after.url, after.cookies, after.networkRequests since before)
if hypothesis matches diff: record confirmed
else: file finding with both states + the diff
```

The bug shapes this catches:
- **Silent failures:** action ran, server returned 200, but the data didn't actually change → diff is empty
- **Spurious side effects:** action did the right thing AND unexpected things (logging out, mutating other state)
- **UI lies:** UI shows success, but network shows the request errored or never happened
- **Confused state:** URL says /step3 but body still shows step2 content

---

## Pattern: parallel browser contexts (when `browser_run_code_unsafe` is available)

To run multiple specialists in parallel without trampling, each spawns its own `BrowserContext`. Skeleton:

```js
// Inside browser_run_code_unsafe — runs in Playwright's Node context
const context = await browser.newContext({
  // Per-specialist isolation:
  storageState: undefined,  // fresh cookies/localStorage
  viewport: { width: 1280, height: 800 },
  // Set per-specialist overrides:
  geolocation: ...,
  locale: ...,
  timezoneId: ...,
});
const page = await context.newPage();
// ... do testing ...
await context.close();
```

Each specialist has its own cookies, storage, cache. They don't see each other.

**Fallback** (when `browser_run_code_unsafe` is unavailable):
Specialists' MCP calls serialize through the one browser. The dispatch is still parallel at the Agent level — specialists *reason* in parallel — but their `browser_*` MCP calls form a queue. Wall-clock is longer but correctness is unaffected.

---

## Pattern: network mocking / throttling / failure injection

Available only with `browser_run_code_unsafe` (or `chrome-devtools-mcp` if loaded).

```js
// Throttle to slow-3G-like
await page.route('**/*', async (route) => {
  await new Promise(r => setTimeout(r, 1000));  // 1s latency
  return route.continue();
});

// Inject 500 for one endpoint
await page.route('**/api/orders', (route) => route.fulfill({ status: 500, body: 'Internal Server Error' }));

// Drop a specific request entirely (simulate network outage)
await page.route('**/api/profile', (route) => route.abort());

// Inject malformed JSON
await page.route('**/api/me', (route) => route.fulfill({ status: 200, body: '{"x":' }));
```

Without `browser_run_code_unsafe`, simulate failures by:
- `browser_evaluate(() => navigator.serviceWorker.controller && navigator.serviceWorker.controller.postMessage(...))` — if the app uses a service worker
- `browser_evaluate(() => { window.fetch = () => Promise.reject(new TypeError('Failed')) })` — global fetch shim (crude but works)

---

## Pattern: detect SPA framework via JS bundle hints

Run via `browser_evaluate`:

```js
() => ({
  next: typeof window.__NEXT_DATA__ !== 'undefined',
  remix: typeof window.__remixContext !== 'undefined',
  nuxt: typeof window.__NUXT__ !== 'undefined',
  react: typeof window.React !== 'undefined' || !!document.querySelector('[data-reactroot], [data-reactid]'),
  vue: typeof window.Vue !== 'undefined' || !!document.querySelector('[data-v-]'),
  angular: typeof window.ng !== 'undefined' || !!document.querySelector('[ng-version]'),
  svelte: !!document.querySelector('[data-svelte]'),
  htmx: typeof window.htmx !== 'undefined',
  alpine: typeof window.Alpine !== 'undefined',
  stimulus: typeof window.Stimulus !== 'undefined',
})
```

Useful for the Cartographer to label framework with confidence.

---

## Pattern: read application state without source access

For each major SPA framework, there are known ways to peek at internal state.

**Next.js / React 18+:**
```js
() => window.__NEXT_DATA__ && window.__NEXT_DATA__.props
```

**Redux:**
```js
() => window.__REDUX_DEVTOOLS_EXTENSION__ && window.__REDUX_DEVTOOLS_EXTENSION__.connect().store?.getState()
// or, more reliably, the Redux DevTools fiber-style attach (varies)
```

**React fiber walk (no extension needed):**
```js
() => {
  const root = document.querySelector('#__next, #root, #app');
  const fiberKey = Object.keys(root).find(k => k.startsWith('__reactFiber') || k.startsWith('__reactInternalInstance'));
  return fiberKey ? 'fiber found at ' + fiberKey : 'no react fiber detected';
}
```

These let the App Logic specialist verify "the UI shows 5, but the React state says 6" type findings.

---

## Pattern: clock control

When testing things that expire (sessions, tokens, "5 minutes ago" timestamps):

With `browser_run_code_unsafe`:
```js
await page.clock.install({ time: new Date('2026-01-01') });
await page.clock.fastForward('15:00');  // jump 15 minutes
```

Without it: the specialist documents "I cannot advance the clock, so I cannot verify token expiry deterministically" and treats it as a limitation.

---

## Pattern: keyboard-only navigation audit (a11y specialist)

```
1. browser_navigate to the page
2. browser_press_key('Tab') N times — record where focus lands at each step
3. After every Tab, browser_evaluate(() => document.activeElement.outerHTML.slice(0, 200)) — log focus
4. Check: is every interactive element reachable? Is the focus order logical? Any focus traps?
5. browser_press_key('Enter') / 'Space' on each focused element — does it activate?
6. browser_press_key('Escape') — does it close modals?
```

Findings shapes:
- Element not reachable by keyboard (interactive but no `tabindex` and no native interactive role)
- Focus traps inside a modal (Tab cycles only within the modal — that's correct; flag if Tab escapes)
- Focus invisible (`outline:none` with no `:focus-visible` replacement)
- Skip-link missing or broken

---

## Pattern: visual diff for regression

After every distinct page is captured, the Reporter uses simple `git`-style diffs or a pixel-diff library externally. Specialists shouldn't do their own diffing — just capture screenshots with consistent filenames so Reporter can pair them across runs.

Naming convention: `artifacts/<specialist-id>/<short-page-id>-<short-state-id>.png`

Example: `artifacts/responsive/login-1280x800.png`, `artifacts/responsive/login-320x568.png`.

---

## Pattern: capturing evidence per finding

Every finding's `evidence` block should be readable cold. Aim for:

- **At least one screenshot** showing the problem
- **The exact network requests** that participated (method, URL, status, body snippet — redact credentials)
- **Any console errors** that fired during the reproduction
- **A short DOM snippet** showing the offending element (`<input name="password" autocomplete="on">`)
- **The reproduction steps** in a numbered list, executable by a human in <5 min

Specialists who skip evidence have findings the Reporter can't include credibly. Meta-Auditor flags this.

---

## Pattern: testing destructive actions safely

When testing things like "delete account" or "remove all items":

1. **Do it in a test account**, not the primary account whose credentials the user provided. If only one account exists, document this as a limitation and DON'T DELETE.
2. **Snapshot state before** so you can describe what's gone.
3. **Confirm the action took effect** (refresh, check it's gone) — that's a finding either way:
   - If it took effect: behavior confirmed; flag UX issues (no confirmation? no undo?)
   - If it didn't: a silent-failure finding
4. **Never** test "delete everything" / "drop table" / "factory reset" on a user-supplied account. If the only way to test it is via a dedicated test account that doesn't exist, document the gap.

Hard invariant: the skill **never** persists destructive changes intentionally. If you accidentally delete real data, that's a defect in the skill, not a finding.

---

## Pattern: graceful degradation when MCP is partially available

The `mcp__playwright__*` tool set may vary by configuration. Defensive pattern:

1. Try the tool you want.
2. If it returns "tool not available" or similar, fall back:
   - `browser_run_code_unsafe` unavailable → `browser_evaluate` in-page only; flag advanced patterns as "not exercised."
   - `browser_take_screenshot` failing → describe what was seen in `evidence.domSnippets` instead.
   - `browser_network_requests` empty → may indicate the browser hasn't navigated yet; `browser_navigate` first.
3. Never silently skip. Every unavailable capability becomes a `limitations[]` entry in the specialist's output.

---

## Tool selection cheat-sheet (per common task)

| Task | First tool to reach for |
|---|---|
| "Did anything change after I clicked?" | `browser_evaluate(state_snapshot)` before + after, diff |
| "What's on this page?" | `browser_snapshot()` |
| "What did the network do?" | `browser_network_requests()` |
| "Any JS errors?" | `browser_console_messages(level:'error')` |
| "Fill out this form" | `browser_fill_form([...])` |
| "Click button X" | `browser_snapshot()` for the ref, then `browser_click(ref)` |
| "Test mobile layout" | `browser_resize(320, 568)` then `browser_take_screenshot` |
| "Test keyboard nav" | `browser_press_key('Tab')` in a loop, evaluate focus |
| "Test the API directly" | `browser_evaluate(() => fetch(...).then(r => r.text()))` |
| "Capture the bug visually" | `browser_take_screenshot(fullPage:true)` |
| "Reset to clean state" | `browser_evaluate(() => { localStorage.clear(); sessionStorage.clear(); document.cookie.split(';').forEach(c => document.cookie = c.split('=')[0]+'=;expires=Thu, 01 Jan 1970') })` then `browser_navigate(baseUrl)` |
| "Simulate slow network" | `browser_run_code_unsafe(page => page.route('**/*', r => setTimeout(()=>r.continue(), 1000)))` |
| "Test offline" | `browser_run_code_unsafe(page => page.context().setOffline(true))` |
| "Take a finding-worthy screenshot" | `browser_take_screenshot({fullPage:true, filename:'auth-001-bug.png'})` |

---

## Anti-patterns

- **Click without a snapshot.** Refs from a stale snapshot fail. Re-snapshot if the page changed.
- **Wait for time instead of condition.** `browser_wait_for(time:2)` is brittle; `browser_wait_for("text on success page")` is reliable.
- **Take a screenshot and call it evidence.** Pair it with network + console + state snapshots; one screenshot without context is hard to act on.
- **Re-implement framework state inspection per probe.** Build the state-snapshot helper once; reuse.
- **Polling `browser_console_messages` only at the end.** Errors during a 5-minute test get jumbled with errors from the next probe. Snapshot before and after each interaction.
- **Trusting `browser_navigate` to wait for ready.** It returns when the navigation completed at network level; the app may still be hydrating. Follow with `browser_wait_for("known-text")` or `browser_snapshot()`.
