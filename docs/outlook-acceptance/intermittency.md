# Investigation of the two previous test failures

**17/12/2026 · Development verification · Local synthetic fixtures**

The [previous suite record](../outlook-readiness/verification.json) identified two checks that failed under load and passed in isolation. Controlled replay reproduced both symptoms without resource contention. The original failures had no event trace, so the precise scheduling of those runs remains unknown.

## Market Banner details reopened after Escape

In a disposable Chromium profile, hover the first synthetic card, focus it, wait for its history, press Escape and repaint the same quotes beneath the stationary pointer. The immediate check could pass before the browser processed layout. On **three of three** diagnostic runs, the event sequence was Escape, focus out, focus in, then `pointerover` with both movement components zero. The browser had a new target under the cursor. The popup reopened after paint in all three runs. The strengthened [original test](../../tests/test_banner_ranges_independent_qa.py) also failed on the original listener after two animation frames.

The [market strip](../../web/app.js) now handles hover through pointer movement over a different or closed card. It avoids rerendering the same open card on every movement. Tap and keyboard focus retain separate handlers. English and Hebrew Help describe dismissal across quote updates. The regression retains both immediate checks and adds a check after the repaint, retained focus, deliberate movement to the other card, its correct cached price and the unchanged two-request limit. Related tests exercise desktop and narrow layouts, keyboard, touch, stable focus with an open popup, stale responses and local retry.

## Parallel research progress

The [controlled manager](../../tests/test_parallel_research_qa.py) records a call inside `start()` before returning its job. The [coordinator](../../app/portfolio_ai_research.py) publishes a child and its security under the parent lock **after** this return. A diagnostic event barrier held the second return. At that point the fake had two calls and the parent had one published security. After releasing the barrier the parent had two. Both observations are consistent with the contract.

The test now waits on the parent’s published branch and child IDs, then checks completion and security identities from that same snapshot. It verifies two market calls, the out-of-order replacement and three total market calls, then a separate credit branch with one call. Controlled workers remain blocked until explicitly released. The five-second observation bound and concurrency limit remain unchanged. No production research scheduling logic changed.

## Repeat verification

Four concurrent pytest processes each ran the two corrected cases three times, with **12 of 12 passes per case**. The maintained focused suite below passed **59 checks** with 38 warnings. JavaScript syntax checks passed for `web/app.js` and `web/i18n.js`. The diagnostic event probes were temporary. These totals overlap the repository run and establish no live service or independent operational approval.

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m pytest -q --disable-warnings --tb=short \
  tests/test_banner_ranges_independent_qa.py tests/test_markets_pinned_independent_qa.py \
  tests/test_parallel_research_qa.py tests/test_hebrew_localization.py
```

## Other failures seen during final preparation

Four Chromium loan cases in `tests/test_account_loans_independent_qa.py` timed out in the first repository pass before login, waiting for the page's state and login element. All four passed together in isolation. The real page includes an external script before application initialization. Its timing during the failures is unknown. The shared disposable Chromium fixture now disables background networking, bypasses proxies and suppresses external DNS while retaining localhost. A local startup probe observed the login in 0.72 seconds. The 15-second browser assertion and all loan checks remain unchanged. The combined 43-test loan and release drill passed, though one isolated process reported a nonempty temporary directory at interpreter cleanup. The final suite uses fresh isolated process roots. Avoid reusing any prior test installation.

A subsequent repository run put temporary directories under an overly long path. The operating system rejected a synthetic Unix socket bind in the provider-failure test and three capacity-test setups. All four errors explicitly reported `AF_UNIX path too long`. Shortening the disposable parent avoids the operating system limit without changing socket or application behavior. The [final run](verification.json) records the complete collection separately from these attempts.
