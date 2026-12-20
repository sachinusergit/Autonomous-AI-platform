# Amazon.in Guest Flow — Test Execution Report

## 1. Execution Summary

| Field | Value |
|---|---|
| Flow | `amazon` (`outputs/flows/amazon.json`, 12 steps) |
| Requirement | `outputs/requirements/amazon_requirement.md` |
| Test design | `outputs/web_designs/amazon_guest_test_design.json` / `.md` |
| Execution evidence (JSON) | `outputs/web_runs/amazon_guest_test_execution_20261219_213744.json` |
| Executed at (UTC) | `2026-12-19T21:37:44Z` → `2026-12-19T21:41:07Z` |
| Browser | Headed Chromium; one browser process; fresh isolated context per executed case |
| Viewport | `1440x900` |
| Total cases | **17** |
| Passed | **14** |
| Failed | **0** |
| Blocked | **3** |
| Not run | **0** (blocked cases marked Blocked, not executed) |

**Result:** All 14 executable guest-flow cases passed. The 3 remaining cases are blocked on authentication/checkout dependencies that were not observed and for which no test account or OTP is available.

### Counts by Category

| Category | Total | Passed | Blocked |
|---|---:|---:|---:|
| Positive | 13 | 13 | 0 |
| Boundary | 1 | 1 | 0 |
| Integration | 2 | 0 | 2 |
| Security | 1 | 0 | 1 |

### Timing

- TC-AMZ-001 through TC-AMZ-013 (headed, isolated contexts): **13/13 Passed**, cumulative case duration **187,101 ms** (~3m 7s), wall clock **202.5 s**.
- TC-AMZ-014 (existing headed platform replay): **PASSED 12/12 steps** in **33,443 ms** (`outputs/web_runs/amazon_20261219_212806_e0b556.json`).
- Blocked cases: not executed (0 ms).

## 2. Case Results

| Case | Title | Category | Priority | Status | Evidence Summary |
|---|---|---|---|---|---|
| TC-AMZ-001 | Open All Categories menu from homepage | Positive | P0 | **Passed** | Menu visible; `TV, Appliances, Electronics` button visible; URL path `/`. |
| TC-AMZ-002 | Expand TV, Appliances, Electronics submenu without leaving homepage | Positive | P0 | **Passed** | Headphones link visible after expansion; URL path remained `/`. |
| TC-AMZ-003 | Navigate to Headphones landing page from category menu | Positive | P0 | **Passed** | URL path `/gp/browse.html`, `node=1388921031`; title `Earphones: Buy Headphones Online with Up to 60% OFF`. |
| TC-AMZ-004 | Navigate to Mobiles & Accessories category from top navigation | Positive | P0 | **Passed** | URL path `/b/`, `node=1389401031`; title `Buy Mobile Phones Online at Best Prices — Amazon.in Great Indian Summer Sale 2026`. |
| TC-AMZ-005 | Apply ₹10,000 - ₹20,000 price filter and reach refined results | Positive | P0 | **Passed** | URL path `/s`; `rh=n:1389401031,p_36:1000000-2000000`; 24 result cards rendered. |
| TC-AMZ-006 | Open recorded UNIQSHINE product page via canonical ASIN URL | Positive | P0 | **Passed** | Product URL path `/UNIQSHINE-Wireless-Charging-Minimalist-Kickstand/dp/B0HT5ZGP8X/ref=sr_1_1_sspa`; UNIQSHINE title; quantity trigger and `#buy-now-button` visible. |
| TC-AMZ-007 | Open quantity dropdown and expose option 4 | Positive | P0 | **Passed** | Option `#quantity_3` visible with text `4`; open summary `Quantity:1`. |
| TC-AMZ-008 | Select quantity 4 and verify UI and native control state | Positive | P0 | **Passed** | Native `#quantity` value `4`; summary `Quantity:4`; URL unchanged. |
| TC-AMZ-009 | Quantity default is 1 and selectable range is 1 through 30 | Boundary | P1 | **Passed** | Default `1`; summary `Quantity:1`; 30 contiguous options `1`–`30`. |
| TC-AMZ-010 | Expand Materials & Care to reveal product material details | Positive | P1 | **Passed** | `aria-expanded` `false` → `true`; content visible with `Enclosure Material`, `Leather`, `Product Finish Type`, `Metallic`. |
| TC-AMZ-011 | Expand Style to reveal color detail | Positive | P1 | **Passed** | `aria-expanded` `false` → `true`; content visible with `Color`, `Kevlar -Silver- Black`. |
| TC-AMZ-012 | Expand Features & Specs to reveal compatibility and resistance details | Positive | P1 | **Passed** | `aria-expanded` `false` → `true`; content visible with `Compatible Phone Models`, `Samsung Galaxy Z-Fold 8`, `Water Resistance Level`, `Not Water Resistant`. |
| TC-AMZ-013 | Guest Buy Now redirects to Sign in with buy-now context preserved | Positive | P0 | **Passed** | Redirected to `/ap/signin` (title `Sign in`); sign-in copy present; `openid.return_to` path `/checkout/entry/buynow` with ASIN `B0HT5ZGP8X`, quantity `4`, `isBuyNow=1`, item ASIN `B0HT5ZGP8X`, item quantity `4`; no order confirmation observed. |
| TC-AMZ-014 | Recorded 12-step Amazon flow replays end-to-end in one headed session | Positive | P0 | **Passed** | Existing platform replay: 12/12 steps passed, 33,443 ms, final path `/ap/signin`, title `Sign in`. |
| TC-AMZ-015 | Continue after sign-in to buy-now checkout | Integration | P0 | **Blocked** | Requires dedicated Amazon test account credentials and OTP/2FA; post-login behavior not observed. |
| TC-AMZ-016 | Complete checkout and reach order confirmation | Integration | P1 | **Blocked** | Depends on TC-AMZ-015 plus saved address/payment; checkout/order confirmation not observed. |
| TC-AMZ-017 | Reject invalid sign-in credentials with a visible validation message | Security | P1 | **Blocked** | Requires dedicated test identity; exact sign-in validation message unobserved. Not executed. |

## 3. Detailed Evidence Notes

### TC-AMZ-013 — Buy Now Redirect Context

- Final path: `/ap/signin`; title: `Sign in`.
- Body contained `Sign in or create account` and `Enter mobile number or email`.
- Parsed `openid.return_to`:
  - Path: `/checkout/entry/buynow`
  - `ASIN=B0HT5ZGP8X`
  - `quantity=4`
  - `isBuyNow=1`
  - `items[0.base][asin]=B0HT5ZGP8X`
  - `items[0.base][quantity]=4`
- No order confirmation text was observed.
- Full redirect URL containing session/CSRF parameters was intentionally not stored in this report or the design artifact.

### TC-AMZ-010/011/012 — Expander Verification

The recorded flow only clicked the expander headers. Execution added observed-detail assertions grounded in the page's expander markup:

- Each header started with `aria-expanded="false"`.
- After a real click, `aria-expanded="true"` and the associated `.a-expander-content` became visible.
- Verified content:
  - `Materials & Care`: `Enclosure Material` = `Leather`; `Product Finish Type` = `Metallic`.
  - `Style`: `Color` = `Kevlar -Silver- Black`.
  - `Features & Specs`: `Compatible Phone Models` = `Samsung Galaxy Z-Fold 8`; `Water Resistance Level` = `Not Water Resistant`.

### TC-AMZ-005 — Price Filter

- Exact facet: `₹10,000 - ₹20,000`.
- Facet was scrolled into view before clicking.
- Result URL `/s` carried `rh=n:1389401031,p_36:1000000-2000000`.
- 24 search result cards were rendered (`div[data-component-type="s-search-result"]`).

## 4. Blocked Cases and Site / Dependency Limitations

| Case | Blocker | What Would Be Needed |
|---|---|---|
| TC-AMZ-015 | Sign-in continuation was not observed; no dedicated Amazon test account or OTP/2FA is available. | Test account credentials resolved from environment variables or hidden prompt; OTP/2FA handling; then observe post-login checkout landing. |
| TC-AMZ-016 | Checkout/order placement was not observed; requires authenticated session plus saved address and payment method. | Test account with address/payment; scope agreement on whether order placement is allowed in test environment. |
| TC-AMZ-017 | Invalid-credential behavior and exact validation copy were not observed; requires a dedicated test identity. | Test identity and one exploratory run to capture the actual validation message before asserting exact copy. |

No real credentials or secrets were requested, entered, or stored.

## 5. Automation and Flow Repairs Applied

| Area | Change | Reason |
|---|---|---|
| `adapters/playwright/replayer.py` | Added post-navigation readiness wait: `load`, bounded `networkidle` (max 4 s), and 1 s settle after initial `goto`. | Original replay clicked the hamburger menu before Amazon page interactivity was ready, so the menu did not open and step 2 timed out. |
| `outputs/flows/amazon.json` step 3 | Changed Headphones selector to a visible-panel, hit-test-safe CSS locator using `>> nth=1`. | Two identical Headphones links existed; the first was covered. |
| `outputs/flows/amazon.json` steps 4–5 | Changed to exact `text` selectors for `Mobiles & Accessories` and `₹10,000 - ₹20,000`. | Observed target elements were `<span>` nodes; clicking auto-scrolls the below-fold price facet. |
| `outputs/flows/amazon.json` step 6 | Replaced dynamic sponsored-card click with `navigate` to the recorded canonical product URL (`B0HT5ZGP8X`). | Recorded product was a rotating sponsored ad; it was absent from filtered results in later runs. |
| `outputs/flows/amazon.json` final state | Updated `final_path` to `/ap/signin`, `final_url` to `https://www.amazon.in/ap/signin`, `final_title` to `Sign in`. | Actual observed `Buy Now` outcome for a signed-out guest; recorded final state had stayed on the product page because the browser was closed before navigation completed. |
| Flow steps 7–12 URLs | Normalized product `page_url` to canonical product URL and removed stale sponsored `dib` query string. | Deterministic, token-free replay checkpoints. |
| Unit tests | Ran `pytest tests/unit/test_web_recorder_replayer.py -q` after replayer patch. | **10 passed**. |

## 6. Verification and Artifacts

| Artifact | Path |
|---|---|
| Recorded and repaired flow | `outputs/flows/amazon.json` |
| Requirement specification | `outputs/requirements/amazon_requirement.md` |
| Test design (JSON) | `outputs/web_designs/amazon_guest_test_design.json` |
| Test design (Markdown) | `outputs/web_designs/amazon_guest_test_design.md` |
| Test execution evidence | `outputs/web_runs/amazon_guest_test_execution_20261219_213744.json` |
| Platform replay evidence | `outputs/web_runs/amazon_20261219_212806_e0b556.json` |
| Execution report | `outputs/reports/amazon_guest_test_execution_report.md` |
| Replayer | `adapters/playwright/replayer.py` |
| Unit test command | `pytest tests/unit/test_web_recorder_replayer.py -q` (10 passed) |

Failure screenshots: **none** (0 failed cases). No screenshot files were created during this test execution.

## 7. Requirement Coverage Result

| Requirement | Status | Evidence Cases |
|---|---|---|
| REQ-AMZ-001 All Categories menu opens | Verified | TC-AMZ-001, TC-AMZ-014 |
| REQ-AMZ-002 Electronics submenu / Headphones landing | Verified | TC-AMZ-002, TC-AMZ-003, TC-AMZ-014 |
| REQ-AMZ-003 Mobiles & Accessories top-nav navigation | Verified | TC-AMZ-004, TC-AMZ-014 |
| REQ-AMZ-004 Price filter applied | Verified | TC-AMZ-005, TC-AMZ-014 |
| REQ-AMZ-005 Recorded product page opens | Verified (canonical navigation repair) | TC-AMZ-006, TC-AMZ-014 |
| REQ-AMZ-006 Quantity 4 selection and state | Verified | TC-AMZ-007, TC-AMZ-008, TC-AMZ-009, TC-AMZ-013, TC-AMZ-014 |
| REQ-AMZ-007 Product-information expanders | Verified (click + expansion/content) | TC-AMZ-010, TC-AMZ-011, TC-AMZ-012, TC-AMZ-014 |
| REQ-AMZ-008 Buy Now guest auth gate | Verified through Sign in redirect; post-login blocked | TC-AMZ-013, TC-AMZ-014; TC-AMZ-015–017 blocked |
| REQ-AMZ-009 Deterministic 12-step headed replay | Verified | TC-AMZ-014 |

## 8. Remaining Open Items

1. Decide whether step 6 must click a search result or whether canonical navigation to ASIN `B0HT5ZGP8X` is the accepted deterministic replay.
2. Provide a dedicated test account + OTP path to unblock TC-AMZ-015 and TC-AMZ-016; confirm whether order placement is in scope.
3. Capture actual invalid-sign-in validation copy in an exploratory run before asserting exact text in TC-AMZ-017.
4. Confirm whether dynamic price (`₹3,899.00` observed in redirect parameters) and product availability should be asserted or excluded as volatile data.
