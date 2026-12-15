# ADR-0013: Use a Caddy reverse proxy container for HTTPS

- **Status:** Proposed
- **Date:** 2026-12-13
- **Deciders:** Juliette Sistovaris Denoix de Saint Marc
- **Scope:** infrastructure

## Context and problem

The web client logs in with an HttpOnly cookie marked `Secure`, `SameSite=Lax`. Browsers send it on plain `http://localhost`, but not over plain HTTP on any other host (a LAN IP, a domain). Also, `SameSite` takes the scheme into account: a page on `http://` calling an API on `https://` is cross-site, and the cookie is not sent. So the web client and the API must use HTTPS together, beyond `localhost`.

Without HTTPS, the app works only on the developer's own machine. Docker Compose (from the subject) starts four servers: Uvicorn (API, 8000), the Vite dev server (web, 5173), Metro (Expo, 8081) and PostgreSQL (5432). We want HTTPS on localhost now, and on a real domain later, without rewriting the setup.

## Decision drivers

- The API and the web client on HTTPS together, with the same certificate setup (3)
- Switching from localhost to a domain without code changes (3)
- No change to how the backend and the web client are started (2)
- Few moving parts and little configuration for the team (2)

## Considered options

### Option 1: Caddy reverse proxy container

- **Pros:** one container handles TLS for every service; the app servers stay plain HTTP inside the Docker network. Automatic HTTPS: a local CA for `localhost`, Let's Encrypt for a public domain, with renewal. HTTP to HTTPS redirect and WebSockets (Vite HMR) work with no extra configuration. A Caddyfile of a few lines.
- **Cons:** a new Docker image. The local CA must be trusted by each developer's browser.

### Option 2: nginx reverse proxy container

- **Pros:** the most widely used proxy; well documented.
- **Cons:** no certificate management: certificates must be made (mkcert) and renewed (certbot) by other tools. Longer configuration (WebSocket upgrade headers, redirects).

### Option 3: Traefik reverse proxy container

- **Pros:** automatic Let's Encrypt; configured through Docker labels.
- **Cons:** more concepts (entrypoints, routers, services, middlewares) for two routes; local certificates need another tool.

### Option 4: TLS inside each server (Uvicorn `--ssl-*`, Vite `server.https`)

- **Pros:** no extra container.
- **Cons:** certificates configured twice; `fastapi dev` has no TLS options, so the backend command changes to `uvicorn`; Metro over HTTPS is not supported simply; certificates made and renewed by hand.

### Option 5: Do nothing

- **Pros:** no work; `http://localhost` already accepts the `Secure` cookie.
- **Cons:** the web client cannot be used from another host, and nothing is ready for a deployment.

## Decision

We choose **option 1: a Caddy reverse proxy** (`caddy:2-alpine`, service `proxy` in `docker-compose.yml`, configuration in `proxy/Caddyfile`), because it gives HTTPS to the API and the web client in one place, and moves from a local certificate to Let's Encrypt by changing one variable.

- `https://<SITE_ADDRESS>` (port 443) → `web:5173`; `https://<SITE_ADDRESS>:<API_HTTPS_PORT>` (default 8443) → `backend:8000`. HTTP on port 80 redirects to HTTPS.
- `SITE_ADDRESS` defaults to `localhost`: Caddy signs the certificate with its local CA. With a public domain name, it gets a Let's Encrypt certificate.
- The web container no longer publishes port 5173: the web client is only served over HTTPS. `VITE_API_URL` and the default `CORS_ORIGINS` point to the HTTPS addresses.
- The backend trusts the proxy's `X-Forwarded-*` headers through Uvicorn's `FORWARDED_ALLOW_IPS` variable (`fastapi dev` enables proxy headers by default), so it sees the `https` scheme in redirects and generated URLs.
- Certificates and the local CA are kept in the `caddy_data` volume.

## Consequences

### Positive

- The web client and the API share the same scheme and site, so the `Secure`, `SameSite=Lax` auth cookie works.
- The backend and web start commands are unchanged; TLS is configured in one file.
- Going to a domain is a configuration change (`SITE_ADDRESS`), not a code change.

### Negative

- A new container and image to keep updated.
- Each developer must trust Caddy's local root certificate once (see the README), or accept a browser warning. Deleting the `caddy_data` volume creates a new CA, which must be trusted again.
- Ports 80, 443 and 8443 must be free on the host.
- The mobile app still calls the API over plain HTTP (`http://<LAN IP>:8000`): Android apps such as Expo Go do not trust user-installed CAs, so the local certificate cannot be used from the phone. The backend port stays published for it, and cleartext traffic stays needed in development ([ADR-0006](0006-use-react-native-expo-mobile-client-stack.md)). HTTPS on mobile needs a public domain with a Let's Encrypt certificate.
- `FORWARDED_ALLOW_IPS=*` trusts forwarded headers from any client, because the proxy has no fixed IP and port 8000 stays published. A client on the LAN can fake its IP and scheme as seen by the API. Before a deployment: stop publishing port 8000 and set `FORWARDED_ALLOW_IPS` to the proxy's address.
- With a domain name, the Vite dev server rejects the new `Host` (`server.allowedHosts`); a deployment should serve a production build of the web client instead of the dev server.

### Neutral

- PostgreSQL is not behind the proxy: it is only used inside the Docker network.
- Running the backend and the web client outside Docker (`uv run fastapi dev`, `bun run dev`) still uses plain `http://localhost`, which keeps working.

## Links

- Evidence: [Caddy automatic HTTPS](https://caddyserver.com/docs/automatic-https), [Caddy `reverse_proxy`](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy), [Caddy Docker image](https://hub.docker.com/_/caddy), [Uvicorn settings (`forwarded_allow_ips`)](https://www.uvicorn.org/settings/#http)
- Related: [ADR-0001](0001-use-python-fastapi-backend-stack.md), [ADR-0003](0003-use-react-vite-web-client-stack.md), [ADR-0006](0006-use-react-native-expo-mobile-client-stack.md)
