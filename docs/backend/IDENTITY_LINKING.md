# How external identities are linked to local users

A user can sign in two ways: with an **email and a password** (a local account), or with
**Google** through OpenID Connect (OIDC). Both lead to the same local user, so a person keeps
one account, with the same workflows, whichever way they sign in. This page describes how a
Google account is linked to a local user, what is stored, and what happens over the account's
life. The decision and its alternatives are in
[ADR-0016](../adr/0016-sign-in-with-google-through-oidc.md).

OIDC only answers **who the user is**. It gives the application no right to act on the user's
Google services: that would be a separate OAuth 2.0 flow, for a connector (see
[Delegated credentials](#delegated-credentials)).

## The data

Two tables. The `users` table is the local account; `user_identities` holds the external
accounts linked to it.

| `users` column | Meaning |
|---|---|
| `id` | The local user. Workflows and everything else point to it. |
| `email` | Unique, lowercase. Used to log in with a password, and to link a Google account the first time. |
| `hashed_password` | Argon2 hash. **Empty (`NULL`) for a user created with Google**: that user can't log in with a password. |
| `is_active` | `false`: the user can't sign in at all, by any method. |

| `user_identities` column | Meaning |
|---|---|
| `user_id` | The local user this external account belongs to. Deleted with the user. |
| `provider` | Which identity provider: `google`. |
| `subject` | The provider's id for the account: the `sub` claim of the ID token. |
| `email` | A copy of the email Google gave when the account was linked, for display and support only. |
| `created_at` | When the account was linked. |

`(provider, subject)` is unique: one Google account is linked to at most one local user. A
local user can have several linked accounts (one per provider later).

### Why `sub` and not the email

Google's ID token describes the user with two values:

- **`sub`**: Google's id for the account, such as `109876543210987654321`. Google never changes
  it and never gives it to another account. Google's documentation says to use it as the
  unique key for the user.
- **`email`**: the user can change it, and the same address can end up on another Google
  account. `email_verified` says whether Google checked that the user owns it.

So a returning Google user is recognized by **`sub`**. The email is only used **once**, the
first time, to find an existing local account to link to, and only if Google verified it.

## Signing in with Google

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as AREA API
    participant G as Google
    B->>A: GET /auth/google/login
    A-->>B: redirect to Google + signed cookie (state, nonce, PKCE verifier)
    B->>G: the user picks their Google account
    G-->>B: redirect to /auth/google/callback?code=…&state=…
    B->>A: GET /auth/google/callback (with the cookie)
    A->>A: state must match the cookie
    A->>G: code + client secret + PKCE verifier
    G-->>A: ID token (sub, email, email_verified, nonce…)
    A->>A: check issuer, audience, expiry, nonce
    A->>A: find or link the local user (rules below)
    A-->>B: session cookie, redirect to the web client
```

The session cookie is the same one a password login sets: the rest of the API does not know,
or care, how the user signed in.

## The linking rules

When the ID token is valid, `_sign_in_google_user()` in `backend/app/modules/auth/router.py`
decides which local user it is:

| Situation | Result |
|---|---|
| The Google account (`google`, `sub`) is **already linked** | Signed in as its local user. This works even if the Google email changed since. |
| Not linked, and Google says the email is **not verified** | **Refused** (`email_not_verified`). The user must log in with their email and password. Nothing is created or linked. |
| Not linked, **verified** email, and a local user **has this email** | The Google account is **linked to that user**, then the user is signed in. Their password keeps working. |
| Not linked, **verified** email, and **no** local user has it | A **new user without a password** is created with that email, the Google account is linked to it, and the user is signed in. |
| The local user is **disabled** (`is_active = false`) | **Refused** (`account_disabled`), whichever case above applies. Nothing is linked. |

Emails are compared in lowercase, like everywhere else in the API.

**Why an unverified email is refused:** anyone can create a Google account showing someone
else's address without proving they own it. Linking on such an email would let them sign in
to that person's AREA account. Refusing costs little: the real owner can still log in with
their password.

When sign-in fails, the browser is sent to `<web client>/login?error=<code>`:

| Code | Meaning |
|---|---|
| `google_cancelled` | The user cancelled on Google's page. |
| `email_not_verified` | See the rules above. |
| `account_disabled` | The local user is disabled. |
| `google_unavailable` | Google sign-in is not configured on the server. |
| `google_failed` | Anything else: wrong or missing `state`, expired or tampered flow cookie, invalid ID token, Google unreachable, or the same account linked by two requests at once. |

## Over the account's life

| Event | What happens |
|---|---|
| First Google sign-in | Linked to the existing user, or a new user is created (see the rules). |
| Later Google sign-ins | Found by `sub`; nothing changes in the database. |
| The user changes their email at Google | Sign-in keeps working (found by `sub`). The copy in `user_identities.email` is **not** updated: it stays the email at linking time. |
| A Google-only user tries to log in with a password | Refused with the usual "Incorrect email or password", in the same time as a wrong password, so it does not reveal that the account exists. |
| A Google-only user tries to register with the same email | Refused (`409 Email already registered`): the account already exists. |
| An admin disables the user | No sign-in at all, by password or by Google. |
| The user (or an admin) deletes the account | The database deletes their `user_identities` rows with it (`ON DELETE CASCADE`). Signing in with the same Google account afterwards creates a new, empty user. |

**Not possible yet:** unlinking a Google account, or setting a password on an account created
with Google. Both would need new routes.

## What is stored, and what is not

- **Stored:** the `sub` and the email copy, in `user_identities`. They are identifiers, not
  secrets: they don't allow anyone to sign in.
- **Not stored:** Google's ID token, and any Google access or refresh token. The ID token is read
  once, during the callback, and thrown away. The application keeps no credential that lets it
  act as the user at Google.
- **The flow cookie** (`google_oidc_flow`) holds the `state`, `nonce` and PKCE verifier of one
  attempt. It is signed with `SECRET_KEY` (so it can't be changed), HttpOnly, sent only to
  `/auth/google/*`, valid 10 minutes, and deleted by the callback. Nothing about the attempt is
  stored in the database.
- **Configuration:** `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` come from the environment
  (`.env`, documented in `.env.example`), never from the repository. With no client id, Google
  sign-in is turned off.

## Security checks

| Check | Protects against |
|---|---|
| `state` must match the signed flow cookie | An attacker making the user's browser finish a sign-in the attacker started (CSRF, login as the attacker). |
| `nonce` must be in the ID token | Replaying an old ID token. |
| PKCE (`code_challenge`, S256) | A stolen authorization code being used by someone else. |
| ID token `iss` is Google, `aud` is our client id, `exp` and `iat` are valid | A token made for another application, or an expired one. |
| Link by verified email only, then by `sub` | Taking over an account with an email the attacker doesn't own. |

The ID token's **signature is not checked**: Google's documentation says a token received
directly from Google's token endpoint over HTTPS, in answer to a request authenticated with the
client secret, can be trusted. This is only true there. An ID token received any other way,
such as from the mobile app, must have its signature checked against Google's keys
(see [ADR-0016](../adr/0016-sign-in-with-google-through-oidc.md)).

Each rule and check has a test in `backend/tests/test_google_auth.py`.

## Delegated credentials

The subject also asks for the lifecycle of **delegated credentials**: the tokens a service
gives AREA so it can act on the user's behalf later (for example, reading their Gmail when a
hook runs). Google sign-in creates **none**: it only uses the ID token to know who the user is.
When a connector needs OAuth 2.0 access to a service, its tokens will be stored separately,
encrypted (SEC-CRYPTO in [ADDITIONAL_FEATURES.md](../ADDITIONAL_FEATURES.md)), and their
lifecycle (getting, refreshing, revoking, deleting with the user) documented here.

## Code

| What | Where |
|---|---|
| Routes and linking rules | `backend/app/modules/auth/router.py` (`google_login`, `google_callback`, `_sign_in_google_user`) |
| Google protocol (redirect, token exchange, ID token checks) | `backend/app/modules/auth/google.py` |
| Queries | `backend/app/modules/auth/repository.py` |
| Table | `backend/app/models/user_identity.py`, migration `d4e8f2a6b1c9` |
| Tests | `backend/tests/test_google_auth.py` |
