# Amazon.in Guest Shopping Flow — Requirement Specification

## 1. Document Control

| Field | Value |
|---|---|
| Requirement ID | REQ-AMZ-GUEST-FLOW |
| Feature | Amazon.in guest browsing, product selection, quantity selection, product details, and Buy Now authentication gate |
| Source flow | `outputs/flows/amazon.json` (12 steps, viewport `1440x900`) |
| Recorded at | `2026-12-19T21:02:57Z` (headed recording session) |
| Latest verification | Headed replay PASSED 12/12 steps in 33,443 ms; run `outputs/web_runs/amazon_20261219_212806_e0b556.json` |
| Test execution | 14 Passed, 0 Failed, 3 Blocked (guest cases passed; post-login cases blocked); evidence `outputs/web_runs/amazon_guest_test_execution_20261219_213744.json`, report `outputs/reports/amazon_guest_test_execution_report.md` |
| Observation dates | 2026-12-19 / 2026-12-20 (IST local session; UTC timestamps in artifacts) |
| Target site | `https://www.amazon.in/` |
| Actor | Signed-out guest shopper (no account authenticated in the observed runs) |

### Evidence Labels

- **Observed** — directly captured from the headed browser recording, diagnostics, or successful replay.
- **Inferred** — logically implied by observed DOM or behavior but not independently asserted in replay.
- **Open question** — behavior or intent that was not observed and must not be assumed.
- **Repair** — deterministic adjustment made to the recorded automation without changing the intended user goal.

## 2. Feature Intent

Enable a signed-out guest on Amazon.in to:

1. Open the All Categories menu from the homepage.
2. Navigate through the Electronics menu to the Headphones landing page.
3. Move to the Mobiles & Accessories category using the top navigation.
4. Apply the `₹10,000 - ₹20,000` price filter to the category results.
5. Open the recorded product detail page for the UNIQSHINE phone case (ASIN `B0HT5ZGP8X`).
6. Open the quantity selector and choose quantity `4`.
7. Inspect the product-information expanders `Materials & Care`, `Style`, and `Features & Specs`.
8. Select `Buy Now`; as a signed-out guest, be redirected to Amazon Sign in to continue checkout.

The observed flow is a **browse-to-authentication-gate** journey. No order was placed, no payment was made, and no authenticated checkout step was observed.

## 3. Scope, Actors, and Environment

### In Scope (Observed)

- Guest category navigation.
- Category landing page transition.
- Price-range facet application.
- Opening a specific product detail page.
- Quantity dropdown interaction and quantity `4` selection.
- Product-information expander clicks.
- `Buy Now` click for a signed-out guest and the resulting Sign in redirect.

### Out of Scope / Not Observed

- Signing in, account creation, mobile/email entry, password, OTP, or CAPTCHA handling.
- Post-login Buy Now checkout, address selection, payment, order review, or order confirmation.
- Cart add/update/remove, wishlist, returns, or order history.
- Product availability, price-total, tax, or delivery assertions beyond the evidence explicitly listed below.

### Environment Observed

- Desktop Chromium controlled by Playwright, headed mode, viewport `1440x900`.
- Locale observed: India / INR (`₹`); delivery location displayed as `Kharagpur 721303` during the later runs.
- Guest browser context with no authenticated Amazon session.
- Amazon.in reachable without CAPTCHA or anti-bot challenge during the observed sessions.

## 4. Modules and Pages / Routes

| Module | Page / Route (Observed) | Flow Steps | Purpose |
|---|---|---|---|
| Homepage & Category Menu | `/` — `https://www.amazon.in/` | 1–2 | Open All Categories overlay and expand the Electronics submenu. |
| Headphones Landing | `/gp/browse.html` — `https://www.amazon.in/gp/browse.html?node=1388921031&ref_=nav_em_sbc_tvelec_headphones_0_2_9_4` | 3 | Intermediate category page reached after clicking `Headphones`; title observed as `Earphones: Buy Headphones Online with Up to 60% OFF`. |
| Mobiles & Accessories Category | `/b/` — `https://www.amazon.in/b/?_encoding=UTF8&node=1389401031&ref_=sv_top_elec_mega_1` | 4 | Category landing page reached from the top navigation. |
| Filtered Search Results | `/s` — `https://www.amazon.in/s?rh=n%3A1389401031%2Cp_36%3A1000000-2000000&dc&qid=...&rnid=1318502031&ref=sr_nr_p_36_3` | 5 | Results after applying category node `1389401031` and price filter `p_36:1000000-2000000`. |
| Product Detail | `/UNIQSHINE-Wireless-Charging-Minimalist-Kickstand/dp/B0HT5ZGP8X/ref=sr_1_1_sspa` | 6–12 | Observed UNIQSHINE phone-case product page; direct navigation resolves with `?th=1` appended. |
| Sign in | `/ap/signin` — `https://www.amazon.in/ap/signin` | 12 (result) | Authentication gate shown after guest clicks `Buy Now`. |

## 5. Actor Actions and Observed Flow

| Step | Action | Target / Input | Observed Result and State Change |
|---|---|---|---|
| 1 | Click | `Open All Categories Menu` / hamburger (`#nav-hamburger-menu`, visible `All`) | Category side menu opens. DOM contained duplicate hidden/visible menu markup; only the topmost hit-testable entry is clickable. URL remains `/`. |
| 2 | Click | `TV, Appliances, Electronics` (accessible role `button`; rendered as an anchor with empty `href` inside the visible menu) | Submenu area becomes available; `Materials...` submenu entries appear. URL remains `/`. |
| 3 | Click | `Headphones` menu link (`href` `/gp/browse.html?node=1388921031&ref_=nav_em_sbc_tvelec_headphones_0_2_9_4`) | Navigates to the Headphones landing page. Two identical `Headphones` links were present with the same bounding box; only the second (`nth=1`) passed hit-testing and clicked successfully. |
| 4 | Click | `Mobiles & Accessories` in the top navigation (observed target element `<span>`) | Navigates to the Mobiles & Accessories category page `/b/?...node=1389401031...`. |
| 5 | Click | Price-range facet `₹10,000 - ₹20,000` (observed target element `<span>` initially below the `900px` viewport fold; must be scrolled into view) | Navigates to search results `/s` with category node `1389401031` and price refinement `p_36:1000000-2000000`. Results page displayed 24 product cards and sort label `Bestselling` in a later run. |
| 6 | Open product | Recorded product: `UNIQSHINE Phone Case for Samsung Galaxy Z Fold 8 with Wireless Charging | Minimalist Bezel Less with 360° Magnetic Ring Kickstand (Kevlar -Silver- Black, Z-Fold 8)`, ASIN `B0HT5ZGP8X` | In the original recording, the user clicked a **sponsored** search result (`sr_1_1_sspa`). In later runs that sponsored card was absent from the same filtered results page (results instead showed mobile phones such as iQOO Z11 Lite). The flow was repaired so step 6 deterministically opens the recorded product URL directly (`navigate`). The product page loaded with title beginning `UNIQSHINE Phone Case for Samsung Galaxy Z Fold 8...` and URL ending `/dp/B0HT5ZGP8X/ref=sr_1_1_sspa?th=1`. |
| 7 | Click | Quantity selector summary `1` (`#a-autoid-0-announce > span:nth-of-type(2)`) | Quantity dropdown opens; `#quantity_3` becomes present and visible. Announcement text before selection: `Quantity:1`. |
| 8 | Click | Quantity option `4` (`#quantity_3`, label `4`) | Quantity updates to `4`. Observed native hidden select `#quantity` value `4`; dropdown summary text `Quantity:4`. Native select offered options `1` through `30`. |
| 9 | Click | `Materials & Care` | Accessible click succeeds on the expander header (`<a>` with `javascript:void(0)`). Headed test execution (TC-AMZ-010) confirmed `aria-expanded` changes `false` → `true` and content becomes visible containing `Enclosure Material: Leather` and `Product Finish Type: Metallic`. |
| 10 | Click | `Style` | Accessible click succeeds on the `Style` expander header. Headed test execution (TC-AMZ-011) confirmed `aria-expanded` changes `false` → `true` and content becomes visible containing `Color: Kevlar -Silver- Black`. |
| 11 | Click | `Features & Specs` | Accessible click succeeds on the `Features & Specs` expander header. Headed test execution (TC-AMZ-012) confirmed `aria-expanded` changes `false` → `true` and content becomes visible containing `Compatible Phone Models: Samsung Galaxy Z-Fold 8`, `Compatible Devices`, and `Water Resistance Level: Not Water Resistant`. |
| 12 | Click | `Buy Now` (`#buy-now-button`, input submit inside `#submit.buy-now`) | Signed-out guest is redirected to `https://www.amazon.in/ap/signin` (title `Sign in`). The sign-in URL's `openid.return_to` targets `/checkout/entry/buynow` with observed parameters including `ASIN=B0HT5ZGP8X`, `quantity=4`, `isBuyNow=1`, `items[0.base][asin]=B0HT5ZGP8X`, `items[0.base][quantity]=4`, price display `₹3,899.00` / amount `3899.0` / currency `INR`. Sign-in page body begins `Sign in or create account`, `Enter mobile number or email`, `Continue`. |

## 6. Inputs and Data

| Input | Value / Source | Notes |
|---|---|---|
| Starting URL | `https://www.amazon.in/` | Observed homepage. |
| Menu path | `All` → `TV, Appliances, Electronics` → `Headphones` | Steps 1–3. |
| Category switch | `Mobiles & Accessories` in top navigation | Step 4. |
| Price facet | `₹10,000 - ₹20,000` | Step 5; represented in results URL as `p_36:1000000-2000000`. |
| Product | ASIN `B0HT5ZGP8X`; canonical product URL `https://www.amazon.in/UNIQSHINE-Wireless-Charging-Minimalist-Kickstand/dp/B0HT5ZGP8X/ref=sr_1_1_sspa` | Step 6. Original recorded click target was a dynamic sponsored card; replay uses canonical navigation. |
| Quantity | `4` | Steps 7–8; observed allowed options `1`–`30` in the native select. |
| Product expanders | `Materials & Care`, `Style`, `Features & Specs` | Steps 9–11. |
| Checkout action | `Buy Now` | Step 12; signed-out redirect to `/ap/signin`. |
| Credentials | None entered | No login/OTP/password fields were part of the observed flow. |

## 7. Validations and Observed Constraints

1. **Exact text targets:** Price facet and top-nav target behavior depends on scrolling targets into view; the price facet was below the viewport fold in a `1440x900` window and was not clickable until scrolled into view.
2. **Duplicate menu markup:** The category menu DOM included duplicated hidden/visible panels/links with identical geometry. Automation must scope to the visible panel and select a hit-testable element (for `Headphones`, the second duplicate was the clickable one).
3. **Accessible-role quirk:** The visible `TV, Appliances, Electronics` menu item is an anchor with no `href` but exposes role `button`; expander headers render as anchors but were recorded and resolved as role `button` targets. Do not assume the HTML tag matches the accessible role.
4. **Dynamic sponsored content:** The recorded product card was a sponsored search result (`sr_1_1_spons` / `sr_1_1_sspa`) and rotated out of the filtered results on later runs. Product-specific replay must not depend on the first result card or generated CSS IDs.
5. **Quantity state consistency:** Selecting option `4` changed both the native `#quantity` control value to `4` and the visible dropdown summary to `Quantity:4`.
6. **Guest authentication gate:** `Buy Now` does not complete an order for a signed-out user; it routes to Amazon Sign in with the buy-now return destination and quantity/ASIN parameters preserved.
7. **Observed product-page availability:** The recorded page exposed a clickable `Buy Now` button and quantity dropdown on the product page. Raw HTTP HTML contained generic `Currently unavailable` strings in scripts, but the headed browser session showed the purchase controls and completed the flow; those strings were not treated as the displayed page state.

## 8. Expected State Changes and Postconditions

| After Step | Expected State |
|---|---|
| 1 | Homepage overlay menu is open; URL remains `https://www.amazon.in/`. |
| 2 | Electronics submenu is expanded inside the overlay; URL remains `/`. |
| 3 | Browser is on the Headphones category page (`/gp/browse.html`, node `1388921031`). |
| 4 | Browser is on the Mobiles & Accessories category page (`/b/`, node `1389401031`). |
| 5 | Browser is on `/s` with category + price refinements (`p_36:1000000-2000000`). |
| 6 | Browser is on the UNIQSHINE product detail page for ASIN `B0HT5ZGP8X`; product title contains the observed UNIQSHINE phone-case name. |
| 7 | Quantity options are open, including visible option `4`. |
| 8 | Quantity UI and underlying control show `4`; no page navigation. |
| 9–11 | Each requested product-information expander changes `aria-expanded` from `false` to `true` and reveals its content table (verified in headed execution TC-AMZ-010–012). |
| 12 | Guest is redirected to `/ap/signin`, title `Sign in`, with `openid.return_to` targeting `/checkout/entry/buynow` and preserving ASIN `B0HT5ZGP8X`, quantity `4`, and `isBuyNow=1`. No order is placed. |

## 9. Dependencies

- Amazon.in availability and normal page rendering.
- Desktop browser context with JavaScript enabled (menu, quantity dropdown, and expanders are interactive).
- Guest session state; if authenticated, `Buy Now` behavior would differ (not observed).
- Amazon location/delivery context and product availability; product offers and sponsored ads may vary by session, time, or location.
- Scrollable viewport for price facet and lower-page controls.
- For post-step-12 behavior: Amazon account credentials / OTP (not available during observation).

## 10. Assumptions

- **Verified in test execution:** The `Materials & Care`, `Style`, and `Features & Specs` controls are expander headers; clicking each changes `aria-expanded` from `false` to `true` and reveals the associated content table (TC-AMZ-010–012).
- **Inferred / repair assumption:** Marking step 6 as a direct `navigate` to the recorded ASIN is an acceptable deterministic repair for a rotating sponsored search card. This is a requirement clarification point if strict click-from-search-results is mandatory.
- **Observed as session data:** The sign-in return URL contained price `₹3,899.00` and quantity `4`; price should be treated as dynamic data, not a hard-coded invariant, unless the test is explicitly a price-specific test.
- The `/s` results URL includes ephemeral parameters such as `qid`; tests should validate stable path and refinement parameters rather than exact ephemeral query strings.

## 11. Open Questions

1. **Step 6 strictness:** Must replay click a search result card, or is canonical navigation to the recorded product acceptable? The recorded sponsored card is no longer present in filtered results.
2. **Post-login checkout:** What are the expected checkout, address, payment, and order-confirmation states after sign-in? Not observed; requires a test account and OTP handling.
3. **Expander assertions:** TC-AMZ-010–012 now assert `aria-expanded` and visible content for `Materials & Care`, `Style`, and `Features & Specs`; product owner only needs to confirm whether this stricter assertion is desired in the canonical suite.
4. **Price/availability assertions:** Should `₹3,899.00` and product availability be asserted as requirements? Price and offers are dynamic and were only captured from the Buy Now redirect parameters.
5. **Locale/location dependency:** Do tests require a specific delivery pincode/location (observed `Kharagpur 721303`) or should they run location-agnostically?
6. **Duplicate menu entries:** Is the duplicate hidden/visible menu DOM an Amazon A/B/layout detail to ignore in requirements while keeping hit-test-safe automation selectors?

## 12. Requirement-to-Flow Traceability

| Requirement ID | Requirement | Flow Steps | Status |
|---|---|---|---|
| REQ-AMZ-001 | Open All Categories menu from homepage. | 1 | Observed |
| REQ-AMZ-002 | Expand Electronics and navigate to Headphones landing page. | 2–3 | Observed |
| REQ-AMZ-003 | Navigate to Mobiles & Accessories category via top navigation. | 4 | Observed |
| REQ-AMZ-004 | Apply `₹10,000 - ₹20,000` price filter and reach refined results. | 5 | Observed |
| REQ-AMZ-005 | Open the recorded UNIQSHINE product page (ASIN `B0HT5ZGP8X`). | 6 | Observed; step 6 replayed as canonical navigation (repair). |
| REQ-AMZ-006 | Open quantity selector and select quantity `4`, reflected in the control state. | 7–8 | Observed |
| REQ-AMZ-007 | Click product-information expanders `Materials & Care`, `Style`, and `Features & Specs`. | 9–11 | Clicks observed; expanded state and content verified in TC-AMZ-010–012. |
| REQ-AMZ-008 | Click `Buy Now` as guest and redirect to Sign in with buy-now context preserved. | 12 | Observed |
| REQ-AMZ-009 | Full recorded flow replays deterministically in one headed browser session. | 1–12 | Observed PASSED 12/12 on 2026-12-19 21:28 UTC. |

## 13. Latest Replay Evidence

- Flow file: `outputs/flows/amazon.json`
- Replay run: `outputs/web_runs/amazon_20261219_212806_e0b556.json`
- Result: **PASSED**, 12/12 steps, duration `33,443 ms`, headed Chromium.
- Final state: `/ap/signin` (title `Sign in`); full return URL query contains session/CSRF parameters and is intentionally not reproduced in this requirement.

### Mapped Test Execution Evidence

- Design: `outputs/web_designs/amazon_guest_test_design.json` and `outputs/web_designs/amazon_guest_test_design.md` (17 cases).
- Execution evidence: `outputs/web_runs/amazon_guest_test_execution_20261219_213744.json`.
- Report: `outputs/reports/amazon_guest_test_execution_report.md`.
- Result: **14 Passed, 0 Failed, 3 Blocked** (TC-AMZ-015–017 blocked on authenticated checkout/OTP/test-identity dependencies). All guest-flow cases TC-AMZ-001–014 passed, including expander state/content assertions and Buy Now redirect-context checks.
