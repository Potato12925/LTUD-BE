# Implemented Auth API Contract (Android handoff)

Base path: `/api/v1`. JSON bodies require `Content-Type: application/json`. Each response has exactly `success`, `code`, `message`, `data`, `errors`, `meta`. Success uses `errors: null`; failure uses `data: null, meta: null`. Absent values are `null`. Errors for invalid fields use arrays under `errors`, such as `{"email":["Not a valid email address."]}`. Auth responses use `Cache-Control: no-store`; throttling sets `Retry-After` in seconds when known. Values below are illustrative placeholders, never actual credentials.

`user`: `id` string, `full_name` string, `email` string or null, `avatar_url` string or null, `university` string or null, `major` string or null, `auth_provider` string (`EMAIL` or `GUEST`), `created_at` integer Unix epoch **milliseconds**. No hash, verification time or revocation state is serialized.

All `expires_in`, `refresh_expires_in`, `resend_after` and `Retry-After` values are integer **seconds**. Email identity: trim and lowercase; no Gmail plus/dot alias rewriting. Passwords: 8–128 Unicode characters, at most 1024 UTF-8 bytes, spaces allowed and never normalized. OTP: JSON string of exactly six ASCII digits, including leading zero. Unknown request properties yield `VALIDATION_ERROR`.

## Public routes

| Method and route | Required JSON | Success | Data |
| --- | --- | --- | --- |
| POST `/auth/register` | `full_name`, `email`, `password`; optional `university`, `major` | 202 `OTP_SENT` | `challenge_id`, `expires_in`, `resend_after` |
| POST `/auth/register/verify` | `challenge_id`, `otp` | 201 `REGISTER_SUCCESS` | `user` |
| POST `/auth/otp/resend` | `challenge_id` | 202 `OTP_SENT` | new `challenge_id`, `expires_in`, `resend_after` |
| POST `/auth/login` | `email`, `password` | 200 `LOGIN_SUCCESS` | `user`, `access_token`, `refresh_token`, `token_type`, `expires_in`, `refresh_expires_in` |
| POST `/auth/password/forgot` | `email` | 202 `PASSWORD_RESET_REQUESTED` | `challenge_id`, `expires_in`, `resend_after` |
| POST `/auth/password/verify` | `challenge_id`, `otp` | 200 `OTP_VERIFIED` | `reset_token`, `expires_in` |
| POST `/auth/password/reset` | `reset_token`, `new_password` | 200 `PASSWORD_RESET_SUCCESS` | null |

Registration request fields: `full_name` is a required nonblank string of at most 255 characters; `email` is a required valid email string, trimmed/lowercased and at most 320 characters; `password` is a required string of 8–128 characters and at most 1024 UTF-8 bytes. `university` and `major` are optional strings or `null`, each at most 255 characters after trimming. Missing, `null`, empty and whitespace-only values become `null`; Unicode including Vietnamese is accepted. Other types and unknown fields return 422 `VALIDATION_ERROR` with field-name arrays under `errors`.

Example registration request and response:

```json
{"full_name":"Nguyen Van A","email":"student@example.com","password":"Example123","university":"PTIT","major":"Information Technology"}
```
```json
{"success":true,"code":"OTP_SENT","message":"Otp sent","data":{"challenge_id":"opaque-challenge","expires_in":300,"resend_after":60},"errors":null,"meta":null}
```

Registration verify request: `{"challenge_id":"opaque-challenge","otp":"012345"}`. Response: `{"success":true,"code":"REGISTER_SUCCESS","message":"Register success","data":{"user":{"id":"uuid-text","full_name":"Nguyen Van A","email":"student@example.com","avatar_url":null,"university":"PTIT","major":"Information Technology","auth_provider":"EMAIL","created_at":1700000000000}},"errors":null,"meta":null}`. No account or JWT exists before OTP verification; verification does not log in. The server saves university and major in the initial OTP challenge and copies them to the user only after successful verification. Do not send registration fields in the verification request; extra fields produce 422 `VALIDATION_ERROR`.

Resend request: `{"challenge_id":"opaque-challenge"}`. Response is the same `OTP_SENT` envelope as registration, with a **new** `challenge_id`. Replace the saved ID. The predecessor is unusable after successful delivery. For registration, the new challenge retains email, full name, password hash, university and major; Android sends only the challenge ID. Password recovery resend remains separate and has no registration fields.

Login request: `{"email":"student@example.com","password":"Example123"}`. Response: `{"success":true,"code":"LOGIN_SUCCESS","message":"Login success","data":{"user":{"id":"uuid-text","full_name":"Nguyen Van A","email":"student@example.com","avatar_url":null,"university":"PTIT","major":"Information Technology","auth_provider":"EMAIL","created_at":1700000000000},"access_token":"access-jwt","refresh_token":"refresh-jwt","token_type":"Bearer","expires_in":900,"refresh_expires_in":604800},"errors":null,"meta":null}`. Login failures for absent, guest, unsupported, unverified and wrong-password accounts share `INVALID_CREDENTIALS`.

Forgot request: `{"email":"student@example.com"}`. Response: `{"success":true,"code":"PASSWORD_RESET_REQUESTED","message":"Password recovery requested","data":{"challenge_id":"opaque-challenge","expires_in":300,"resend_after":60},"errors":null,"meta":null}`. The same status, keys and message are returned for nonexistent or ineligible email. No OTP is sent to those addresses.

Recovery verify request: `{"challenge_id":"opaque-challenge","otp":"012345"}`. Response: `{"success":true,"code":"OTP_VERIFIED","message":"Otp verified","data":{"reset_token":"opaque-reset-token","expires_in":600},"errors":null,"meta":null}`. Keep the reset token only until reset succeeds or expires.

Reset request: `{"reset_token":"opaque-reset-token","new_password":"another long password"}`. Response: `{"success":true,"code":"PASSWORD_RESET_SUCCESS","message":"Password reset success","data":null,"errors":null,"meta":null}`. Old sessions are revoked. Navigate to login; no JWT is returned.

## Protected routes and token handling

Use `Authorization: Bearer <access_token>` for `GET /auth/me`, `POST /auth/logout`, `GET /users/me`, and `PUT /users/me`. Use `Authorization: Bearer <refresh_token>` **only** for `POST /auth/refresh`.

| Method and route | Success | Data |
| --- | --- | --- |
| POST `/auth/refresh` | 200 `TOKEN_REFRESHED` | New `access_token`, `refresh_token`, `token_type: "Bearer"`, `expires_in`, `refresh_expires_in` |
| POST `/auth/logout` | 200 `LOGOUT_SUCCESS` | null |
| GET `/auth/me` | 200 `SUCCESS` | `user` |
| GET `/users/me` | 200 `SUCCESS` | Safe `user` object (`id`, `full_name`, `email`, `avatar_url`, `university`, `major`, `auth_provider`, `created_at`) |
| PUT `/users/me` | 200 `SUCCESS` | Updated safe `user` object (`full_name`, `avatar_url`, `university`, `major` writable) |

Refresh response example: `{"success":true,"code":"TOKEN_REFRESHED","message":"Token refreshed","data":{"access_token":"new-access-jwt","refresh_token":"new-refresh-jwt","token_type":"Bearer","expires_in":900,"refresh_expires_in":604800},"errors":null,"meta":null}`. Save both new tokens atomically; reuse of the previous refresh token revokes the whole session family. Logout revokes that family, including outstanding access/refresh tokens. `/auth/me` response: `{"success":true,"code":"SUCCESS","message":"Success","data":{"user":{"id":"uuid-text","full_name":"Nguyen Van A","email":"student@example.com","avatar_url":null,"university":"PTIT","major":"Information Technology","auth_provider":"EMAIL","created_at":1700000000000}},"errors":null,"meta":null}`. `/users/me` `GET`/`PUT` response returns the safe user object directly in `data`: `{"success":true,"code":"SUCCESS","message":"Request successful","data":{"id":"uuid-text","full_name":"Nguyen Van A","email":"student@example.com","avatar_url":null,"university":"PTIT","major":"Information Technology","auth_provider":"EMAIL","created_at":1700000000000},"errors":null,"meta":null}`. `PUT /users/me` accepts `full_name` (nonblank, 1–255 chars), `avatar_url` (nullable `http`/`https` URL, max 2048 chars), `university` (nullable, max 255 chars), and `major` (nullable, max 255 chars); at least one writable field is required and unknown/read-only fields (`email`, `id`, `auth_provider`, `created_at`) return 422 `VALIDATION_ERROR`. Logout response: `{"success":true,"code":"LOGOUT_SUCCESS","message":"Logout success","data":null,"errors":null,"meta":null}`.

## Errors and limits

| HTTP | Code | Meaning |
| --- | --- | --- |
| 400 | `INVALID_REQUEST` | Malformed or non-JSON object request |
| 422 | `VALIDATION_ERROR` | Missing, invalid or extra field |
| 409 | `EMAIL_ALREADY_EXISTS` | Register or final verification conflict |
| 401 | `INVALID_CREDENTIALS` | Generic login failure |
| 400 | `OTP_INVALID`, `OTP_EXPIRED`, `OTP_ALREADY_USED` | Challenge unusable, expired or consumed |
| 429 | `OTP_ATTEMPTS_EXCEEDED`, `RATE_LIMITED` | OTP attempts exhausted or request limit |
| 400 | `RESET_TOKEN_INVALID` | Reset grant invalid, expired or consumed |
| 401 | `UNAUTHORIZED`, `TOKEN_EXPIRED`, `TOKEN_REVOKED` | JWT missing/invalid, expired or revoked |
| 503 | `EMAIL_SERVICE_UNAVAILABLE`, `DATABASE_UNAVAILABLE`, `SERVICE_UNAVAILABLE` | Mail, database or secret configuration unavailable |
| 500 | `INTERNAL_ERROR` | Sanitized unexpected error |

Error example: `{"success":false,"code":"OTP_INVALID","message":"Otp invalid","data":null,"errors":null,"meta":null}`. Default OTP lifetime 300 seconds; resend cooldown 60 seconds; 5 failed attempts per challenge; 5 OTP requests per email/purpose/hour and 30 per IP/purpose/hour; 20 verifications per email/purpose/hour and 100 per IP/purpose/hour; 10 failed logins per email/15 minutes and 50 per IP/15 minutes. These limits and token durations are server configurable. Registration deliberately reveals existing account email with 409; rate limits mitigate abuse. Recovery uses synchronous SMTP, so response timing can still differ between real and dummy challenges; the public body and status are identical.

## Android screen flow

1. `RegisterActivity`: submit full name, email, password, university and major in the initial registration request; save `challenge_id`, show OTP, verify using only challenge ID and OTP, then open `LoginActivity`.
2. `LoginActivity`: submit credentials, securely save both JWTs, enter the authenticated main screen.
3. `ForgotPasswordActivity`: submit email, show generic accepted result, verify OTP, hold reset token briefly, reset, then return to login.
4. OTP screen: on resend use the new server challenge ID and `resend_after`; never generate or validate OTP locally.
5. Session: send access JWT to protected routes, rotate both tokens together on refresh, clear local session after unrecoverable auth failure or logout. Keep guest state separate. Do not log passwords, OTPs or tokens or save tokens in plaintext preferences.

Legacy `/users` still creates unauthenticated guest records using client `id` and `full_name`. It rejects `email` and `auth_provider` on create and `email` on patch. Listing shows guests only; registered user reads/mutations require that account's access JWT. Guest IDs are client supplied and have no remote ownership guarantee; the Android app must not treat them as authenticated accounts. Google Sign-In and linking are not implemented.

Manual curl example (replace placeholders):

```sh
curl -X POST http://localhost:5000/api/v1/auth/register -H "Content-Type: application/json" -d '{"full_name":"Nguyen Van A","email":"student@example.com","password":"Example123","university":"PTIT","major":"Information Technology"}'
curl -H "Authorization: Bearer ACCESS_JWT" http://localhost:5000/api/v1/auth/me
```
