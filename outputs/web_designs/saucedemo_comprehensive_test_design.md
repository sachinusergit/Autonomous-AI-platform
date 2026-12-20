# SauceDemo Comprehensive Functional Test Design

- **Design ID:** `SAUCEDEMO-COMP-001`
- **Version:** 1.0 (2026-12-20)
- **Application:** Swag Labs (SauceDemo) - https://www.saucedemo.com/
- **Recorded flow:** `outputs/flows/login.json` (36 steps, all passing)
- **Reference headed replay run:** `outputs/web_runs/login_20261219_202142_39ac72.json` (36/36 passed)
- **Total test cases:** 47 | **Unique IDs:** 47 | **Unique titles:** 47
- **Machine-readable companion:** `outputs/web_designs/saucedemo_comprehensive_test_design.json`

## 1. Scope

This design covers all eight required SauceDemo modules and all five requested categories.

### 1.1 Modules in scope

| Code | Module | Required functional focus |
|---|---|---|
| `AUTH` | Authentication | Valid/invalid/empty/locked-out login behavior and session establishment. |
| `INV` | Product Inventory | Six products with names, descriptions, prices, images; product details view and back navigation. |
| `SORT` | Product Sorting | Name A-Z, Name Z-A, Price low-high, Price high-low. |
| `CART` | Shopping Cart | Add multiple products, verify count/details/prices, remove products, cart updates, inventory-cart navigation. |
| `CHK` | Checkout Information | First name, last name, postal code mandatory validation, empty-field errors, cancellation, valid continuation. |
| `OVR` | Order Overview | Selected products, subtotal, tax, total, read-only summary, Cancel and Finish actions. |
| `CMP` | Purchase Completion | Finish order, confirmation content, Back to products/home, cart cleared. |
| `LOGOUT` | Logout & Access Control | Logout returns to login; protected pages are inaccessible after logout. |

### 1.2 Categories and case counts

| Category | Code | Description | Cases |
|---|---|---|---|
| Positive | `positive` | Valid inputs and supported user actions produce the expected successful outcome. | 13 |
| Negative | `negative` | Invalid inputs, disallowed actions, or abandoned/guarded paths are rejected or leave state unchanged without corruption. | 13 |
| Boundary | `boundary` | Minimum, maximum, empty/last-item, tie, rounding, and edge-value conditions behave correctly. | 9 |
| Integration | `integration` | Handoffs and state propagation between two adjacent modules are verified. | 10 |
| End-to-End | `end_to_end` | Complete cross-module user journeys verify that all dependent modules work together. | 2 |
| **Total** | | | **47** |

### 1.3 Priority distribution

| Priority | Definition | Cases |
|---|---|---|
| Critical | Core revenue/access path; failure blocks a required module or end-to-end flow. | 9 |
| High | Required behavior with meaningful user or data impact. | 23 |
| Medium | Important edge, validation, or cross-module behavior. | 14 |
| Low | Secondary interaction detail with limited functional impact. | 1 |

## 2. Assumptions and Verified Test Data

### 2.1 Assumptions and isolation rules

- SauceDemo is reachable at https://www.saucedemo.com/ and uses the public demo accounts shown on its login page.
- Each test case starts in a fresh browser context (clean sessionStorage/cart) unless its steps explicitly test reload, navigation, or session persistence within the same context.
- Cart state persists in sessionStorage within the same tab; shared browser contexts across tests can leak cart items. Always isolate tests.
- All product prices are in USD and every cart line quantity is fixed at 1 in the UI (there is no quantity-edit control).
- Observed tax is 8% of item total rounded to 2 decimal places; totals recorded below were verified live against SauceDemo on 2026-12-20.
- PDF generation and Dynamic Catalog pages exist on the recorded flow but are supplemental to the stated requirement; they are mapped as optional recorded-flow coverage, not as core acceptance criteria.
- Direct navigation to /checkout-complete.html while authenticated renders the confirmation page on SauceDemo; server-side order integrity and payment processing are outside the stated UI requirement.

### 2.2 Public demo credentials

| Account | Username | Password | Expected login result |
|---|---|---|---|
| standard_user | `standard_user` | `secret_sauce` | Valid active user |
| locked_out_user | `locked_out_user` | `secret_sauce` | Login rejected with locked-out error |

### 2.3 Product catalog (live-verified)

| Product | Price | Non-empty description | Image alt text |
|---|---|---|---|
| Sauce Labs Backpack | $29.99 | Yes | Sauce Labs Backpack |
| Sauce Labs Bike Light | $9.99 | Yes | Sauce Labs Bike Light |
| Sauce Labs Bolt T-Shirt | $15.99 | Yes | Sauce Labs Bolt T-Shirt |
| Sauce Labs Fleece Jacket | $49.99 | Yes | Sauce Labs Fleece Jacket |
| Sauce Labs Onesie | $7.99 | Yes | Sauce Labs Onesie |
| Test.allTheThings() T-Shirt (Red) | $15.99 | Yes | Test.allTheThings() T-Shirt (Red) |

### 2.4 Sort options and expected orders (live-verified)

| UI option | Value | Expected displayed order (name -> price) |
|---|---|---|
| Name (A to Z) | `az` | Sauce Labs Backpack ($29.99) -> Sauce Labs Bike Light ($9.99) -> Sauce Labs Bolt T-Shirt ($15.99) -> Sauce Labs Fleece Jacket ($49.99) -> Sauce Labs Onesie ($7.99) -> Test.allTheThings() T-Shirt (Red) ($15.99) |
| Name (Z to A) | `za` | Test.allTheThings() T-Shirt (Red) ($15.99) -> Sauce Labs Onesie ($7.99) -> Sauce Labs Fleece Jacket ($49.99) -> Sauce Labs Bolt T-Shirt ($15.99) -> Sauce Labs Bike Light ($9.99) -> Sauce Labs Backpack ($29.99) |
| Price (low to high) | `lohi` | Sauce Labs Onesie ($7.99) -> Sauce Labs Bike Light ($9.99) -> Sauce Labs Bolt T-Shirt ($15.99) -> Test.allTheThings() T-Shirt (Red) ($15.99) -> Sauce Labs Backpack ($29.99) -> Sauce Labs Fleece Jacket ($49.99) |
| Price (high to low) | `hilo` | Sauce Labs Fleece Jacket ($49.99) -> Sauce Labs Backpack ($29.99) -> Sauce Labs Bolt T-Shirt ($15.99) -> Test.allTheThings() T-Shirt (Red) ($15.99) -> Sauce Labs Bike Light ($9.99) -> Sauce Labs Onesie ($7.99) |

Note: In price sorts both $15.99 products remain adjacent (observed order: Bolt T-Shirt then Test.allTheThings() T-Shirt (Red) for both `lohi` and `hilo`); tie handling is tested as a presence/adjacency boundary, not as a strict relative order.

### 2.5 Verified order totals (live, 2026-12-20)

| Cart items | Item total | Tax (8%) | Total |
|---|---|---|---|
| Sauce Labs Backpack, Sauce Labs Bike Light | $39.98 | $3.20 | $43.18 |
| Sauce Labs Fleece Jacket, Test.allTheThings() T-Shirt (Red) | $65.98 | $5.28 | $71.26 |
| Sauce Labs Backpack | $29.99 | $2.40 | $32.39 |
| Sauce Labs Bike Light | $9.99 | $0.80 | $10.79 |
| Sauce Labs Bike Light, Sauce Labs Onesie | $17.98 | $1.44 | $19.42 |

### 2.6 Exact UI messages and confirmation text

| Key | Exact text |
|---|---|
| `username_required` | Epic sadface: Username is required |
| `password_required` | Epic sadface: Password is required |
| `invalid_credentials` | Epic sadface: Username and password do not match any user in this service |
| `locked_out` | Epic sadface: Sorry, this user has been locked out. |
| `first_name_required` | Error: First Name is required |
| `last_name_required` | Error: Last Name is required |
| `postal_code_required` | Error: Postal Code is required |
| `protected_route_template` | Epic sadface: You can only access '<path>' when you are logged in. |
| `complete_heading` | Checkout: Complete! |
| `complete_header` | Thank you for your order! |
| `complete_text` | Your order has been dispatched, and will arrive just as fast as the pony can get there! |

## 3. Module Dependencies

### 3.1 Dependency chain

```text
AUTH (authenticated session)
  +-> INV (6-product catalog + details)
        +-> SORT (reorders catalog display; optional add-from-sorted-view)
        +-> CART (selected lines, qty 1, prices, badge)
              +-> CHK (customer info validation / cancel -> CART)
              |     +-> OVR (read-only item total, tax, total; Finish / Cancel)
              |           +-> CMP (confirmation, cart cleared, Back to products -> INV)
              +--------------> CMP
LOGOUT (available from every authenticated page; session termination + route guard)
  +-> protects authenticated access to INV, CART, CHK, OVR, CMP
```

### 3.2 Module dependency table

| Module | Depends on | Provides | Required by | Notes |
|---|---|---|---|---|
| `AUTH` Authentication | None | Authenticated session required by every other module | INV, SORT, CART, CHK, OVR, CMP, LOGOUT | Entry point. Provides valid session state; logout terminates it. |
| `INV` Product Inventory | `AUTH` | Six-product catalog data (name, description, price, image) and product details pages | SORT, CART | Sorting operates on the inventory list; cart add starts from inventory or product details. |
| `SORT` Product Sorting | `AUTH`, `INV` | Reordered catalog view used when choosing products to add | CART (optional add-from-sorted-view path) | Does not change product data or cart contents; only display order. |
| `CART` Shopping Cart | `AUTH`, `INV` | Selected line items, fixed quantity 1, prices, cart badge/count | CHK, OVR, CMP | Cart lines and badge feed checkout, overview totals, and post-purchase cart clearing checks. |
| `CHK` Checkout Information | `AUTH`, `CART` | Validated customer information and handoff to order overview | OVR, CMP | Requires at least one cart item; Cancel returns to cart preserving items. |
| `OVR` Order Overview | `AUTH`, `CART`, `CHK` | Read-only order summary with item total, tax, total; Finish/Cancel actions | CMP | Totals must match cart lines; Cancel aborts to inventory preserving cart; Finish enters completion. |
| `CMP` Purchase Completion | `AUTH`, `CART`, `CHK`, `OVR` | Order confirmation, cleared cart state, Back to products entry to inventory | INV (post-order return path) | Finish requires overview; success clears cart badge; Back to products returns a clean inventory. |
| `LOGOUT` Logout & Access Control | `AUTH`, `INV`, `CART`, `CHK`, `OVR`, `CMP` | Session termination and protected-route guard for all authenticated modules | None | Can start from any authenticated module via hamburger menu; after logout every protected URL redirects to login with route-specific error. |

### 3.3 Dependency handling rules

- All non-authentication modules assume AUTH has completed successfully via a fresh login fixture.
- No test case should rely on state left by another test case; use a fresh browser context or Reset App State for setup.
- Integration cases validate one primary handoff (for example INV->CART, CART->CHK, CHK->OVR) without re-testing unrelated module internals.
- End-to-end cases are listed once under E2E and cover cross-module journeys; they are not duplicated under each module.
- A module failure should be reported against its owning module first; downstream integration/E2E cases depending on it should be marked blocked or failed with dependency trace, not counted as duplicate defects.

### 3.4 Per-case dependencies

| Test case | Primary module | Setup depends on | Integrates with |
|---|---|---|---|
| `TC-AUTH-POS-001` | AUTH | None | - |
| `TC-AUTH-NEG-001` | AUTH | None | - |
| `TC-AUTH-NEG-002` | AUTH | None | - |
| `TC-AUTH-NEG-003` | AUTH | None | - |
| `TC-AUTH-NEG-004` | AUTH | None | - |
| `TC-AUTH-BND-001` | AUTH | None | - |
| `TC-AUTH-BND-002` | AUTH | None | - |
| `TC-AUTH-INT-001` | AUTH | None | INV |
| `TC-AUTH-INT-002` | AUTH | None | LOGOUT |
| `TC-INV-POS-001` | INV | AUTH | - |
| `TC-INV-POS-002` | INV | AUTH | - |
| `TC-INV-NEG-001` | INV | AUTH | - |
| `TC-INV-BND-001` | INV | AUTH | - |
| `TC-INV-INT-001` | INV | AUTH | CART |
| `TC-SORT-POS-001` | SORT | AUTH, INV | - |
| `TC-SORT-POS-002` | SORT | AUTH, INV | - |
| `TC-SORT-POS-003` | SORT | AUTH, INV | - |
| `TC-SORT-POS-004` | SORT | AUTH, INV | - |
| `TC-SORT-NEG-001` | SORT | AUTH, INV | - |
| `TC-SORT-BND-001` | SORT | AUTH, INV | - |
| `TC-SORT-INT-001` | SORT | AUTH, INV | CART |
| `TC-CART-POS-001` | CART | AUTH, INV | - |
| `TC-CART-POS-002` | CART | AUTH, INV | - |
| `TC-CART-NEG-001` | CART | AUTH, INV | - |
| `TC-CART-BND-001` | CART | AUTH, INV | - |
| `TC-CART-INT-001` | CART | AUTH, INV | INV |
| `TC-CHK-POS-001` | CHK | AUTH, CART | OVR |
| `TC-CHK-NEG-001` | CHK | AUTH, CART | - |
| `TC-CHK-NEG-002` | CHK | AUTH, CART | - |
| `TC-CHK-NEG-003` | CHK | AUTH, CART | - |
| `TC-CHK-BND-001` | CHK | AUTH, CART | OVR |
| `TC-CHK-INT-001` | CHK | AUTH, CART | CART |
| `TC-CHK-INT-002` | CHK | AUTH, CART | OVR |
| `TC-OVR-POS-001` | OVR | AUTH, CART, CHK | - |
| `TC-OVR-NEG-001` | OVR | AUTH, CART, CHK | - |
| `TC-OVR-BND-001` | OVR | AUTH, CART, CHK | - |
| `TC-OVR-INT-001` | OVR | AUTH, CART, CHK | CART |
| `TC-CMP-POS-001` | CMP | AUTH, CART, CHK, OVR | CART |
| `TC-CMP-NEG-001` | CMP | AUTH, CART, CHK, OVR | OVR |
| `TC-CMP-BND-001` | CMP | AUTH, CART, CHK, OVR | - |
| `TC-CMP-INT-001` | CMP | AUTH, CART, CHK, OVR | INV, CART |
| `TC-LOGOUT-POS-001` | LOGOUT | AUTH | - |
| `TC-LOGOUT-NEG-001` | LOGOUT | AUTH | INV, CART, CHK, OVR, CMP |
| `TC-LOGOUT-BND-001` | LOGOUT | AUTH, CART, CHK, OVR, CMP | - |
| `TC-LOGOUT-INT-001` | LOGOUT | AUTH | AUTH, INV |
| `TC-E2E-001` | E2E | None | AUTH, INV, SORT, CART, CHK, OVR, CMP, LOGOUT |
| `TC-E2E-002` | E2E | None | AUTH, INV, CART, CHK, OVR, CMP, LOGOUT |

## 4. Coverage Matrix

Module-local counts come from each case's primary module. The End-to-End column counts E2E journeys whose `modules_involved` traverses that module, so cross-module journeys are not duplicated under every module.

| Module | Positive | Negative | Boundary | Integration | End-to-End | Module-local total | Total incl. E2E |
|---|---:|---:|---:|---:|---:|---:|---:|
| `AUTH` Authentication | 1 | 4 | 2 | 2 | 2 | 9 | 11 |
| `INV` Product Inventory | 2 | 1 | 1 | 1 | 2 | 5 | 7 |
| `SORT` Product Sorting | 4 | 1 | 1 | 1 | 1 | 7 | 8 |
| `CART` Shopping Cart | 2 | 1 | 1 | 1 | 2 | 5 | 7 |
| `CHK` Checkout Information | 1 | 3 | 1 | 2 | 2 | 7 | 9 |
| `OVR` Order Overview | 1 | 1 | 1 | 1 | 2 | 4 | 6 |
| `CMP` Purchase Completion | 1 | 1 | 1 | 1 | 2 | 4 | 6 |
| `LOGOUT` Logout & Access Control | 1 | 1 | 1 | 1 | 2 | 4 | 6 |
| **Module-local totals** | **13** | **13** | **9** | **10** | **2** | **45** | **47** |

Coverage checks:

- Every module has at least one **Positive**, **Negative**, **Boundary**, and **Integration** case.
- Every module is covered by at least one **End-to-End** journey (`SORT` via `TC-E2E-001`; all other modules via both E2E cases).
- All 29 requirement IDs are mapped to at least one test case; see Section 5.
- All 36 recorded flow steps from `outputs/flows/login.json` are referenced by at least one test case; see Section 7.

## 5. Requirement Traceability

| Requirement | Module | Requirement text | Test case IDs |
|---|---|---|---|
| `REQ-AUTH-01` | `AUTH` | Valid credentials log the user in and open the inventory. | `TC-AUTH-POS-001`, `TC-AUTH-BND-002`, `TC-AUTH-INT-001`, `TC-LOGOUT-INT-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-AUTH-02` | `AUTH` | Invalid username/password combinations are rejected with an error. | `TC-AUTH-NEG-003`, `TC-AUTH-BND-001`, `TC-AUTH-BND-002`, `TC-AUTH-INT-002` |
| `REQ-AUTH-03` | `AUTH` | Empty username and/or password fields are rejected with the correct required-field message. | `TC-AUTH-NEG-001`, `TC-AUTH-NEG-002` |
| `REQ-AUTH-04` | `AUTH` | Locked-out user cannot log in and sees the locked-out error. | `TC-AUTH-NEG-004` |
| `REQ-INV-01` | `INV` | Inventory displays each product's name, description, price, and image. | `TC-INV-POS-001`, `TC-INV-POS-002`, `TC-INV-BND-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-INV-02` | `INV` | All six SauceDemo products are present and render completely. | `TC-AUTH-POS-001`, `TC-AUTH-INT-001`, `TC-INV-POS-001`, `TC-INV-BND-001`, `TC-E2E-001` |
| `REQ-INV-03` | `INV` | Product details can be opened and Back to products returns to inventory; unknown product ID shows ITEM NOT FOUND. | `TC-INV-POS-002`, `TC-INV-NEG-001`, `TC-INV-INT-001`, `TC-E2E-001` |
| `REQ-SORT-01` | `SORT` | Name (A to Z) sorts all products ascending by name. | `TC-SORT-POS-001` |
| `REQ-SORT-02` | `SORT` | Name (Z to A) sorts all products descending by name. | `TC-SORT-POS-002` |
| `REQ-SORT-03` | `SORT` | Price (low to high) sorts all products by non-decreasing price. | `TC-SORT-POS-003`, `TC-SORT-NEG-001`, `TC-SORT-BND-001`, `TC-SORT-INT-001`, `TC-E2E-001` |
| `REQ-SORT-04` | `SORT` | Price (high to low) sorts all products by non-increasing price. | `TC-SORT-POS-004`, `TC-SORT-BND-001` |
| `REQ-CART-01` | `CART` | Adding multiple products updates cart count/badge and cart contents. | `TC-INV-INT-001`, `TC-SORT-INT-001`, `TC-CART-POS-001`, `TC-CART-INT-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-CART-02` | `CART` | Cart lines show correct product details, quantity 1, and prices. | `TC-SORT-INT-001`, `TC-CART-POS-001`, `TC-CART-INT-001`, `TC-E2E-001` |
| `REQ-CART-03` | `CART` | Removing products updates badge and cart lines, including empty-cart edge case and persistence. | `TC-CART-POS-002`, `TC-CART-NEG-001`, `TC-CART-BND-001`, `TC-OVR-INT-001`, `TC-E2E-002` |
| `REQ-CART-04` | `CART` | Inventory and cart navigation works and preserves cart state. | `TC-CART-INT-001`, `TC-E2E-002` |
| `REQ-CHK-01` | `CHK` | Checkout information requires First Name, Last Name, and Zip/Postal Code. | `TC-CHK-POS-001`, `TC-CHK-NEG-001`, `TC-CHK-NEG-002`, `TC-CHK-NEG-003`, `TC-CHK-BND-001`, `TC-CHK-INT-002`, `TC-E2E-001` |
| `REQ-CHK-02` | `CHK` | Empty mandatory fields show the corresponding required-field error. | `TC-CHK-NEG-001`, `TC-CHK-NEG-002`, `TC-CHK-NEG-003` |
| `REQ-CHK-03` | `CHK` | Cancelling checkout abandons order placement without corrupting cart state. | `TC-CHK-INT-001`, `TC-CMP-NEG-001`, `TC-E2E-002` |
| `REQ-CHK-04` | `CHK` | Valid customer information continues to Order Overview. | `TC-CHK-POS-001`, `TC-CHK-BND-001`, `TC-CHK-INT-002`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-OVR-01` | `OVR` | Order overview lists the selected products and quantities. | `TC-OVR-POS-001`, `TC-OVR-BND-001`, `TC-OVR-INT-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-OVR-02` | `OVR` | Order overview displays correct item total, tax, and total. | `TC-OVR-POS-001`, `TC-OVR-BND-001`, `TC-OVR-INT-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-OVR-03` | `OVR` | Order overview is a read-only summary with Cancel and Finish actions. | `TC-OVR-POS-001`, `TC-OVR-NEG-001`, `TC-CMP-NEG-001`, `TC-E2E-002` |
| `REQ-CMP-01` | `CMP` | Finish completes the purchase and shows confirmation content. | `TC-CMP-POS-001`, `TC-CMP-BND-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-CMP-02` | `CMP` | Back to products/home returns to inventory. | `TC-CMP-INT-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-CMP-03` | `CMP` | Cart is cleared after purchase completion. | `TC-CMP-POS-001`, `TC-CMP-BND-001`, `TC-CMP-INT-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-LOGOUT-01` | `LOGOUT` | Logout from the menu ends the session and returns to the login page. | `TC-LOGOUT-POS-001`, `TC-LOGOUT-BND-001`, `TC-LOGOUT-INT-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-LOGOUT-02` | `LOGOUT` | Protected pages are inaccessible after logout and redirect to login with an error. | `TC-AUTH-INT-002`, `TC-LOGOUT-NEG-001`, `TC-LOGOUT-BND-001`, `TC-E2E-001`, `TC-E2E-002` |
| `REQ-CROSS-01` | `E2E` | Complete happy-path journey from login through order confirmation, Back to products, and logout works across all modules. | `TC-E2E-001` |
| `REQ-CROSS-02` | `E2E` | Cart modification, checkout cancellation/resume, completion, and logout journey preserves correct state until order placement. | `TC-E2E-002` |

## 6. Test Cases

ID format: `TC-<MODULE>-<CATEGORY>-<SEQ>` (`POS`, `NEG`, `BND`, `INT`); cross-module end-to-end cases use `TC-E2E-<SEQ>`. Each test case has a one-to-one `scenario_id` (`TS-...`) so scenario and executable test case remain aligned without duplication.

`flow_steps` refers to 1-based `step_id`s in `outputs/flows/login.json`; an empty list means design-only, not yet present in the recorded flow.

### AUTH - Authentication

*Requirement focus:* Valid/invalid/empty/locked-out login behavior and session establishment.

#### Positive (1)

##### `TC-AUTH-POS-001` - Login succeeds with valid standard_user credentials

- **Scenario ID:** `TS-AUTH-POS-001`
- **Module:** `AUTH` Authentication
- **Category:** Positive
- **Priority:** Critical
- **Depends on modules:** None
- **Integrates with:** None
- **Recorded flow steps:** 1, 2, 3
- **Requirement IDs:** `REQ-AUTH-01`, `REQ-INV-02`
- **Preconditions:**
  1. SauceDemo is reachable.
  2. Fresh browser context with no authenticated session; login page / is displayed.
- **Test steps:**
  1. Open https://www.saucedemo.com/.
  2. Enter username standard_user.
  3. Enter password secret_sauce.
  4. Click Login.
- **Test data:**

```json
{
  "username": "standard_user",
  "password": "secret_sauce"
}
```

- **Expected result:** User is redirected to /inventory.html and sees the Swag Labs inventory page with all 6 products, no login error, and no cart badge.

#### Negative (4)

##### `TC-AUTH-NEG-001` - Login rejected when username and password are both empty

- **Scenario ID:** `TS-AUTH-NEG-001`
- **Module:** `AUTH` Authentication
- **Category:** Negative
- **Priority:** High
- **Depends on modules:** None
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-AUTH-03`
- **Preconditions:**
  1. Fresh browser context on the login page /.
- **Test steps:**
  1. Leave Username and Password blank.
  2. Click Login.
- **Test data:**

```json
{
  "username": "",
  "password": ""
}
```

- **Expected result:** Login is rejected; page remains on /; error banner shows "Epic sadface: Username is required"; user is not authenticated.

##### `TC-AUTH-NEG-002` - Login rejected when password is empty for a valid username

- **Scenario ID:** `TS-AUTH-NEG-002`
- **Module:** `AUTH` Authentication
- **Category:** Negative
- **Priority:** High
- **Depends on modules:** None
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-AUTH-03`
- **Preconditions:**
  1. Fresh browser context on the login page /.
- **Test steps:**
  1. Enter username standard_user.
  2. Leave Password blank.
  3. Click Login.
- **Test data:**

```json
{
  "username": "standard_user",
  "password": ""
}
```

- **Expected result:** Login is rejected; page remains on /; error banner shows "Epic sadface: Password is required"; inventory is not shown.

##### `TC-AUTH-NEG-003` - Login rejected for wrong password and unknown username variants

- **Scenario ID:** `TS-AUTH-NEG-003`
- **Module:** `AUTH` Authentication
- **Category:** Negative
- **Priority:** High
- **Depends on modules:** None
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-AUTH-02`
- **Preconditions:**
  1. Fresh browser context on the login page /.
- **Test steps:**
  1. Variant A: enter username standard_user and password wrong_password; click Login.
  2. Variant B (fresh page): enter username unknown_user and password secret_sauce; click Login.
- **Test data:**

```json
{
  "variants": [
    {
      "username": "standard_user",
      "password": "wrong_password"
    },
    {
      "username": "unknown_user",
      "password": "secret_sauce"
    }
  ]
}
```

- **Expected result:** Each variant stays on / and shows "Epic sadface: Username and password do not match any user in this service"; no session or inventory access is granted.

##### `TC-AUTH-NEG-004` - Locked-out user cannot log in

- **Scenario ID:** `TS-AUTH-NEG-004`
- **Module:** `AUTH` Authentication
- **Category:** Negative
- **Priority:** High
- **Depends on modules:** None
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-AUTH-04`
- **Preconditions:**
  1. Fresh browser context on the login page /.
- **Test steps:**
  1. Enter username locked_out_user.
  2. Enter password secret_sauce.
  3. Click Login.
- **Test data:**

```json
{
  "username": "locked_out_user",
  "password": "secret_sauce"
}
```

- **Expected result:** Login is rejected; page remains on /; error banner shows "Epic sadface: Sorry, this user has been locked out."; inventory is not accessible.

#### Boundary (2)

##### `TC-AUTH-BND-001` - Whitespace-only credential variants are not accepted as valid login

- **Scenario ID:** `TS-AUTH-BND-001`
- **Module:** `AUTH` Authentication
- **Category:** Boundary
- **Priority:** Medium
- **Depends on modules:** None
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-AUTH-02`
- **Preconditions:**
  1. Fresh browser context on the login page / for each variant.
- **Test steps:**
  1. Variant A: enter three spaces as username and three spaces as password; click Login.
  2. Variant B (fresh page): enter three spaces as username and secret_sauce as password; click Login.
  3. Variant C (fresh page): enter standard_user as username and three spaces as password; click Login.
- **Test data:**

```json
{
  "variants": [
    {
      "username": "   ",
      "password": "   "
    },
    {
      "username": "   ",
      "password": "secret_sauce"
    },
    {
      "username": "standard_user",
      "password": "   "
    }
  ]
}
```

- **Expected result:** Every variant stays on / and shows "Epic sadface: Username and password do not match any user in this service"; whitespace values are not trimmed into a valid or falsely empty login; no inventory access.

##### `TC-AUTH-BND-002` - Very long credential values are rejected cleanly without crashing the login form

- **Scenario ID:** `TS-AUTH-BND-002`
- **Module:** `AUTH` Authentication
- **Category:** Boundary
- **Priority:** Medium
- **Depends on modules:** None
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-AUTH-01`, `REQ-AUTH-02`
- **Preconditions:**
  1. Fresh browser context on the login page /.
- **Test steps:**
  1. Enter a 256-character username (256 x 'x') and a 256-character password (256 x 'y').
  2. Click Login.
  3. Verify error and form usability.
  4. Replace fields with standard_user and secret_sauce and click Login.
- **Test data:**

```json
{
  "long_username": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "long_password": "yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy",
  "recovery_username": "standard_user",
  "recovery_password": "secret_sauce"
}
```

- **Expected result:** Long credentials are rejected with "Epic sadface: Username and password do not match any user in this service"; page remains usable; subsequent valid login succeeds and opens /inventory.html.

#### Integration (2)

##### `TC-AUTH-INT-001` - Successful login establishes a session that persists across inventory reload

- **Scenario ID:** `TS-AUTH-INT-001`
- **Module:** `AUTH` Authentication
- **Category:** Integration
- **Priority:** High
- **Depends on modules:** None
- **Integrates with:** `INV`
- **Recorded flow steps:** 1, 2, 3
- **Requirement IDs:** `REQ-AUTH-01`, `REQ-INV-02`
- **Preconditions:**
  1. Fresh browser context on the login page /.
- **Test steps:**
  1. Log in with standard_user / secret_sauce.
  2. Verify redirect to /inventory.html and 6 product cards.
  3. Reload the inventory page.
  4. Verify the user remains on /inventory.html with the catalog rendered and no login error.
- **Test data:**

```json
{
  "username": "standard_user",
  "password": "secret_sauce"
}
```

- **Expected result:** Authenticated session persists across reload; /inventory.html remains available with all 6 products and no login error.

##### `TC-AUTH-INT-002` - Failed login does not establish a session and protected inventory remains blocked

- **Scenario ID:** `TS-AUTH-INT-002`
- **Module:** `AUTH` Authentication
- **Category:** Integration
- **Priority:** High
- **Depends on modules:** None
- **Integrates with:** `LOGOUT`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-AUTH-02`, `REQ-LOGOUT-02`
- **Preconditions:**
  1. Fresh browser context on the login page /.
- **Test steps:**
  1. Enter username standard_user and password wrong_password; click Login.
  2. Verify login error on /.
  3. Directly navigate to https://www.saucedemo.com/inventory.html.
  4. Observe resulting URL and error.
- **Test data:**

```json
{
  "username": "standard_user",
  "password": "wrong_password",
  "target_path": "/inventory.html"
}
```

- **Expected result:** After failed login, direct /inventory.html navigation redirects to / and shows "Epic sadface: You can only access '/inventory.html' when you are logged in."; login form is displayed; no products are shown.

### INV - Product Inventory

*Requirement focus:* Six products with names, descriptions, prices, images; product details view and back navigation.

#### Positive (2)

##### `TC-INV-POS-001` - Inventory displays all six products with names, descriptions, prices, and images

- **Scenario ID:** `TS-INV-POS-001`
- **Module:** `INV` Product Inventory
- **Category:** Positive
- **Priority:** Critical
- **Depends on modules:** `AUTH`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-INV-01`, `REQ-INV-02`
- **Preconditions:**
  1. Authenticated as standard_user and on /inventory.html.
  2. Fresh cart with no added products.
- **Test steps:**
  1. Verify the product list count is 6.
  2. For each product card verify name, non-empty description, price, and image/alt text.
  3. Compare names and prices with the expected catalog table.
- **Test data:**

```json
{
  "expected_products": [
    {
      "name": "Sauce Labs Backpack",
      "price": "$29.99"
    },
    {
      "name": "Sauce Labs Bike Light",
      "price": "$9.99"
    },
    {
      "name": "Sauce Labs Bolt T-Shirt",
      "price": "$15.99"
    },
    {
      "name": "Sauce Labs Fleece Jacket",
      "price": "$49.99"
    },
    {
      "name": "Sauce Labs Onesie",
      "price": "$7.99"
    },
    {
      "name": "Test.allTheThings() T-Shirt (Red)",
      "price": "$15.99"
    }
  ]
}
```

- **Expected result:** All 6 products are visible in default Name (A to Z) order; each card shows exact name, exact price, non-empty description, and product image with matching alt text; no missing or duplicate product.

##### `TC-INV-POS-002` - Product details page matches catalog and Back to products returns to inventory

- **Scenario ID:** `TS-INV-POS-002`
- **Module:** `INV` Product Inventory
- **Category:** Positive
- **Priority:** High
- **Depends on modules:** `AUTH`
- **Integrates with:** None
- **Recorded flow steps:** 6, 7
- **Requirement IDs:** `REQ-INV-01`, `REQ-INV-03`
- **Preconditions:**
  1. Authenticated on /inventory.html.
  2. Fresh cart with no added products.
- **Test steps:**
  1. Locate Sauce Labs Fleece Jacket card.
  2. Click its product name/image to open details.
  3. Verify details page fields for the product.
  4. Click Back to products.
- **Test data:**

```json
{
  "product": "Sauce Labs Fleece Jacket",
  "price": "$49.99",
  "expected_detail_url_pattern": "/inventory-item.html?id=5"
}
```

- **Expected result:** Details page shows Sauce Labs Fleece Jacket with matching description, price $49.99, image, and Add to cart button; clicking Back to products returns to /inventory.html with catalog visible.

#### Negative (1)

##### `TC-INV-NEG-001` - Unknown product ID shows ITEM NOT FOUND with a working Back to products action

- **Scenario ID:** `TS-INV-NEG-001`
- **Module:** `INV` Product Inventory
- **Category:** Negative
- **Priority:** Medium
- **Depends on modules:** `AUTH`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-INV-03`
- **Preconditions:**
  1. Authenticated as standard_user.
- **Test steps:**
  1. Navigate directly to https://www.saucedemo.com/inventory-item.html?id=does-not-exist.
  2. Verify the page message and available recovery action.
  3. Click Back to products.
- **Test data:**

```json
{
  "product_id": "does-not-exist",
  "url": "https://www.saucedemo.com/inventory-item.html?id=does-not-exist"
}
```

- **Expected result:** Page displays "ITEM NOT FOUND" with its apology message; no valid product details are shown; Back to products returns to /inventory.html.

#### Boundary (1)

##### `TC-INV-BND-001` - First and last catalog products and all six product images render completely

- **Scenario ID:** `TS-INV-BND-001`
- **Module:** `INV` Product Inventory
- **Category:** Boundary
- **Priority:** Medium
- **Depends on modules:** `AUTH`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-INV-01`, `REQ-INV-02`
- **Preconditions:**
  1. Authenticated on /inventory.html in default Name (A to Z) order.
- **Test steps:**
  1. Verify first product is Sauce Labs Backpack and last product is Test.allTheThings() T-Shirt (Red).
  2. Verify both boundary products have non-empty description and expected price/image.
  3. Verify all 6 product images have non-empty alt text and loaded image dimensions (naturalWidth > 0).
- **Test data:**

```json
{
  "first_product": {
    "name": "Sauce Labs Backpack",
    "price": "$29.99"
  },
  "last_product": {
    "name": "Test.allTheThings() T-Shirt (Red)",
    "price": "$15.99"
  }
}
```

- **Expected result:** First and last catalog positions show the expected edge products with complete fields; all 6 product images load with alt text equal to product name; no broken images or empty text.

#### Integration (1)

##### `TC-INV-INT-001` - Adding from inventory and returning from product details keeps cart badge and button state in sync

- **Scenario ID:** `TS-INV-INT-001`
- **Module:** `INV` Product Inventory
- **Category:** Integration
- **Priority:** High
- **Depends on modules:** `AUTH`
- **Integrates with:** `CART`
- **Recorded flow steps:** 5, 6, 7, 8, 9
- **Requirement IDs:** `REQ-INV-03`, `REQ-CART-01`
- **Preconditions:**
  1. Authenticated on /inventory.html.
  2. Fresh cart with no added products.
- **Test steps:**
  1. Click Add to cart on Sauce Labs Fleece Jacket.
  2. Verify button changes to Remove and header cart badge shows 1.
  3. Open Sauce Labs Fleece Jacket details and verify cart badge still shows 1.
  4. Click Back to products and verify badge still 1 with Remove button for Fleece Jacket.
  5. Click Add to cart on Test.allTheThings() T-Shirt (Red); verify badge shows 2 and cart link accessible name indicates 2 items.
- **Test data:**

```json
{
  "products": [
    "Sauce Labs Fleece Jacket",
    "Test.allTheThings() T-Shirt (Red)"
  ]
}
```

- **Expected result:** Inventory and details UI reflect cart state: after first add badge is 1 with Fleece button set to Remove; badge persists through details and back; after second add badge is 2 and cart link reports 2 items.

### SORT - Product Sorting

*Requirement focus:* Name A-Z, Name Z-A, Price low-high, Price high-low.

#### Positive (4)

##### `TC-SORT-POS-001` - Name (A to Z) sorts all products ascending by name

- **Scenario ID:** `TS-SORT-POS-001`
- **Module:** `SORT` Product Sorting
- **Category:** Positive
- **Priority:** High
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-SORT-01`
- **Preconditions:**
  1. Authenticated on /inventory.html.
- **Test steps:**
  1. Select Name (A to Z) in the sort dropdown.
  2. Read all product names in displayed order.
- **Test data:**

```json
{
  "sort_value": "az",
  "expected_names": [
    "Sauce Labs Backpack",
    "Sauce Labs Bike Light",
    "Sauce Labs Bolt T-Shirt",
    "Sauce Labs Fleece Jacket",
    "Sauce Labs Onesie",
    "Test.allTheThings() T-Shirt (Red)"
  ]
}
```

- **Expected result:** All 6 products appear in the exact A-to-Z order listed; no product is missing or duplicated.

##### `TC-SORT-POS-002` - Name (Z to A) sorts all products descending by name

- **Scenario ID:** `TS-SORT-POS-002`
- **Module:** `SORT` Product Sorting
- **Category:** Positive
- **Priority:** High
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-SORT-02`
- **Preconditions:**
  1. Authenticated on /inventory.html.
- **Test steps:**
  1. Select Name (Z to A) in the sort dropdown.
  2. Read all product names in displayed order.
- **Test data:**

```json
{
  "sort_value": "za",
  "expected_names": [
    "Test.allTheThings() T-Shirt (Red)",
    "Sauce Labs Onesie",
    "Sauce Labs Fleece Jacket",
    "Sauce Labs Bolt T-Shirt",
    "Sauce Labs Bike Light",
    "Sauce Labs Backpack"
  ]
}
```

- **Expected result:** All 6 products appear in the exact Z-to-A order listed; no product is missing or duplicated.

##### `TC-SORT-POS-003` - Price (low to high) sorts all products ascending by price

- **Scenario ID:** `TS-SORT-POS-003`
- **Module:** `SORT` Product Sorting
- **Category:** Positive
- **Priority:** High
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** 4
- **Requirement IDs:** `REQ-SORT-03`
- **Preconditions:**
  1. Authenticated on /inventory.html.
- **Test steps:**
  1. Select Price (low to high) in the sort dropdown.
  2. Read all product prices and names in displayed order.
- **Test data:**

```json
{
  "sort_value": "lohi",
  "expected_prices": [
    "$7.99",
    "$9.99",
    "$15.99",
    "$15.99",
    "$29.99",
    "$49.99"
  ],
  "expected_names": [
    "Sauce Labs Onesie",
    "Sauce Labs Bike Light",
    "Sauce Labs Bolt T-Shirt",
    "Test.allTheThings() T-Shirt (Red)",
    "Sauce Labs Backpack",
    "Sauce Labs Fleece Jacket"
  ]
}
```

- **Expected result:** All 6 products appear in non-decreasing price order matching the listed names and prices; equal $15.99 products remain present once each.

##### `TC-SORT-POS-004` - Price (high to low) sorts all products descending by price

- **Scenario ID:** `TS-SORT-POS-004`
- **Module:** `SORT` Product Sorting
- **Category:** Positive
- **Priority:** High
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-SORT-04`
- **Preconditions:**
  1. Authenticated on /inventory.html.
- **Test steps:**
  1. Select Price (high to low) in the sort dropdown.
  2. Read all product prices and names in displayed order.
- **Test data:**

```json
{
  "sort_value": "hilo",
  "expected_prices": [
    "$49.99",
    "$29.99",
    "$15.99",
    "$15.99",
    "$9.99",
    "$7.99"
  ],
  "expected_names": [
    "Sauce Labs Fleece Jacket",
    "Sauce Labs Backpack",
    "Sauce Labs Bolt T-Shirt",
    "Test.allTheThings() T-Shirt (Red)",
    "Sauce Labs Bike Light",
    "Sauce Labs Onesie"
  ]
}
```

- **Expected result:** All 6 products appear in non-increasing price order matching the listed names and prices; equal $15.99 products remain present once each.

#### Negative (1)

##### `TC-SORT-NEG-001` - Closing sort dropdown without selecting a new option preserves current order

- **Scenario ID:** `TS-SORT-NEG-001`
- **Module:** `SORT` Product Sorting
- **Category:** Negative
- **Priority:** Low
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-SORT-03`
- **Preconditions:**
  1. Authenticated on /inventory.html.
- **Test steps:**
  1. Select Price (low to high) and record displayed order.
  2. Open the sort dropdown and dismiss it with Escape without choosing another option.
  3. Verify displayed order and selected option.
- **Test data:**

```json
{
  "initial_sort": "lohi",
  "cancelled_action": "Open dropdown then press Escape"
}
```

- **Expected result:** Selected option remains Price (low to high); product order remains [Onesie, Bike Light, Bolt T-Shirt, Red T-Shirt, Backpack, Fleece Jacket]; no navigation, error, or cart change occurs.

#### Boundary (1)

##### `TC-SORT-BND-001` - Equal-price tie boundary keeps both $15.99 products present and adjacent in price sorts

- **Scenario ID:** `TS-SORT-BND-001`
- **Module:** `SORT` Product Sorting
- **Category:** Boundary
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-SORT-03`, `REQ-SORT-04`
- **Preconditions:**
  1. Authenticated on /inventory.html.
- **Test steps:**
  1. Select Price (low to high).
  2. Verify both $15.99 products (Sauce Labs Bolt T-Shirt and Test.allTheThings() T-Shirt (Red)) are present once each and adjacent.
  3. Select Price (high to low) and repeat the verification.
- **Test data:**

```json
{
  "tie_price": "$15.99",
  "tie_products": [
    "Sauce Labs Bolt T-Shirt",
    "Test.allTheThings() T-Shirt (Red)"
  ]
}
```

- **Expected result:** In both price sorts exactly 6 products are shown; both tie-priced products appear exactly once, adjacent to each other, with no product dropped or duplicated; price sequence remains monotonic.

#### Integration (1)

##### `TC-SORT-INT-001` - Products added from a sorted view enter cart with correct identities and prices

- **Scenario ID:** `TS-SORT-INT-001`
- **Module:** `SORT` Product Sorting
- **Category:** Integration
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** `CART`
- **Recorded flow steps:** 4
- **Requirement IDs:** `REQ-SORT-03`, `REQ-CART-01`, `REQ-CART-02`
- **Preconditions:**
  1. Authenticated on /inventory.html with a fresh cart.
- **Test steps:**
  1. Select Price (low to high); verify cheapest is Sauce Labs Onesie ($7.99) and most expensive is Sauce Labs Fleece Jacket ($49.99).
  2. Add Sauce Labs Onesie and Sauce Labs Fleece Jacket to cart.
  3. Open cart and verify both line items, quantities 1, and prices.
- **Test data:**

```json
{
  "sort_value": "lohi",
  "products": [
    {
      "name": "Sauce Labs Onesie",
      "price": "$7.99"
    },
    {
      "name": "Sauce Labs Fleece Jacket",
      "price": "$49.99"
    }
  ]
}
```

- **Expected result:** Cart badge shows 2; cart lists Sauce Labs Onesie at $7.99 and Sauce Labs Fleece Jacket at $49.99 with quantity 1 each; sorting display order does not alter product identity, price, or cart count.

### CART - Shopping Cart

*Requirement focus:* Add multiple products, verify count/details/prices, remove products, cart updates, inventory-cart navigation.

#### Positive (2)

##### `TC-CART-POS-001` - Adding multiple products updates badge and cart displays correct items, quantities, prices

- **Scenario ID:** `TS-CART-POS-001`
- **Module:** `CART` Shopping Cart
- **Category:** Positive
- **Priority:** Critical
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** 5, 8, 9
- **Requirement IDs:** `REQ-CART-01`, `REQ-CART-02`
- **Preconditions:**
  1. Authenticated on /inventory.html with a fresh cart.
- **Test steps:**
  1. Add Sauce Labs Fleece Jacket to cart.
  2. Add Test.allTheThings() T-Shirt (Red) to cart.
  3. Verify header cart badge shows 2 and cart link reports 2 items.
  4. Open the cart and verify line items, descriptions, quantities, and prices.
- **Test data:**

```json
{
  "products": [
    {
      "name": "Sauce Labs Fleece Jacket",
      "price": "$49.99"
    },
    {
      "name": "Test.allTheThings() T-Shirt (Red)",
      "price": "$15.99"
    }
  ]
}
```

- **Expected result:** Cart opens at /cart.html with exactly 2 line items; each shows the correct product name, non-empty description, quantity 1, and exact price ($49.99 and $15.99); cart badge remains 2.

##### `TC-CART-POS-002` - Removing one product from a multi-item cart updates badge and remaining line

- **Scenario ID:** `TS-CART-POS-002`
- **Module:** `CART` Shopping Cart
- **Category:** Positive
- **Priority:** High
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CART-03`
- **Preconditions:**
  1. Authenticated; cart contains Sauce Labs Backpack and Sauce Labs Bike Light; on /cart.html.
- **Test steps:**
  1. Click Remove for Sauce Labs Backpack.
  2. Verify cart line items and header badge.
- **Test data:**

```json
{
  "initial_cart": [
    "Sauce Labs Backpack",
    "Sauce Labs Bike Light"
  ],
  "remove_product": "Sauce Labs Backpack"
}
```

- **Expected result:** Only Sauce Labs Bike Light remains in cart with quantity 1 and price $9.99; Sauce Labs Backpack is gone; cart badge updates from 2 to 1; no error is shown.

#### Negative (1)

##### `TC-CART-NEG-001` - Removed cart item stays absent after page reload

- **Scenario ID:** `TS-CART-NEG-001`
- **Module:** `CART` Shopping Cart
- **Category:** Negative
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CART-03`
- **Preconditions:**
  1. Cart contains Sauce Labs Backpack and Sauce Labs Bike Light; Sauce Labs Backpack has just been removed; cart badge is 1.
- **Test steps:**
  1. Reload /cart.html.
  2. Verify cart contents and badge.
- **Test data:**

```json
{
  "removed_product": "Sauce Labs Backpack",
  "remaining_product": "Sauce Labs Bike Light"
}
```

- **Expected result:** After reload, Sauce Labs Backpack does not reappear; only Sauce Labs Bike Light remains with quantity 1 and price $9.99; badge shows 1.

#### Boundary (1)

##### `TC-CART-BND-001` - Removing the only cart item shows empty cart state and hides badge

- **Scenario ID:** `TS-CART-BND-001`
- **Module:** `CART` Shopping Cart
- **Category:** Boundary
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CART-03`
- **Preconditions:**
  1. Authenticated; cart contains only Sauce Labs Backpack; on /cart.html.
- **Test steps:**
  1. Click Remove for Sauce Labs Backpack.
  2. Verify cart line items, header badge, and available cart actions.
- **Test data:**

```json
{
  "only_product": "Sauce Labs Backpack"
}
```

- **Expected result:** Cart shows zero line items (empty cart state); header cart badge is not visible; Continue Shopping and Checkout controls remain available; no stale Backpack entry or error appears.

#### Integration (1)

##### `TC-CART-INT-001` - Continue Shopping round-trip preserves cart and inventory Add/Remove state

- **Scenario ID:** `TS-CART-INT-001`
- **Module:** `CART` Shopping Cart
- **Category:** Integration
- **Priority:** High
- **Depends on modules:** `AUTH`, `INV`
- **Integrates with:** `INV`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CART-04`, `REQ-CART-01`, `REQ-CART-02`
- **Preconditions:**
  1. Authenticated; cart contains Sauce Labs Backpack only; on /cart.html.
- **Test steps:**
  1. Click Continue Shopping.
  2. Verify /inventory.html loads, badge shows 1, and Backpack button shows Remove.
  3. Add Sauce Labs Bike Light from inventory.
  4. Open cart and verify both products appear with quantity 1 and correct prices.
- **Test data:**

```json
{
  "initial_product": "Sauce Labs Backpack",
  "added_product": "Sauce Labs Bike Light"
}
```

- **Expected result:** Continue Shopping returns to /inventory.html with cart badge 1 and Backpack button as Remove; adding Bike Light updates badge to 2; cart lists Backpack $29.99 and Bike Light $9.99 with quantity 1 each.

### CHK - Checkout Information

*Requirement focus:* First name, last name, postal code mandatory validation, empty-field errors, cancellation, valid continuation.

#### Positive (1)

##### `TC-CHK-POS-001` - Valid first name, last name, and postal code continue to order overview

- **Scenario ID:** `TS-CHK-POS-001`
- **Module:** `CHK` Checkout Information
- **Category:** Positive
- **Priority:** Critical
- **Depends on modules:** `AUTH`, `CART`
- **Integrates with:** `OVR`
- **Recorded flow steps:** 11, 12, 13, 14, 15
- **Requirement IDs:** `REQ-CHK-01`, `REQ-CHK-04`
- **Preconditions:**
  1. Authenticated with at least one product in cart; on /cart.html.
- **Test steps:**
  1. Click Checkout to open /checkout-step-one.html.
  2. Enter First Name sachin.
  3. Enter Last Name kumar.
  4. Enter Zip/Postal Code 800056.
  5. Click Continue.
- **Test data:**

```json
{
  "firstName": "sachin",
  "lastName": "kumar",
  "postalCode": "800056"
}
```

- **Expected result:** User is navigated to /checkout-step-two.html with heading "Checkout: Overview"; no validation error is displayed; order summary is rendered.

#### Negative (3)

##### `TC-CHK-NEG-001` - Submitting checkout with all fields empty shows First Name required error

- **Scenario ID:** `TS-CHK-NEG-001`
- **Module:** `CHK` Checkout Information
- **Category:** Negative
- **Priority:** High
- **Depends on modules:** `AUTH`, `CART`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CHK-01`, `REQ-CHK-02`
- **Preconditions:**
  1. Authenticated with at least one cart item; on /checkout-step-one.html.
- **Test steps:**
  1. Leave First Name, Last Name, and Zip/Postal Code blank.
  2. Click Continue.
- **Test data:**

```json
{
  "firstName": "",
  "lastName": "",
  "postalCode": ""
}
```

- **Expected result:** Page stays on /checkout-step-one.html and displays "Error: First Name is required"; user is not taken to overview; cart contents remain unchanged.

##### `TC-CHK-NEG-002` - Submitting checkout with only First Name filled shows Last Name required error

- **Scenario ID:** `TS-CHK-NEG-002`
- **Module:** `CHK` Checkout Information
- **Category:** Negative
- **Priority:** High
- **Depends on modules:** `AUTH`, `CART`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CHK-01`, `REQ-CHK-02`
- **Preconditions:**
  1. Authenticated with at least one cart item; on /checkout-step-one.html.
- **Test steps:**
  1. Enter First Name sachin.
  2. Leave Last Name and Zip/Postal Code blank.
  3. Click Continue.
- **Test data:**

```json
{
  "firstName": "sachin",
  "lastName": "",
  "postalCode": ""
}
```

- **Expected result:** Page stays on /checkout-step-one.html and displays "Error: Last Name is required"; overview is not shown.

##### `TC-CHK-NEG-003` - Submitting checkout without postal code shows Postal Code required error

- **Scenario ID:** `TS-CHK-NEG-003`
- **Module:** `CHK` Checkout Information
- **Category:** Negative
- **Priority:** High
- **Depends on modules:** `AUTH`, `CART`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CHK-01`, `REQ-CHK-02`
- **Preconditions:**
  1. Authenticated with at least one cart item; on /checkout-step-one.html.
- **Test steps:**
  1. Enter First Name sachin.
  2. Enter Last Name kumar.
  3. Leave Zip/Postal Code blank.
  4. Click Continue.
- **Test data:**

```json
{
  "firstName": "sachin",
  "lastName": "kumar",
  "postalCode": ""
}
```

- **Expected result:** Page stays on /checkout-step-one.html and displays "Error: Postal Code is required"; overview is not shown.

#### Boundary (1)

##### `TC-CHK-BND-001` - Single-character mandatory field values are accepted and continue to overview

- **Scenario ID:** `TS-CHK-BND-001`
- **Module:** `CHK` Checkout Information
- **Category:** Boundary
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `CART`
- **Integrates with:** `OVR`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CHK-01`, `REQ-CHK-04`
- **Preconditions:**
  1. Authenticated; cart contains Sauce Labs Backpack only; on /checkout-step-one.html.
- **Test steps:**
  1. Enter First Name A.
  2. Enter Last Name B.
  3. Enter Zip/Postal Code C.
  4. Click Continue.
- **Test data:**

```json
{
  "firstName": "A",
  "lastName": "B",
  "postalCode": "C"
}
```

- **Expected result:** Single-character values satisfy mandatory fields and navigate to /checkout-step-two.html (Checkout: Overview); no validation error is shown.

#### Integration (2)

##### `TC-CHK-INT-001` - Cancel from checkout information returns to cart with items preserved

- **Scenario ID:** `TS-CHK-INT-001`
- **Module:** `CHK` Checkout Information
- **Category:** Integration
- **Priority:** High
- **Depends on modules:** `AUTH`, `CART`
- **Integrates with:** `CART`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CHK-03`
- **Preconditions:**
  1. Authenticated; cart contains Sauce Labs Backpack only; on /checkout-step-one.html.
- **Test steps:**
  1. Click Cancel.
  2. Verify URL, cart line item, and badge.
  3. Verify no order confirmation or checkout overview is shown.
- **Test data:**

```json
{
  "cart_product": "Sauce Labs Backpack",
  "cancel_from": "/checkout-step-one.html"
}
```

- **Expected result:** User returns to /cart.html; Sauce Labs Backpack remains listed with quantity 1 and price $29.99; badge shows 1; no order was placed.

##### `TC-CHK-INT-002` - Validation error clears and checkout proceeds after correcting required fields

- **Scenario ID:** `TS-CHK-INT-002`
- **Module:** `CHK` Checkout Information
- **Category:** Integration
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `CART`
- **Integrates with:** `OVR`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CHK-01`, `REQ-CHK-04`
- **Preconditions:**
  1. Authenticated with at least one cart item; on /checkout-step-one.html.
- **Test steps:**
  1. Click Continue with all fields empty and verify error is shown.
  2. Enter First Name sachin, Last Name kumar, Zip/Postal Code 800056.
  3. Click Continue.
  4. Verify overview page loads without the previous validation error.
- **Test data:**

```json
{
  "firstName": "sachin",
  "lastName": "kumar",
  "postalCode": "800056"
}
```

- **Expected result:** After correction, checkout advances to /checkout-step-two.html (Checkout: Overview) and no "First Name is required" error remains visible.

### OVR - Order Overview

*Requirement focus:* Selected products, subtotal, tax, total, read-only summary, Cancel and Finish actions.

#### Positive (1)

##### `TC-OVR-POS-001` - Order overview shows selected products and correct subtotal, tax, and total

- **Scenario ID:** `TS-OVR-POS-001`
- **Module:** `OVR` Order Overview
- **Category:** Positive
- **Priority:** Critical
- **Depends on modules:** `AUTH`, `CART`, `CHK`
- **Integrates with:** None
- **Recorded flow steps:** 16
- **Requirement IDs:** `REQ-OVR-01`, `REQ-OVR-02`, `REQ-OVR-03`
- **Preconditions:**
  1. Authenticated; Backpack and Bike Light in cart; checkout info completed; on /checkout-step-two.html.
- **Test steps:**
  1. Verify each overview line item name, quantity, and price.
  2. Read Item total, Tax, and Total labels.
  3. Verify Finish and Cancel actions are present.
- **Test data:**

```json
{
  "items": [
    {
      "name": "Sauce Labs Backpack",
      "quantity": 1,
      "price": "$29.99"
    },
    {
      "name": "Sauce Labs Bike Light",
      "quantity": 1,
      "price": "$9.99"
    }
  ],
  "expected_subtotal": "Item total: $39.98",
  "expected_tax": "Tax: $3.20",
  "expected_total": "Total: $43.18"
}
```

- **Expected result:** Overview heading is "Checkout: Overview"; both products appear with quantity 1 and exact prices; totals read "Item total: $39.98", "Tax: $3.20", "Total: $43.18"; Cancel and Finish are available.

#### Negative (1)

##### `TC-OVR-NEG-001` - Order overview is read-only with no editable quantity or price controls

- **Scenario ID:** `TS-OVR-NEG-001`
- **Module:** `OVR` Order Overview
- **Category:** Negative
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `CART`, `CHK`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-OVR-03`
- **Preconditions:**
  1. Authenticated with at least one cart item; checkout info completed; on /checkout-step-two.html.
- **Test steps:**
  1. Inspect overview line items and totals for editable quantity/price inputs.
  2. Verify available interactive actions are limited to Cancel and Finish (plus navigation menu).
  3. Verify displayed prices remain equal to catalog/cart prices.
- **Test data:**

```json
{
  "item": "Sauce Labs Backpack",
  "price": "$29.99"
}
```

- **Expected result:** No editable quantity, price, or product fields exist in the overview; item quantity stays 1 and price stays $29.99; only Cancel and Finish actions can change page state.

#### Boundary (1)

##### `TC-OVR-BND-001` - Single-item order tax rounding totals are correct

- **Scenario ID:** `TS-OVR-BND-001`
- **Module:** `OVR` Order Overview
- **Category:** Boundary
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `CART`, `CHK`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-OVR-01`, `REQ-OVR-02`
- **Preconditions:**
  1. Authenticated; cart contains only Sauce Labs Backpack ($29.99); checkout info completed; on /checkout-step-two.html.
- **Test steps:**
  1. Verify overview shows one line item for Sauce Labs Backpack with quantity 1.
  2. Read subtotal, tax, and total labels.
- **Test data:**

```json
{
  "items": [
    {
      "name": "Sauce Labs Backpack",
      "quantity": 1,
      "price": "$29.99"
    }
  ],
  "expected_subtotal": "Item total: $29.99",
  "expected_tax": "Tax: $2.40",
  "expected_total": "Total: $32.39"
}
```

- **Expected result:** Single-item order overview displays one line item and totals "Item total: $29.99", "Tax: $2.40", "Total: $32.39" (8% tax rounded to 2 decimals).

#### Integration (1)

##### `TC-OVR-INT-001` - Overview reflects cart removal before checkout

- **Scenario ID:** `TS-OVR-INT-001`
- **Module:** `OVR` Order Overview
- **Category:** Integration
- **Priority:** High
- **Depends on modules:** `AUTH`, `CART`, `CHK`
- **Integrates with:** `CART`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-OVR-01`, `REQ-OVR-02`, `REQ-CART-03`
- **Preconditions:**
  1. Authenticated on /inventory.html with a fresh cart.
- **Test steps:**
  1. Add Sauce Labs Backpack and Sauce Labs Bike Light to cart.
  2. Open cart and remove Sauce Labs Backpack.
  3. Click Checkout; enter sachin / kumar / 800056; click Continue.
  4. Verify overview line items, subtotal, tax, and total.
- **Test data:**

```json
{
  "removed_product": "Sauce Labs Backpack",
  "remaining_product": {
    "name": "Sauce Labs Bike Light",
    "quantity": 1,
    "price": "$9.99"
  },
  "expected_subtotal": "Item total: $9.99",
  "expected_tax": "Tax: $0.80",
  "expected_total": "Total: $10.79"
}
```

- **Expected result:** Overview lists only Sauce Labs Bike Light (quantity 1, $9.99); totals read "Item total: $9.99", "Tax: $0.80", "Total: $10.79"; removed Backpack is absent and badge remains 1.

### CMP - Purchase Completion

*Requirement focus:* Finish order, confirmation content, Back to products/home, cart cleared.

#### Positive (1)

##### `TC-CMP-POS-001` - Finishing a multi-item order shows confirmation and clears the cart

- **Scenario ID:** `TS-CMP-POS-001`
- **Module:** `CMP` Purchase Completion
- **Category:** Positive
- **Priority:** Critical
- **Depends on modules:** `AUTH`, `CART`, `CHK`, `OVR`
- **Integrates with:** `CART`
- **Recorded flow steps:** 17, 18
- **Requirement IDs:** `REQ-CMP-01`, `REQ-CMP-03`
- **Preconditions:**
  1. Authenticated; Backpack and Bike Light in cart; checkout info completed; on /checkout-step-two.html.
- **Test steps:**
  1. Click Finish.
  2. Verify confirmation page URL, heading, header, and message.
  3. Verify header cart badge is cleared.
- **Test data:**

```json
{
  "items": [
    "Sauce Labs Backpack",
    "Sauce Labs Bike Light"
  ],
  "expected_heading": "Checkout: Complete!",
  "expected_header": "Thank you for your order!",
  "expected_text": "Your order has been dispatched, and will arrive just as fast as the pony can get there!"
}
```

- **Expected result:** User lands on /checkout-complete.html showing "Checkout: Complete!", "Thank you for your order!", and the dispatch message; cart badge is hidden/0, confirming cart cleared.

#### Negative (1)

##### `TC-CMP-NEG-001` - Cancelling on overview prevents order confirmation and preserves cart

- **Scenario ID:** `TS-CMP-NEG-001`
- **Module:** `CMP` Purchase Completion
- **Category:** Negative
- **Priority:** High
- **Depends on modules:** `AUTH`, `CART`, `CHK`, `OVR`
- **Integrates with:** `OVR`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CHK-03`, `REQ-OVR-03`
- **Preconditions:**
  1. Authenticated; Backpack in cart; checkout info completed; on /checkout-step-two.html.
- **Test steps:**
  1. Click Cancel on order overview.
  2. Verify resulting URL and cart state.
  3. Verify confirmation content is not displayed.
- **Test data:**

```json
{
  "cart_product": "Sauce Labs Backpack"
}
```

- **Expected result:** User is returned to /inventory.html; no "Thank you for your order!" confirmation is shown; cart badge still shows 1 and Backpack remains in cart.

#### Boundary (1)

##### `TC-CMP-BND-001` - Minimum single-quantity order completes successfully and clears cart

- **Scenario ID:** `TS-CMP-BND-001`
- **Module:** `CMP` Purchase Completion
- **Category:** Boundary
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `CART`, `CHK`, `OVR`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CMP-01`, `REQ-CMP-03`
- **Preconditions:**
  1. Authenticated; cart contains only Sauce Labs Onesie ($7.99); checkout info completed; on /checkout-step-two.html.
- **Test steps:**
  1. Click Finish on the single-item overview.
  2. Verify confirmation header and message.
  3. Verify cart badge is cleared.
- **Test data:**

```json
{
  "items": [
    {
      "name": "Sauce Labs Onesie",
      "quantity": 1,
      "price": "$7.99"
    }
  ]
}
```

- **Expected result:** Single-item order completes to /checkout-complete.html with header "Thank you for your order!" and dispatch text; cart badge is hidden/0.

#### Integration (1)

##### `TC-CMP-INT-001` - Back to products after completion returns clean inventory and new cart can start

- **Scenario ID:** `TS-CMP-INT-001`
- **Module:** `CMP` Purchase Completion
- **Category:** Integration
- **Priority:** High
- **Depends on modules:** `AUTH`, `CART`, `CHK`, `OVR`
- **Integrates with:** `INV`, `CART`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CMP-02`, `REQ-CMP-03`
- **Preconditions:**
  1. Authenticated; an order has just been completed with confirmed empty cart; on /checkout-complete.html.
- **Test steps:**
  1. Click Back to products.
  2. Verify /inventory.html loads with cart badge hidden.
  3. Verify product buttons show Add to cart (not Remove).
  4. Add Sauce Labs Backpack and verify badge shows 1.
- **Test data:**

```json
{
  "new_product": "Sauce Labs Backpack"
}
```

- **Expected result:** Back to products returns to /inventory.html; cart badge is hidden and all products show Add to cart; adding Backpack starts a fresh cart with badge 1.

### LOGOUT - Logout & Access Control

*Requirement focus:* Logout returns to login; protected pages are inaccessible after logout.

#### Positive (1)

##### `TC-LOGOUT-POS-001` - Logout from inventory via menu returns to login page

- **Scenario ID:** `TS-LOGOUT-POS-001`
- **Module:** `LOGOUT` Logout & Access Control
- **Category:** Positive
- **Priority:** Critical
- **Depends on modules:** `AUTH`
- **Integrates with:** None
- **Recorded flow steps:** 35, 36
- **Requirement IDs:** `REQ-LOGOUT-01`
- **Preconditions:**
  1. Authenticated as standard_user on /inventory.html.
- **Test steps:**
  1. Click Open Menu.
  2. Click Logout.
  3. Verify resulting URL and page content.
- **Test data:**

```json
{
  "start_url": "/inventory.html"
}
```

- **Expected result:** User is redirected to https://www.saucedemo.com/ (login page); login form is displayed; inventory and product content are no longer shown.

#### Negative (1)

##### `TC-LOGOUT-NEG-001` - All protected routes are denied after logout with route-specific error

- **Scenario ID:** `TS-LOGOUT-NEG-001`
- **Module:** `LOGOUT` Logout & Access Control
- **Category:** Negative
- **Priority:** Critical
- **Depends on modules:** `AUTH`
- **Integrates with:** `INV`, `CART`, `CHK`, `OVR`, `CMP`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-LOGOUT-02`
- **Preconditions:**
  1. Authenticated as standard_user, then logged out; on login page /.
- **Test steps:**
  1. Attempt direct navigation to /inventory.html.
  2. Attempt direct navigation to /cart.html.
  3. Attempt direct navigation to /checkout-step-one.html.
  4. Attempt direct navigation to /checkout-step-two.html.
  5. Attempt direct navigation to /checkout-complete.html.
  6. For each attempt record URL and error banner.
- **Test data:**

```json
{
  "protected_paths": [
    "/inventory.html",
    "/cart.html",
    "/checkout-step-one.html",
    "/checkout-step-two.html",
    "/checkout-complete.html"
  ]
}
```

- **Expected result:** Every protected path redirects to / and shows "Epic sadface: You can only access '<path>' when you are logged in." for that path; no protected page content is accessible.

#### Boundary (1)

##### `TC-LOGOUT-BND-001` - Logout from deepest confirmation page terminates session and protects routes

- **Scenario ID:** `TS-LOGOUT-BND-001`
- **Module:** `LOGOUT` Logout & Access Control
- **Category:** Boundary
- **Priority:** Medium
- **Depends on modules:** `AUTH`, `CART`, `CHK`, `OVR`, `CMP`
- **Integrates with:** None
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-LOGOUT-01`, `REQ-LOGOUT-02`
- **Preconditions:**
  1. Authenticated; order just completed; on /checkout-complete.html.
- **Test steps:**
  1. Click Open Menu on confirmation page.
  2. Click Logout.
  3. Verify return to login page.
  4. Attempt direct navigation to /checkout-complete.html and /inventory.html.
- **Test data:**

```json
{
  "start_url": "/checkout-complete.html",
  "post_logout_probes": [
    "/checkout-complete.html",
    "/inventory.html"
  ]
}
```

- **Expected result:** Even from the deepest page, Logout returns to / login; both protected probes redirect to / with the matching protected-route error; confirmation content is no longer accessible.

#### Integration (1)

##### `TC-LOGOUT-INT-001` - Logout and re-login cycle restores inventory access in a new session

- **Scenario ID:** `TS-LOGOUT-INT-001`
- **Module:** `LOGOUT` Logout & Access Control
- **Category:** Integration
- **Priority:** High
- **Depends on modules:** `AUTH`
- **Integrates with:** `AUTH`, `INV`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-LOGOUT-01`, `REQ-AUTH-01`
- **Preconditions:**
  1. Authenticated on /inventory.html.
- **Test steps:**
  1. Open menu and click Logout; verify login page /.
  2. Enter standard_user / secret_sauce and click Login.
  3. Verify redirect to /inventory.html and presence of 6 products.
- **Test data:**

```json
{
  "username": "standard_user",
  "password": "secret_sauce"
}
```

- **Expected result:** Logout ends the previous session; logging in again succeeds and returns to /inventory.html with all 6 products visible and no login error.

### Cross-Module End-to-End Scenarios (`E2E`)

These journeys are listed once here and mapped to every module they traverse in Section 4; they are intentionally not repeated under individual module headings.

##### `TC-E2E-001` - Complete purchase journey from login through confirmation, Back to products, and logout

- **Scenario ID:** `TS-E2E-001`
- **Module:** `E2E` Cross-Module
- **Category:** End-to-End
- **Priority:** Critical
- **Depends on modules:** None
- **Integrates with:** `AUTH`, `INV`, `SORT`, `CART`, `CHK`, `OVR`, `CMP`, `LOGOUT`
- **Modules involved:** `AUTH`, `INV`, `SORT`, `CART`, `CHK`, `OVR`, `CMP`, `LOGOUT`
- **Recorded flow steps:** 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36
- **Requirement IDs:** `REQ-CROSS-01`, `REQ-AUTH-01`, `REQ-INV-01`, `REQ-INV-02`, `REQ-INV-03`, `REQ-SORT-03`, `REQ-CART-01`, `REQ-CART-02`, `REQ-CHK-01`, `REQ-CHK-04`, `REQ-OVR-01`, `REQ-OVR-02`, `REQ-CMP-01`, `REQ-CMP-02`, `REQ-CMP-03`, `REQ-LOGOUT-01`, `REQ-LOGOUT-02`
- **Preconditions:**
  1. Fresh browser context; SauceDemo reachable; no authenticated session or cart items.
- **Test steps:**
  1. Open / and log in as standard_user / secret_sauce; verify /inventory.html has 6 products.
  2. Sort Price (low to high) and verify Fleece Jacket is last ($49.99).
  3. Add Sauce Labs Fleece Jacket, open its details, click Back to products.
  4. Add Test.allTheThings() T-Shirt (Red); verify cart badge shows 2.
  5. Open cart and verify both products with quantity 1 and prices $49.99 / $15.99.
  6. Click Checkout; fill sachin / kumar / 800056; click Continue.
  7. On Order Overview verify both items and totals: Item total $65.98, Tax $5.28, Total $71.26.
  8. Click Finish and verify confirmation header and message.
  9. Click Back to products; verify inventory and hidden cart badge.
  10. Open menu, click Logout; verify login page; direct /inventory.html redirects to / with protected-route error.
- **Test data:**

```json
{
  "credentials": {
    "username": "standard_user",
    "password": "secret_sauce"
  },
  "sort_value": "lohi",
  "products": [
    {
      "name": "Sauce Labs Fleece Jacket",
      "price": "$49.99"
    },
    {
      "name": "Test.allTheThings() T-Shirt (Red)",
      "price": "$15.99"
    }
  ],
  "checkout": {
    "firstName": "sachin",
    "lastName": "kumar",
    "postalCode": "800056"
  },
  "expected_subtotal": "Item total: $65.98",
  "expected_tax": "Tax: $5.28",
  "expected_total": "Total: $71.26",
  "expected_confirmation_header": "Thank you for your order!",
  "expected_confirmation_text": "Your order has been dispatched, and will arrive just as fast as the pony can get there!",
  "expected_post_logout_error": "Epic sadface: You can only access '/inventory.html' when you are logged in."
}
```

- **Expected result:** Entire journey succeeds: login opens 6-product inventory; sort, add, details/back, cart count/lines all correct; checkout reaches overview with exact totals $65.98/$5.28/$71.26; Finish shows confirmation and clears badge; Back to products returns clean inventory; Logout returns login and blocks /inventory.html with route error.

##### `TC-E2E-002` - Cart modification, checkout cancellation/resume, completion, and logout journey preserves state

- **Scenario ID:** `TS-E2E-002`
- **Module:** `E2E` Cross-Module
- **Category:** End-to-End
- **Priority:** High
- **Depends on modules:** None
- **Integrates with:** `AUTH`, `INV`, `CART`, `CHK`, `OVR`, `CMP`, `LOGOUT`
- **Modules involved:** `AUTH`, `INV`, `CART`, `CHK`, `OVR`, `CMP`, `LOGOUT`
- **Recorded flow steps:** Design-only (not in recorded flow)
- **Requirement IDs:** `REQ-CROSS-02`, `REQ-AUTH-01`, `REQ-INV-01`, `REQ-CART-01`, `REQ-CART-03`, `REQ-CART-04`, `REQ-CHK-03`, `REQ-CHK-04`, `REQ-OVR-01`, `REQ-OVR-02`, `REQ-OVR-03`, `REQ-CMP-01`, `REQ-CMP-02`, `REQ-CMP-03`, `REQ-LOGOUT-01`, `REQ-LOGOUT-02`
- **Preconditions:**
  1. Fresh browser context; SauceDemo reachable; no authenticated session or cart items.
- **Test steps:**
  1. Log in as standard_user / secret_sauce; add Sauce Labs Backpack and Sauce Labs Bike Light; verify badge 2.
  2. Open cart; remove Backpack; verify only Bike Light remains and badge is 1.
  3. Reload cart; verify Backpack stays absent, Bike Light remains, badge 1.
  4. Click Continue Shopping; verify inventory, Backpack button Add to cart, Bike Light button Remove.
  5. Add Sauce Labs Onesie; verify badge 2; open cart and verify Bike Light + Onesie.
  6. Click Checkout, then Cancel; verify return to cart with both items and badge 2.
  7. Click Checkout again; fill sachin / kumar / 800056; click Continue.
  8. Verify overview has Bike Light + Onesie with Item total $17.98, Tax $1.44, Total $19.42.
  9. Click Cancel on overview; verify return to /inventory.html with badge 2 and no confirmation page.
  10. Open cart, click Checkout, fill sachin / kumar / 800056, Continue, then Finish.
  11. Verify confirmation header/text and cleared cart badge.
  12. Click Back to products; verify inventory and hidden badge; Logout via menu; attempt /cart.html and verify redirect/error.
- **Test data:**

```json
{
  "credentials": {
    "username": "standard_user",
    "password": "secret_sauce"
  },
  "initial_products": [
    "Sauce Labs Backpack",
    "Sauce Labs Bike Light"
  ],
  "removed_product": "Sauce Labs Backpack",
  "added_product": "Sauce Labs Onesie",
  "checkout": {
    "firstName": "sachin",
    "lastName": "kumar",
    "postalCode": "800056"
  },
  "expected_subtotal": "Item total: $17.98",
  "expected_tax": "Tax: $1.44",
  "expected_total": "Total: $19.42",
  "post_logout_probe": "/cart.html",
  "expected_post_logout_error": "Epic sadface: You can only access '/cart.html' when you are logged in."
}
```

- **Expected result:** Cart edits persist correctly across reload/navigation; cancelling at checkout info and overview never places an order and keeps cart intact; resumed checkout reaches overview with exact totals $17.98/$1.44/$19.42; Finish shows confirmation and clears cart; Back to products returns clean inventory; Logout returns login and blocks /cart.html with route error.

## 7. Recorded Flow Coverage (`outputs/flows/login.json`)

Recorded flow: `outputs/flows/login.json` - 36 steps, start `https://www.saucedemo.com/`, final path `/`. Reference run: `outputs/web_runs/login_20261219_202142_39ac72.json` (headed replay, 36/36 passed).

Steps 18-34 exercise supplemental features (Generate PDF order, Dynamic Catalog Spinner/Slider) that are not part of the stated requirement; they are covered by `TC-E2E-001` as recorded-flow regression evidence.

| Step | Page path | Action | Recorded description | Mapped test case(s) |
|---:|---|---|---|---|
| 1 | `/` | fill | Fill 'Username' with 'standard_user' | `TC-AUTH-INT-001`, `TC-AUTH-POS-001`, `TC-E2E-001` |
| 2 | `/` | fill | Fill 'Password' with <password> | `TC-AUTH-INT-001`, `TC-AUTH-POS-001`, `TC-E2E-001` |
| 3 | `/` | click | Click 'Login' | `TC-AUTH-INT-001`, `TC-AUTH-POS-001`, `TC-E2E-001` |
| 4 | `/inventory.html` | select | Select 'lohi' in 'Sort products' | `TC-E2E-001`, `TC-SORT-INT-001`, `TC-SORT-POS-003` |
| 5 | `/inventory.html` | click | Click 'Add to cart' | `TC-CART-POS-001`, `TC-E2E-001`, `TC-INV-INT-001` |
| 6 | `/inventory.html` | click | Click 'View details for Sauce Labs Fleece Jacket' | `TC-E2E-001`, `TC-INV-INT-001`, `TC-INV-POS-002` |
| 7 | `/inventory-item.html` | click | Click 'Back to products' | `TC-E2E-001`, `TC-INV-INT-001`, `TC-INV-POS-002` |
| 8 | `/inventory.html` | click | Click 'Add to cart' | `TC-CART-POS-001`, `TC-E2E-001`, `TC-INV-INT-001` |
| 9 | `/inventory.html` | click | Click 'Cart, 2 items' | `TC-CART-POS-001`, `TC-E2E-001`, `TC-INV-INT-001` |
| 10 | `/cart.html` | click | Click '1' | `TC-E2E-001` |
| 11 | `/cart.html` | click | Click 'Checkout' | `TC-CHK-POS-001`, `TC-E2E-001` |
| 12 | `/checkout-step-one.html` | fill | Fill 'First Name' with 'sachin' | `TC-CHK-POS-001`, `TC-E2E-001` |
| 13 | `/checkout-step-one.html` | fill | Fill 'Last Name' with 'kumar' | `TC-CHK-POS-001`, `TC-E2E-001` |
| 14 | `/checkout-step-one.html` | fill | Fill 'Zip/Postal Code' with '800056' | `TC-CHK-POS-001`, `TC-E2E-001` |
| 15 | `/checkout-step-one.html` | click | Click 'Continue' | `TC-CHK-POS-001`, `TC-E2E-001` |
| 16 | `/checkout-step-two.html` | click | Click '1' | `TC-E2E-001`, `TC-OVR-POS-001` |
| 17 | `/checkout-step-two.html` | click | Click 'Finish' | `TC-CMP-POS-001`, `TC-E2E-001` |
| 18 | `/checkout-complete.html` | click | Click 'Generate PDF order' | `TC-CMP-POS-001`, `TC-E2E-001` |
| 19 | `/checkout-complete.html` | click | Click 'Generate PDF order' | `TC-E2E-001` |
| 20 | `/checkout-complete.html` | click | Click '[data-test="checkout-complete-container"]' | `TC-E2E-001` |
| 21 | `/checkout-complete.html` | click | Click 'Open Menu' | `TC-E2E-001` |
| 22 | `/checkout-complete.html` | click | Click 'Dynamic Catalog' | `TC-E2E-001` |
| 23 | `/checkout-complete.html` | click | Click 'Spinner' | `TC-E2E-001` |
| 24 | `/dynamic-catalog-spinner.html` | click | Click 'Sauce Labs Bolt T-Shirt' | `TC-E2E-001` |
| 25 | `/dynamic-catalog-spinner.html` | click | Click 'Open Menu' | `TC-E2E-001` |
| 26 | `/dynamic-catalog-spinner.html` | click | Click 'Dynamic Catalog' | `TC-E2E-001` |
| 27 | `/dynamic-catalog-spinner.html` | click | Click 'Slider' | `TC-E2E-001` |
| 28 | `/dynamic-catalog-slider.html` | click | Click 'Sauce Labs Bike Light' | `TC-E2E-001` |
| 29 | `/dynamic-catalog-slider.html` | click | Click 'Sauce Labs Onesie' | `TC-E2E-001` |
| 30 | `/dynamic-catalog-slider.html` | click | Click 'Sauce Labs Onesie' | `TC-E2E-001` |
| 31 | `/dynamic-catalog-slider.html` | click | Click 'Test.allTheThings() T-Shirt (Red)' | `TC-E2E-001` |
| 32 | `/dynamic-catalog-slider.html` | click | Click 'Sauce Labs Backpack' | `TC-E2E-001` |
| 33 | `/dynamic-catalog-slider.html` | click | Click 'Open Menu' | `TC-E2E-001` |
| 34 | `/dynamic-catalog-slider.html` | click | Click 'All Items' | `TC-E2E-001` |
| 35 | `/inventory.html` | click | Click 'Open Menu' | `TC-E2E-001`, `TC-LOGOUT-POS-001` |
| 36 | `/inventory.html` | click | Click 'Logout' | `TC-E2E-001`, `TC-LOGOUT-POS-001` |

## 8. Duplicate-Prevention Review

Each case has a distinct primary assertion or journey focus. Adjacent cases are separated as follows:

| Module | Overlap risk reviewed | Separation rationale |
|---|---|---|
| `AUTH` | Valid login vs login-to-inventory integration | `POS-001` verifies credential acceptance; `INT-001` verifies session persistence across reload; `INT-002` verifies failed login creates no session and inventory stays guarded. |
| `AUTH` | Invalid credentials variants vs whitespace/long boundary | `NEG-003` covers wrong password/unknown user; `BND-001` covers whitespace-only handling; `NEG-001/002` cover empty fields; `NEG-004` covers locked account. |
| `INV` | Catalog content vs image/edge render boundary | `POS-001` checks all 6 names/descriptions/prices/images; `BND-001` specifically checks first/last card boundaries and image load dimensions; `POS-002` checks details navigation; `NEG-001` checks unknown product ID; `INT-001` checks badge/button handoff to cart. |
| `SORT` | Four sort cases | Each positive case maps to one required UI option (`az`, `za`, `lohi`, `hilo`) with its own expected order; `BND-001` checks equal-price tie behavior; `NEG-001` checks cancelled dropdown selection; `INT-001` checks sorted-to-cart handoff. |
| `CART` | Add/remove vs remove persistence | `POS-002` verifies immediate removal; `NEG-001` verifies removed item does not reappear after reload; `BND-001` verifies last-item empty state; `INT-001` verifies inventory-cart round-trip. |
| `CHK` | Three empty-field negatives | Each targets a different first failing mandatory field and exact message: all empty -> First Name; first only -> Last Name; first+last -> Postal Code. `POS-001` covers valid completion; `INT-002` covers error recovery; `BND-001` covers single-character acceptance; `INT-001` covers cancel-to-cart. |
| `OVR` | Totals vs read-only vs rounding | `POS-001` uses 2 items ($39.98/$3.20/$43.18); `BND-001` uses 1 item rounding ($29.99/$2.40/$32.39); `INT-001` removes an item before checkout ($9.99/$0.80/$10.79); `NEG-001` checks absence of editable controls. |
| `CMP` | Finish vs single-item boundary vs cancel vs Back to products | `POS-001` multi-item finish; `BND-001` minimum single-item finish; `NEG-001` overview cancel prevents confirmation; `INT-001` Back to products clean-state return and new cart. |
| `LOGOUT` | Logout from inventory vs deepest page vs protected routes vs re-login | `POS-001` inventory logout; `BND-001` logout from confirmation; `NEG-001` probes all five protected routes after logout; `INT-001` logout-to-login cycle restores access. |
| `E2E` | Happy path vs edit/cancel/resume | `TC-E2E-001` is the straight happy path including sort, details, totals, Back to products, logout; `TC-E2E-002` adds removal, reload persistence, Continue Shopping, checkout-info cancel, overview cancel/resume, and logout from a different path. |

## 9. Execution Notes

- **Suggested smoke set (Critical, 9 cases):** `TC-AUTH-POS-001`, `TC-INV-POS-001`, `TC-CART-POS-001`, `TC-CHK-POS-001`, `TC-OVR-POS-001`, `TC-CMP-POS-001`, `TC-LOGOUT-POS-001`, `TC-LOGOUT-NEG-001`, `TC-E2E-001`.
- **Execution order:** `AUTH` -> `INV` -> `SORT` -> `CART` -> `CHK` -> `OVR` -> `CMP` -> `LOGOUT` -> `E2E`. Module tests can otherwise run in parallel with isolated browser contexts.
- **Isolation:** Use a fresh Playwright browser context per case (or Reset App State) because cart contents persist in sessionStorage within a tab and can leak across logins in a shared context.
- **Recorded flow automation:** `outputs/flows/login.json` already replays 36/36 in headed and headless modes; cases with non-empty `flow_steps` are candidates for direct replay assertions, while `flow_steps: []` cases require new recorded/scripted Playwright implementations.
- **Failure triage:** Failures in downstream `CHK`/`OVR`/`CMP`/`E2E` cases blocked by an `AUTH`/`CART` failure should reference the upstream test case ID as a dependency rather than being logged as separate duplicate defects.

