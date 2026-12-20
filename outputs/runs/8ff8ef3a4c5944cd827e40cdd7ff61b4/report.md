# QA Test Case Report: login

- **Run ID:** 8ff8ef3a4c5944cd827e40cdd7ff61b4
- **Feature:** login
- **Generated at:** 2026-12-19T18:30:59.226105+00:00
- **Model:** qwen2.5-coder:3b
- **Total test cases:** 10

## Category Summary

| Category | Count |
| --- | ---: |
| Positive | 2 |
| Negative | 2 |
| Boundary | 2 |
| Security | 2 |
| Edge Cases | 2 |
| **Total** | **10** |

## Requirement Analysis

### Summary

User Login Feature

### Functional Requirements

- User can log in using their email and password
- System validates email format
- System rejects incorrect passwords
- System locks account after 5 consecutive failed attempts
- User can log out

### Acceptance Criteria

- Given a valid email and password, when a user attempts to log in, the system should authenticate the user and allow them to access the application
- Given an invalid email format, when a user attempts to log in, the system should display an error message indicating the email format is incorrect
- Given an incorrect password, when a user attempts to log in, the system should display an error message indicating the password is incorrect
- Given 5 consecutive failed attempts, when a user attempts to log in, the system should lock the account and display an error message indicating the account is locked
- Given a valid email and password, when a user logs out, the system should clear the user's session and log them out of the application

### Ambiguities


### Risks

- Email format validation may not cover all edge cases
- Incorrect password rejection may not be accurate
- Account locking may not be implemented correctly
- Session management may not be robust

## Test Cases

### Positive (2)

#### TC_POSITIVE_001 - Verify User can log in using valid email and password

- **Priority:** High
- **Type:** positive
- **Requirement IDs:** REQ_001, REQ_002, REQ_003
- **Preconditions:**
  - User has an active account with valid email and password
- **Steps:**
  1. Open the login page
  2. Enter a valid email address
  3. Enter a valid password
  4. Click the login button
- **Test Data:** `{"email": "test@example.com", "password": "password123"}`
- **Expected Result:** User is logged in successfully and redirected to the home page

#### TC_POSITIVE_002 - Verify User can log in using valid email and password after account lock

- **Priority:** High
- **Type:** positive
- **Requirement IDs:** REQ_001, REQ_002, REQ_003, REQ_004
- **Preconditions:**
  - User has an account that has been locked after 5 failed attempts
- **Steps:**
  1. Open the login page
  2. Enter a valid email address
  3. Enter a valid password
  4. Click the login button
  5. Repeat the login process 5 times with incorrect passwords
  6. Attempt to log in again with a valid email and password
  7. User is logged in successfully and redirected to the home page
- **Test Data:** `{"email": "test@example.com", "password": "wrongpassword"}`
- **Expected Result:** User is logged in successfully and redirected to the home page

### Negative (2)

#### TC_NEGATIVE_001 - Verify User can log in using an invalid email format

- **Priority:** High
- **Type:** negative
- **Requirement IDs:** REQ_002
- **Preconditions:**
  - User is logged out
- **Steps:**
  1. Attempt to log in with an email that does not match the required format
  2. Enter an email with a missing '@' symbol
  3. Submit the login form
- **Test Data:** `{"email": "invalidemail.com", "password": "validpassword"}`
- **Expected Result:** The system should display an error message indicating that the email format is incorrect

#### TC_NEGATIVE_002 - Verify User can log in with an incorrect password

- **Priority:** Medium
- **Type:** negative
- **Requirement IDs:** REQ_003
- **Preconditions:**
  - User is logged out
- **Steps:**
  1. Attempt to log in with a valid email and an incorrect password
  2. Enter a valid email
  3. Enter an incorrect password
  4. Submit the login form
- **Test Data:** `{"email": "validemail@example.com", "password": "wrongpassword"}`
- **Expected Result:** The system should display an error message indicating that the password is incorrect

### Boundary (2)

#### TC_BOUNDARY_001 - Verify User can log in with a valid email and password

- **Priority:** High
- **Type:** boundary
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - User has an account with a valid email and password
- **Steps:**
  1. Attempt to log in with the valid email and password
  2. Verify that the login is successful and the user is redirected to the dashboard
  3. Verify that the user's session is maintained
- **Test Data:** `{"email": "valid@example.com", "password": "ValidPassword123"}`
- **Expected Result:** The user is logged in successfully and redirected to the dashboard

#### TC_BOUNDARY_002 - Verify User cannot log in with an invalid email format

- **Priority:** High
- **Type:** boundary
- **Requirement IDs:** REQ_002
- **Preconditions:**
  - User has an account with a valid email and password
- **Steps:**
  1. Attempt to log in with an invalid email format (e.g., missing '@' symbol)
  2. Verify that the login fails and an error message indicating an invalid email format is displayed
  3. Verify that the user's session is not maintained
- **Test Data:** `{"email": "invalidemail.com", "password": "ValidPassword123"}`
- **Expected Result:** The login fails and an error message indicating an invalid email format is displayed

### Security (2)

#### TC_SECURITY_001 - Verify Authentication: Attempt to log in with a valid email and password

- **Priority:** High
- **Type:** security
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - User is logged out
- **Steps:**
  1. Attempt to log in with a valid email and password
  2. Observe if the user is successfully logged in and redirected to the application
  3. Verify that the user's session is active
- **Test Data:** `{"email": "valid@example.com", "password": "securepassword123"}`
- **Expected Result:** User is successfully logged in and redirected to the application, and their session is active

#### TC_SECURITY_002 - Verify Authorization: Attempt to log in with a valid email and password from a different user

- **Priority:** Medium
- **Type:** security
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - User is logged out
- **Steps:**
  1. Attempt to log in with a valid email and password from a different user
  2. Observe if the user is successfully logged in and redirected to the application
  3. Verify that the user's session is active
- **Test Data:** `{"email": "differentuser@example.com", "password": "securepassword123"}`
- **Expected Result:** User is successfully logged in and redirected to the application, and their session is active

### Edge Cases (2)

#### TC_EDGE_001 - Verify User can log in with an empty email field

- **Priority:** High
- **Type:** edge_case
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - User is logged out
- **Steps:**
  1. Open the login page
  2. Enter an empty email field
  3. Enter a valid password
  4. Click the login button
- **Test Data:** `{"email": "", "password": "valid_password"}`
- **Expected Result:** The system should display an error message indicating that the email field is required

#### TC_EDGE_002 - Verify User can log in with an empty password field

- **Priority:** High
- **Type:** edge_case
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - User is logged out
- **Steps:**
  1. Open the login page
  2. Enter a valid email
  3. Enter an empty password field
  4. Click the login button
- **Test Data:** `{"email": "valid_email@example.com", "password": ""}`
- **Expected Result:** The system should display an error message indicating that the password field is required

## Traceability Matrix

- **Requirement coverage:** 80.0%

| Requirement ID | Requirement | Test Cases |
| --- | --- | --- |
| REQ_001 | User can log in using their email and password | TC_POSITIVE_001, TC_POSITIVE_002, TC_BOUNDARY_001, TC_SECURITY_001, TC_SECURITY_002, TC_EDGE_001, TC_EDGE_002 |
| REQ_002 | System validates email format | TC_POSITIVE_001, TC_POSITIVE_002, TC_NEGATIVE_001, TC_BOUNDARY_002 |
| REQ_003 | System rejects incorrect passwords | TC_POSITIVE_001, TC_POSITIVE_002, TC_NEGATIVE_002 |
| REQ_004 | System locks account after 5 consecutive failed attempts | TC_POSITIVE_002 |
| REQ_005 | User can log out | none |
