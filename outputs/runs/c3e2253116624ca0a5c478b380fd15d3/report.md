# QA Test Case Report: login

- **Run ID:** c3e2253116624ca0a5c478b380fd15d3
- **Feature:** login
- **Generated at:** 2026-12-19T18:46:33.387356+00:00
- **Model:** qwen2.5-coder:3b
- **Total test cases:** 5

## Category Summary

| Category | Count |
| --- | ---: |
| Positive | 1 |
| Negative | 1 |
| Boundary | 1 |
| Security | 1 |
| Edge Cases | 1 |
| **Total** | **5** |

## Requirement Analysis

### Summary

User Login Feature

### Functional Requirements

- As a user, I want to log in using my email and password.
- The system should validate the email format.
- The system should reject incorrect passwords.
- The system should lock the account after 5 consecutive failed attempts.
- The system should allow users to log out.

### Acceptance Criteria

- Given a valid email and password, when a user attempts to log in, the system should authenticate the user and allow them to access the system.
- Given an invalid email format, when a user attempts to log in, the system should reject the login attempt and display an error message indicating the invalid email format.
- Given an incorrect password, when a user attempts to log in, the system should reject the login attempt and display an error message indicating the incorrect password.
- Given 5 consecutive failed login attempts, when a user attempts to log in, the system should lock the account and display an error message indicating that the account has been locked.
- Given a valid email and password, when a user logs out, the system should log the user out and display a confirmation message indicating that the user has been logged out.

### Ambiguities


### Risks

- The system should handle edge cases such as empty email or password fields.
- The system should handle edge cases such as invalid email formats.
- The system should handle edge cases such as incorrect passwords.
- The system should handle edge cases such as 5 consecutive failed login attempts.
- The system should handle edge cases such as user logout.

## Test Cases

### Positive (1)

#### TC_POSITIVE_001 - Verify User can log in with valid email and password

- **Priority:** High
- **Type:** positive
- **Requirement IDs:** REQ_001, REQ_002, REQ_003
- **Preconditions:**
  - User has an active account with valid email and password
- **Steps:**
  1. Open the login page
  2. Enter a valid email address
  3. Enter a valid password
- **Test Data:** `{"email": "test@example.com", "password": "ValidPassword123"}`
- **Expected Result:** User is logged in successfully and can access the system

### Negative (1)

#### TC_NEGATIVE_001 - Verify Incorrect Password Rejection

- **Priority:** High
- **Type:** negative
- **Requirement IDs:** REQ_003
- **Preconditions:**
  - User is logged out
- **Steps:**
  1. Attempt to log in with a valid email and an incorrect password
  2. Observe the system's response
  3. Verify that the login attempt is rejected and an error message is displayed
- **Test Data:** `{"email": "valid@example.com", "password": "wrongpassword"}`
- **Expected Result:** The system should reject the login attempt and display an error message indicating the incorrect password.

### Boundary (1)

#### TC_BOUNDARY_001 - Verify that the system rejects an empty email field when logging in

- **Priority:** High
- **Type:** boundary
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - User is on the login page
- **Steps:**
  1. Click on the login button
  2. Enter an empty email field
  3. Enter a valid password
- **Test Data:** `{"email": ""}`
- **Expected Result:** The system should display an error message indicating that the email field is required.

### Security (1)

#### TC_SECURITY_001 - Verify Authentication: Attempt to log in with a known user's email and a password that is not the correct one

- **Priority:** High
- **Type:** security
- **Requirement IDs:** REQ_003
- **Preconditions:**
  - A valid user account exists with a known email and password
- **Steps:**
  1. Attempt to log in using the known email and an incorrect password
  2. Observe the system's response to the login attempt
  3. Verify that the system rejects the login attempt and displays an error message indicating the incorrect password
- **Test Data:** `{"email": "user@example.com", "password": "wrongpassword"}`
- **Expected Result:** The system should reject the login attempt and display an error message indicating the incorrect password

### Edge Cases (1)

#### TC_EDGE_001 - Verify User Login with Empty Email Field

- **Priority:** High
- **Type:** edge_case
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - User is logged out
- **Steps:**
  1. Open the login page
  2. Enter an empty email field
  3. Click the login button
- **Expected Result:** The system should display an error message indicating that the email field is required.

## Traceability Matrix

- **Requirement coverage:** 60.0%

| Requirement ID | Requirement | Test Cases |
| --- | --- | --- |
| REQ_001 | As a user, I want to log in using my email and password. | TC_POSITIVE_001, TC_BOUNDARY_001, TC_EDGE_001 |
| REQ_002 | The system should validate the email format. | TC_POSITIVE_001 |
| REQ_003 | The system should reject incorrect passwords. | TC_POSITIVE_001, TC_NEGATIVE_001, TC_SECURITY_001 |
| REQ_004 | The system should lock the account after 5 consecutive failed attempts. | none |
| REQ_005 | The system should allow users to log out. | none |
