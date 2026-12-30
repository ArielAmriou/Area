# ADR-0016: Sign in with Google through OpenID Connect, next to email and password

- **Status:** Proposed
- **Date:** 2026-12-26
- **Deciders:** Juliette Sistovaris Denoix de Saint Marc
- **Scope:** backend, persistence

## Context and problem

The subject requires two ways to sign in: a local account (email and password) and an external identity provider through OpenID Connect (OIDC). It also requires the way external identities are linked to local users to be documented (issue #17).

Local accounts already exist (`/auth/register`, `/auth/login`, an HttpOnly cookie for the web client, a Bearer token for the mobile app). The web login page already shows a "Continue with Google" button that does nothing yet. We must decide which provider, how the sign-in flow is protected, which library does it, and what happens when a Google account and a local account have the same email.

## Decision drivers

- Meets the subject: OIDC sign-in, and local accounts keep working (3)
- Nobody can take over another person's account through the linking rule (3)
- No new dependency if the existing ones are enough (2)
- Follows the provider's official documentation (2)
- Easy to add a second provider later (1)

## Considered options

### Provider

- **Google:** most users have an account, full OIDC support (discovery document, ID token, PKCE), free, the button already exists. Chosen.
- **GitHub:** OAuth 2.0 only, no OIDC ID token for user sign-in, so it does not meet the requirement.
- **Microsoft, Apple:** OIDC, but more setup (Azure tenant, paid Apple developer account) for no gain here.

### Library

#### Option 1: Authlib with Starlette's `SessionMiddleware`

- **Pros:** listed in our planned stack; handles discovery, state, nonce, PKCE and ID token checks.
- **Cons:** two new dependencies (Authlib, and itsdangerous for `SessionMiddleware`), plus `cryptography` to check signatures. The session middleware adds a server-side session cookie to every response, which we do not need anywhere else.

#### Option 2: Our own code on httpx and PyJWT, flow kept in a signed cookie

- **Pros:** no new dependency (httpx is already used by the connectors, PyJWT signs our access tokens). About 150 lines, all of them readable and tested.
- **Cons:** we maintain the security checks ourselves. They are few and listed in Google's docs, and every one has a test.

#### Option 3: Do nothing

- **Cons:** the subject requirement is not met.

### Linking a Google account to a local user

The ID token says who the user is with two claims: `sub`, Google's id for the account, which never changes and is never given to anyone else; and `email`, which the user can change, with `email_verified` saying whether Google checked it.

- **A. Link by email only:** if the email can change or is not verified, an attacker could create a Google account with someone else's email and sign in as them. Rejected.
- **B. Never link, always create a new user:** someone with a local account who clicks "Continue with Google" gets a second, empty account with the same email, which the `users.email` unique constraint refuses anyway. Rejected.
- **C. Identify by `sub`, link by email only when Google verified it.** Chosen.

## Decision

We choose **Google, with our own code on httpx and PyJWT (option 2) and linking rule C**, because it meets the requirement without new dependencies, follows Google's documentation step by step, and never links an account on an email nobody checked.

**Flow** (OIDC authorization code flow, endpoints from Google's discovery document):

1. `GET /auth/google/login` creates a random `state`, `nonce` and PKCE `code_verifier`, keeps them in a cookie signed with `SECRET_KEY` (`google_oidc_flow`: HttpOnly, `SameSite=Lax`, path `/auth/google`, valid 10 minutes), and redirects the browser to Google.
2. Google sends the browser back to `GET /auth/google/callback?code=…&state=…`. The `state` must match the cookie: this proves the answer belongs to an attempt started by this browser (CSRF protection).
3. The server sends the `code`, its client secret and the `code_verifier` to Google's token endpoint over HTTPS and gets an ID token.
4. The ID token's `iss`, `aud` (our client id), `exp`, `iat` and `nonce` are checked. Its signature is not checked: Google's documentation says a token received this way, directly from Google over HTTPS with the client secret, can be trusted (OIDC Core 3.1.3.7 allows it too). This is the reason `cryptography` is not needed. An ID token received any other way, such as from the mobile app, must have its signature checked.
5. The user is signed in with the same access token cookie as a password login, and the browser goes to the web client. On failure it goes to `/login?error=<code>`.

**Linking rule:**

| Case | Result |
| ---- | ------ |
| The Google account (`provider`, `sub`) is already linked | Sign in as its user, even if its Google email changed. |
| Not linked, Google email not verified | Refused (`email_not_verified`). The user must log in with email and password. |
| Not linked, verified email of an existing local user | Linked to that user, then signed in. |
| Not linked, verified email of no user | New user without a password, linked, then signed in. |
| The user is disabled | Refused (`account_disabled`). |

**Data:**

- New table `user_identities`: `user_id` (deleted with the user), `provider`, `subject` (unique together), and a copy of `email` for support.
- `users.hashed_password` becomes nullable: a user created with Google has no password. A password login on such an account gets the same "Incorrect email or password" answer as a wrong password.
- The client id and secret come from `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. With no client id, the feature is off and the routes answer `google_unavailable`.

Only the ID token is used: no Google access or refresh token is stored. Acting on a user's Google services later (OAuth 2.0 for a connector) is a separate flow, with its own consent and stored credentials, as the subject distinguishes.

## Consequences

### Positive

- Both sign-in methods work, and one user can use both once linked.
- An account can't be taken over through an unverified email, and a changed Google email does not break sign-in.
- No new dependency; the flow is covered by tests (`tests/test_google_auth.py`).
- Another provider only needs its own endpoints and a new `provider` value.

### Negative

- We maintain the security checks of the flow ourselves instead of relying on a library.
- The ID token signature is not checked, which is safe only because the token comes from Google's token endpoint. Reusing `read_id_token` for a token from elsewhere would be a security hole: its docstring says so.
- A user created with Google can't log in with a password, and there is no "set a password" or "unlink Google" feature yet.
- Each developer must create their own Google OAuth client to try the feature locally.
- The mobile app is not covered yet: it needs `expo-auth-session` and a route that checks the ID token signature (with `cryptography`, or Google's tokeninfo endpoint).

### Neutral

- The `state`, `nonce` and verifier live in a signed cookie, not in the database: nothing to clean up, but a captured cookie stays valid for its 10 minutes. Google's authorization code can only be used once, which limits replays.
- Downgrading the migration fails while a user has no password.

## Links

- Google: [OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect), [discovery document](https://accounts.google.com/.well-known/openid-configuration)
- [OpenID Connect Core 1.0, 3.1.3.7 (ID token validation)](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation), [RFC 7636 (PKCE)](https://www.rfc-editor.org/rfc/rfc7636)
- Documentation: [How external identities are linked to local users](../backend/IDENTITY_LINKING.md)
- Code: `backend/app/modules/auth/google.py`, `router.py`, `repository.py`, `backend/app/models/user_identity.py`
- Related: [ADR-0001](0001-use-python-fastapi-backend-stack.md), [ADR-0002](0002-use-postgresql-persistence-stack.md), [ADR-0013](0013-use-caddy-reverse-proxy-for-https.md)
