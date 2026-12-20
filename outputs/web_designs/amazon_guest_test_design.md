# Amazon.in Guest Flow — Test Design

## 1. Artifact Metadata

| Field | Value |
|---|---|
| Flow | `amazon` — `outputs/flows/amazon.json` (12 steps) |
| Requirement | `outputs/requirements/amazon_requirement.md` |
| Machine-readable design | `outputs/web_designs/amazon_guest_test_design.json` |
| Viewport | `1440x900` headed Chromium |
| Cases | 17 total |
| Execution candidates | TC-AMZ-001 through TC-AMZ-014 (TC-AMZ-014 = platform replay evidence) |
| Blocked / design-only | TC-AMZ-015, TC-AMZ-016, TC-AMZ-017 |
| Traceability | All 9 requirement IDs (`REQ-AMZ-001` … `REQ-AMZ-009`) covered; all 12 flow steps referenced |

This design is derived only from the observed requirement and recorded flow. Inferred items are explicitly labeled; unobserved behavior is not invented.

## 2. Summary

| Category | Count | Cases |
|---|---:|---|
| Positive | 13 | TC-AMZ-001–008, TC-AMZ-010–014 |
| Boundary | 1 | TC-AMZ-009 |
| Integration | 2 | TC-AMZ-015, TC-AMZ-016 |
| Security | 1 | TC-AMZ-017 |

| Priority | Count | Cases |
|---|---:|---|
| P0 | 11 | TC-AMZ-001, 002, 003, 004, 005, 006, 007, 008, 013, 014, 015 |
| P1 | 6 | TC-AMZ-009, 010, 011, 012, 016, 017 |

**Design-only cases (4):** TC-AMZ-009 (boundary extension), TC-AMZ-015, TC-AMZ-016, TC-AMZ-017 (auth/checkout blockers).

**Blocked cases (3):** TC-AMZ-015, TC-AMZ-016, TC-AMZ-017 — require a dedicated Amazon test account, OTP/2FA, and/or post-login checkout data. No automated execution is attempted without those dependencies.

## 3. Modules and Requirement Coverage

| Module | Requirement IDs | Test Cases |
|---|---|---|
| Category Navigation | REQ-AMZ-001, REQ-AMZ-002, REQ-AMZ-003 | TC-AMZ-001, TC-AMZ-002, TC-AMZ-003, TC-AMZ-004 |
| Price Filter | REQ-AMZ-004 | TC-AMZ-005 |
| Product Detail | REQ-AMZ-005 | TC-AMZ-006 |
| Quantity | REQ-AMZ-006 | TC-AMZ-007, TC-AMZ-008, TC-AMZ-009, TC-AMZ-013 |
| Product Information | REQ-AMZ-007 | TC-AMZ-010, TC-AMZ-011, TC-AMZ-012 |
| Buy Now / Authentication Gate | REQ-AMZ-008 | TC-AMZ-013, TC-AMZ-015, TC-AMZ-016, TC-AMZ-017 |
| End-to-End Replay | REQ-AMZ-009 | TC-AMZ-014 |

### Requirement Coverage Matrix

| Requirement | Cases |
|---|---|
| REQ-AMZ-001 Open All Categories menu | TC-AMZ-001, TC-AMZ-014 |
| REQ-AMZ-002 Expand Electronics / Headphones landing | TC-AMZ-002, TC-AMZ-003, TC-AMZ-014 |
| REQ-AMZ-003 Mobiles & Accessories top-nav category | TC-AMZ-004, TC-AMZ-014 |
| REQ-AMZ-004 Price filter | TC-AMZ-005, TC-AMZ-014 |
| REQ-AMZ-005 Open recorded UNIQSHINE product page | TC-AMZ-006, TC-AMZ-014 |
| REQ-AMZ-006 Quantity selection 4 | TC-AMZ-007, TC-AMZ-008, TC-AMZ-009, TC-AMZ-013, TC-AMZ-014 |
| REQ-AMZ-007 Product-information expanders | TC-AMZ-010, TC-AMZ-011, TC-AMZ-012, TC-AMZ-014 |
| REQ-AMZ-008 Buy Now guest auth gate | TC-AMZ-013, TC-AMZ-014, TC-AMZ-015, TC-AMZ-016, TC-AMZ-017 |
| REQ-AMZ-009 Deterministic 12-step replay | TC-AMZ-014 |

### Dependency Graph

```text
TC-AMZ-001 -> TC-AMZ-002 -> TC-AMZ-003 -> TC-AMZ-004 -> TC-AMZ-005
TC-AMZ-005 (logical) -> TC-AMZ-006
TC-AMZ-006 -> TC-AMZ-007 -> TC-AMZ-008 -> TC-AMZ-013 -> TC-AMZ-015 -> TC-AMZ-016
TC-AMZ-006 -> TC-AMZ-009
TC-AMZ-006 -> TC-AMZ-010 / TC-AMZ-011 / TC-AMZ-012
TC-AMZ-013 -> TC-AMZ-017
TC-AMZ-001..013 -> TC-AMZ-014 (end-to-end replay)
TC-AMZ-013 (+ TC-AMZ-015 for checkout) -> TC-AMZ-016
```

Executable cases run in isolated browser contexts. When a case's precondition is a specific page, that page is loaded directly using the observed URL so isolation does not force repeated menu traversal. Logical dependencies remain documented for full-flow runs.

## 4. Test Cases

### TC-AMZ-001 — Open All Categories menu from homepage
- **Module / Category / Priority:** Category Navigation / Positive / P0
- **Flow steps:** 1
- **Preconditions:** Fresh signed-out browser context; homepage `https://www.amazon.in/` loaded.
- **Steps:**
  1. Click `Open All Categories menu` (`#nav-hamburger-menu`).
- **Expected results:**
  - All Categories side menu opens.
  - Visible menu exposes button `TV, Appliances, Electronics`.
  - URL path remains `/`.
- **Notes:** Observed duplicate hidden/visible menu markup; use hit-testable controls.

### TC-AMZ-002 — Expand TV, Appliances, Electronics submenu without leaving homepage
- **Module / Category / Priority:** Category Navigation / Positive / P0
- **Flow steps:** 1–2
- **Preconditions:** Fresh signed-out browser context; homepage loaded.
- **Steps:**
  1. Click `Open All Categories menu`.
  2. Click visible role=`button` `TV, Appliances, Electronics` inside the open menu.
- **Expected results:**
  - URL path remains `/`.
  - Submenu exposes visible `Headphones` link to `node=1388921031`.
- **Notes:** The item renders as an anchor with empty `href` but exposes role `button`.

### TC-AMZ-003 — Navigate to Headphones landing page from category menu
- **Module / Category / Priority:** Category Navigation / Positive / P0
- **Flow steps:** 1–3
- **Preconditions:** Fresh signed-out browser context; homepage loaded.
- **Test data:** `category_node = 1388921031`
- **Steps:**
  1. Open All Categories menu.
  2. Click `TV, Appliances, Electronics`.
  3. Click the hit-testable `Headphones` menu link (second duplicate, `nth=1`).
- **Expected results:**
  - Navigates to `/gp/browse.html` with query `node=1388921031`.
  - Title contains `Headphones` (observed: `Earphones: Buy Headphones Online with Up to 60% OFF`).
- **Notes:** Two `Headphones` links share the same bounding box; only the second passes hit-testing.

### TC-AMZ-004 — Navigate to Mobiles & Accessories category from top navigation
- **Module / Category / Priority:** Category Navigation / Positive / P0
- **Flow steps:** 4
- **Preconditions:** Headphones landing page loaded at `https://www.amazon.in/gp/browse.html?node=1388921031&ref_=nav_em_sbc_tvelec_headphones_0_2_9_4` (direct setup for isolation).
- **Test data:** `target_node = 1389401031`
- **Steps:**
  1. Click top-navigation text `Mobiles & Accessories`.
- **Expected results:**
  - Navigates to `/b/` with query `node=1389401031`.
  - Title references mobile phones (observed: `Buy Mobile Phones Online at Best Prices — Amazon.in Great Indian Summer Sale 2026`).

### TC-AMZ-005 — Apply ₹10,000 - ₹20,000 price filter and reach refined results
- **Module / Category / Priority:** Price Filter / Positive / P0
- **Flow steps:** 5
- **Preconditions:** Mobiles & Accessories category page loaded at `https://www.amazon.in/b/?_encoding=UTF8&node=1389401031&ref_=sv_top_elec_mega_1`.
- **Test data:** facet `₹10,000 - ₹20,000`; expected refinement `p_36:1000000-2000000`.
- **Steps:**
  1. Scroll the price facet into view.
  2. Click the exact price facet text.
- **Expected results:**
  - Navigates to `/s`.
  - Query `rh` contains `n:1389401031` and `p_36:1000000-2000000`.
  - At least one search result card is rendered (`div[data-component-type="s-search-result"]`).
- **Notes:** Facet sat below the viewport fold in observed runs and required scroll-into-view before clicking.

### TC-AMZ-006 — Open recorded UNIQSHINE product page via canonical ASIN URL
- **Module / Category / Priority:** Product Detail / Positive / P0
- **Flow steps:** 6
- **Preconditions:** Fresh signed-out browser context; product URL reachable.
- **Test data:** `https://www.amazon.in/UNIQSHINE-Wireless-Charging-Minimalist-Kickstand/dp/B0HT5ZGP8X/ref=sr_1_1_sspa`, ASIN `B0HT5ZGP8X`.
- **Steps:**
  1. Navigate to the recorded canonical product URL.
- **Expected results:**
  - URL path contains `/dp/B0HT5ZGP8X`.
  - Title contains `UNIQSHINE Phone Case for Samsung Galaxy Z Fold 8`.
  - Visible purchase controls include `#a-autoid-0-announce` and `#buy-now-button`.
- **Notes:** Original step 6 clicked a rotating sponsored result that was absent in later runs; replay uses deterministic navigation to the recorded ASIN. Marked as a repair in the requirement.

### TC-AMZ-007 — Open quantity dropdown and expose option 4
- **Module / Category / Priority:** Quantity / Positive / P0
- **Flow steps:** 7
- **Preconditions:** Product detail page for ASIN `B0HT5ZGP8X` loaded.
- **Test data:** initial quantity `1`; target option `4`.
- **Steps:**
  1. Click quantity summary `#a-autoid-0-announce > span:nth-of-type(2)` (label `1`).
- **Expected results:**
  - Quantity dropdown opens.
  - Option `#quantity_3` is visible with label `4`.
  - Announcement text is `Quantity:1` while open.
- **Notes:** Observed after click: `#quantity_3` count=1 and visible.

### TC-AMZ-008 — Select quantity 4 and verify UI and native control state
- **Module / Category / Priority:** Quantity / Positive / P0
- **Flow steps:** 7–8
- **Preconditions:** Product detail page for ASIN `B0HT5ZGP8X` loaded.
- **Test data:** target quantity `4`.
- **Steps:**
  1. Click quantity summary `1`.
  2. Click option `#quantity_3` (label `4`).
- **Expected results:**
  - Native select `#quantity` value is `4`.
  - Visible summary `#a-autoid-0-announce` reads `Quantity:4`.
  - URL remains on the product detail page.

### TC-AMZ-009 — Quantity default is 1 and selectable range is 1 through 30
- **Module / Category / Priority:** Quantity / Boundary / P1
- **Flow steps:** 7–8 (derived from observed control state; not an explicit recorded action)
- **Design-only:** Yes — boundary extension.
- **Preconditions:** Product detail page for ASIN `B0HT5ZGP8X` loaded.
- **Test data:** min `1`, max `30`, default `1`.
- **Steps:**
  1. Inspect native `#quantity` options and initial dropdown summary text.
- **Expected results:**
  - Default native value is `1`.
  - Initial summary reads `Quantity:1`.
  - Options values are exactly `1` through `30`.
- **Notes:** Initial state and 1–30 range were observed in diagnostics; no new behavior is assumed.

### TC-AMZ-010 — Expand Materials & Care to reveal product material details
- **Module / Category / Priority:** Product Information / Positive / P1
- **Flow steps:** 9
- **Preconditions:** Product detail page loaded.
- **Test data:** expected content `Enclosure Material` = `Leather`; `Product Finish Type` = `Metallic`.
- **Steps:**
  1. Click expander header role=`button` `Materials & Care`.
  2. Verify `aria-expanded` and associated expander content.
- **Expected results:**
  - `aria-expanded` changes `false` → `true`.
  - Expander content becomes visible and contains `Enclosure Material: Leather` and `Product Finish Type: Metallic`.
- **Notes:** Flow recorded the click; expansion/content assertion is an inferred-detail verification grounded in observed HTML.

### TC-AMZ-011 — Expand Style to reveal color detail
- **Module / Category / Priority:** Product Information / Positive / P1
- **Flow steps:** 10
- **Preconditions:** Product detail page loaded.
- **Test data:** expected content `Color` = `Kevlar -Silver- Black`.
- **Steps:**
  1. Click expander header role=`button` `Style`.
  2. Verify `aria-expanded` and content.
- **Expected results:**
  - `aria-expanded` changes `false` → `true`.
  - Content becomes visible and contains `Color: Kevlar -Silver- Black`.

### TC-AMZ-012 — Expand Features & Specs to reveal compatibility and resistance details
- **Module / Category / Priority:** Product Information / Positive / P1
- **Flow steps:** 11
- **Preconditions:** Product detail page loaded.
- **Test data:** `Compatible Phone Models` = `Samsung Galaxy Z-Fold 8`; `Water Resistance Level` = `Not Water Resistant`.
- **Steps:**
  1. Click expander header role=`button` `Features & Specs`.
  2. Verify `aria-expanded` and content.
- **Expected results:**
  - `aria-expanded` changes `false` → `true`.
  - Content becomes visible and contains `Compatible Phone Models: Samsung Galaxy Z-Fold 8` and `Water Resistance Level: Not Water Resistant`.

### TC-AMZ-013 — Guest Buy Now redirects to Sign in with buy-now context preserved
- **Module / Category / Priority:** Buy Now / Authentication Gate / Positive / P0
- **Flow steps:** 7, 8, 12
- **Preconditions:** Product detail page loaded; quantity 4 selected via dropdown.
- **Test data:** ASIN `B0HT5ZGP8X`; quantity `4`; expected return path `/checkout/entry/buynow`.
- **Steps:**
  1. Open quantity dropdown and select `4`.
  2. Click `#buy-now-button` (`Buy Now`).
  3. Verify redirected Sign in page and `openid.return_to` query context.
- **Expected results:**
  - URL path is `/ap/signin`.
  - Title is `Sign in`; body includes `Sign in or create account` and `Enter mobile number or email`.
  - `openid.return_to` targets `/checkout/entry/buynow` with `ASIN=B0HT5ZGP8X`, `quantity=4`, `isBuyNow=1`, `items[0.base][asin]=B0HT5ZGP8X`, `items[0.base][quantity]=4`.
  - No order confirmation is shown; guest is gated at sign-in.
- **Notes:** Price observed in redirect params (`₹3,899.00` INR) is dynamic and not asserted. Full sign-in URL contains session/CSRF parameters and must not be logged or stored verbatim.

### TC-AMZ-014 — Recorded 12-step Amazon flow replays end-to-end in one headed session
- **Module / Category / Priority:** End-to-End Replay / Positive / P0
- **Flow steps:** 1–12
- **Preconditions:** `outputs/flows/amazon.json` valid; headed Chromium available.
- **Steps:**
  1. Run `python main.py web replay --flow amazon --no-prompt` (headed by default).
- **Expected results:**
  - All 12 steps report `PASSED` in one browser session.
  - Final path is `/ap/signin` with title `Sign in`.
  - Replay result saved under `outputs/web_runs/`.
- **Execution evidence already captured:** `outputs/web_runs/amazon_20261219_212806_e0b556.json` — **PASSED 12/12 in 33,443 ms**.

### TC-AMZ-015 — Continue after sign-in to buy-now checkout
- **Module / Category / Priority:** Authentication & Checkout / Integration / P0
- **Status:** Blocked / design-only; not present in recorded flow.
- **Preconditions:** Reached `/ap/signin` from Buy Now; dedicated test account credentials available via environment variable or hidden prompt; OTP/2FA handling available.
- **Steps:**
  1. Enter valid test mobile/email on Sign in page.
  2. Continue and complete OTP/2FA if prompted.
- **Expected results (design target, unobserved):** Authentication succeeds; browser reaches buy-now checkout preserving ASIN `B0HT5ZGP8X` and quantity 4.
- **Blocker:** No authenticated test account or OTP available. Do not paste secrets in chat.

### TC-AMZ-016 — Complete checkout and reach order confirmation
- **Module / Category / Priority:** Authentication & Checkout / Integration / P1
- **Status:** Blocked / design-only; not present in recorded flow.
- **Preconditions:** TC-AMZ-015 completed with authenticated session; saved address and payment method configured in test account.
- **Steps:**
  1. Proceed through checkout and payment.
  2. Place order.
- **Expected results (design target, unobserved):** Order confirmation is displayed with an order identifier.
- **Blocker:** Post-login checkout and order confirmation were not observed; requires account, address, and payment setup.

### TC-AMZ-017 — Reject invalid sign-in credentials with a visible validation message
- **Module / Category / Priority:** Authentication & Checkout / Security / P1
- **Status:** Blocked / design-only; not present in recorded flow.
- **Preconditions:** Reached `/ap/signin`; dedicated test identity available.
- **Steps:**
  1. Enter invalid test mobile/email and continue.
- **Expected results:** Sign-in is rejected and no authenticated session is established; a visible validation/error message is shown. Exact message is unobserved (open question) and must be captured before exact-text assertions.
- **Blocker:** Authentication behavior/copy was not observed; no real credentials should be used.

## 5. Duplicate-Prevention Review

Each case owns a distinct primary behavior: menu open, submenu expansion, Headphones navigation, category switch, price filter, product open, quantity open, quantity selection, quantity bounds, three distinct expanders, Buy Now auth gate, full end-to-end replay, and three distinct blocked post-authentication behaviors. Shared assertions appear only at different scope (focused case vs. E2E replay).

## 6. Execution Approach

1. Execute TC-AMZ-001 through TC-AMZ-013 in headed Chromium using **one browser process with a fresh isolated context/page per case**.
2. Use the already-executed headed platform replay for TC-AMZ-014 (`amazon_20261219_212806_e0b556.json`).
3. Mark TC-AMZ-015, TC-AMZ-016, TC-AMZ-017 **Blocked** without launching them.
4. Save execution evidence JSON under `outputs/web_runs/` and the human-readable execution report under `outputs/reports/`; attach failure screenshots under `outputs/screenshots/` if any case fails.
