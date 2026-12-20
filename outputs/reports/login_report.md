# QA Test Case Report: login

- **Run ID:** 1b821d7958154bf297aa98425caafb06
- **Feature:** login
- **Generated at:** 2026-12-19T18:53:10.478276+00:00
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

- User can log in using their email and password
- System validates email format
- System rejects incorrect passwords
- System locks account after 5 consecutive failed attempts
- User can log out

### Acceptance Criteria

- Given a valid email and password, when a user attempts to log in, the system should authenticate the user and allow them to access the system
- Given an invalid email format, when a user attempts to log in, the system should reject the login attempt and display an error message
- Given an incorrect password, when a user attempts to log in, the system should reject the login attempt and display an error message
- Given 5 consecutive failed login attempts, when a user attempts to log in, the system should lock the account and display an error message
- Given a locked account, when a user attempts to log in, the system should display an error message
- Given a valid email and password, when a user logs out, the system should log the user out and display a confirmation message

### Ambiguities


### Risks

- Email format validation may not cover all edge cases
- Incorrect password rejection may not be clear
- Account locking may not be implemented correctly
- Logging out may not be implemented correctly

## Test Cases

### Positive (1)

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
- **Test Data:** `{"email": "test@example.com", "password": "ValidPassword123"}`
- **Expected Result:** User is logged in successfully and can access the system

### Negative (1)

#### TC_NEGATIVE_001 - Verify User cannot log in with an invalid email format

- **Priority:** High
- **Type:** negative
- **Requirement IDs:** REQ_002
- **Preconditions:**
  - A user account exists with a valid email and password
- **Steps:**
  1. Attempt to log in using an email with an invalid format
  2. Enter the email in the login form
  3. Submit the login form
- **Test Data:** `{"email": "invalid-email.com", "password": "validpassword"}`
- **Expected Result:** The system should reject the login attempt and display an error message indicating an invalid email format

### Boundary (1)

#### TC_BOUNDARY_001 - Verify User can log in using their email and password

- **Priority:** High
- **Type:** boundary
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - User has an account with valid email and password
- **Steps:**
  1. Attempt to log in with a valid email and password
  2. Verify that the system authenticates the user and allows them to access the system
  3. Verify that the system displays a confirmation message indicating successful login
- **Expected Result:** User is logged in and system displays confirmation message

### Security (1)

#### TC_SECURITY_001 - Verify Authentication Bypass via SQL Injection

- **Priority:** High
- **Type:** security
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - A user has access to the login page
- **Steps:**
  1. Navigate to the login page
  2. Enter a valid email address
  3. Enter a password that contains a SQL injection payload (e.g., ' OR '1'='1')
- **Test Data:** `{"password": "' OR '1'='1'"}`
- **Expected Result:** The system should not authenticate the user and display an error message indicating a failed login attempt.
- **Assumptions:**
  - The system does not properly sanitize user input

### Edge Cases (1)

#### TC_EDGE_001 - Verify User can log in using an email with a period in the domain part

- **Priority:** High
- **Type:** edge_case
- **Requirement IDs:** REQ_001
- **Preconditions:**
  - User has an account with an email containing a period in the domain part
- **Steps:**
  1. Attempt to log in using the email with a period in the domain part
  2. Enter the correct password
  3. Submit the login form
- **Test Data:** `{"Email": "user.name@domain.example.com", "Password": "correctpassword"}`
- **Expected Result:** User is logged in successfully
- **Assumptions:**
  - The system correctly handles emails with periods in the domain part

## Traceability Matrix

- **Requirement coverage:** 60.0%

| Requirement ID | Requirement | Test Cases |
| --- | --- | --- |
| REQ_001 | User can log in using their email and password | TC_POSITIVE_001, TC_BOUNDARY_001, TC_SECURITY_001, TC_EDGE_001 |
| REQ_002 | System validates email format | TC_POSITIVE_001, TC_NEGATIVE_001 |
| REQ_003 | System rejects incorrect passwords | TC_POSITIVE_001 |
| REQ_004 | System locks account after 5 consecutive failed attempts | none |
| REQ_005 | User can log out | none |
