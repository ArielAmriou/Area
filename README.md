# Area

AREA is an automation platform inspired by IFTTT and Zapier. The project has three parts:

| Part | Folder | Stack | Package manager |
| ---- | ------ | ----- | --------------- |
| Application server | [backend/](backend/) | Python + FastAPI | [uv](https://docs.astral.sh/uv/) |
| Web client | [frontend/web-area/](frontend/web-area/) | React + TypeScript + Vite | [Bun](https://bun.sh/) |
| Mobile client | [frontend/mobile-area/](frontend/mobile-area/) | React Native + Expo | [Bun](https://bun.sh/) |
| Database | — | PostgreSQL 17 | — |

The technology choices are explained in [docs/adr/](docs/adr/).

---

## 1. Get the project

```bash
git clone git@github.com:ArielAmriou/Area.git
cd Area
cp .env.example .env
```

Then open `.env` and fill it in:

| Variable | What to put |
| -------- | ----------- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT` | Database credentials. Change at least the password. |
| `BACKEND_PORT`, `WEB_PORT`, `MOBILE_PORT` | Ports of the backend (default `8000`), the web client (`5173`) and the Expo dev server (`8081`). Change one if it is already taken on your machine. |
| `CORS_ORIGINS` | Browser origins allowed to call the backend, comma-separated (default `https://localhost,http://localhost:8081`: the web client through the HTTPS proxy, and Expo web). If you change `SITE_ADDRESS` or `MOBILE_PORT`, update it too. The native mobile app is not a browser and does not need to be listed. |
| `SITE_ADDRESS`, `API_HTTPS_PORT`, `PROXY_HTTP_PORT`, `PROXY_HTTPS_PORT` | HTTPS proxy ([ADR-0013](docs/adr/0013-use-caddy-reverse-proxy-for-https.md)): the host name served over HTTPS (default `localhost`, with a local certificate; a public domain name gets a Let's Encrypt certificate), the HTTPS port of the API (default `8443`) and the host ports of the web client (default `80` for HTTP, redirected to HTTPS, and `443`). Change a port if it is already taken on your machine. |
| `FORWARDED_ALLOW_IPS` | Proxies whose `X-Forwarded-*` headers the backend trusts (default `*`). |
| `REACT_NATIVE_PACKAGER_HOSTNAME` | The LAN IP of your computer, so your phone can reach the mobile dev server. Find it with `ip -4 route get 1.1.1.1 \| grep -oP 'src \K[\d.]+'` (Linux) or `ipconfig getifaddr en0` (macOS). |
| `EXPO_TOKEN` (optional) | Only if you are signed in to the Expo Go app on your phone: create a token on [expo.dev](https://expo.dev) > Account settings > Access tokens, and uncomment the line. |

`.env` is ignored by Git: never commit it.

---

## 2. Run everything with Docker (recommended)

**Requirements:** [Docker](https://docs.docker.com/get-started/get-docker/) with Docker Compose. Nothing else: each container installs its own dependencies.

```bash
docker compose up -d
```

The first start takes a few minutes (images download and dependency install). Then (default ports, change them in `.env`):

| Service | Container | URL |
| ------- | --------- | --- |
| Web client | `web-area` (through `proxy-area`) | https://localhost |
| Backend | `backend-area` (through `proxy-area`) | https://localhost:8443 (API docs: https://localhost:8443/docs). Plain HTTP for the mobile app: http://localhost:8000 |
| Mobile client (Expo dev server) | `mobile-area` | `exp://<REACT_NATIVE_PACKAGER_HOSTNAME>:8081` |
| Database | `postgres-area` | `localhost:5432` |

**Trust the local HTTPS certificate (once):** the proxy signs `localhost` with its own CA. Until your browser trusts it, it shows a security warning. Copy the root certificate out of the container:

```bash
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt ~/caddy-local-root.crt
```

Then import `~/caddy-local-root.crt` as a certificate authority: Chrome > Settings > Privacy and security > Security > Manage certificates > Authorities; Firefox > Settings > Privacy & Security > Certificates > View Certificates > Authorities. On Linux, for curl and the system: `sudo cp ~/caddy-local-root.crt /usr/local/share/ca-certificates/ && sudo update-ca-certificates`. If you delete the `caddy_data` volume, the CA changes: do this again.

**Open the mobile app:** install [Expo Go](https://expo.dev/go) on your phone, connect it to the same Wi-Fi as your computer, run `docker compose logs mobile` and scan the QR code.

The source code is mounted in the containers: saving a file reloads the backend, the web client and the mobile app automatically.

### Useful commands

```bash
docker compose ps                  # list the containers and their state
docker compose logs -f             # follow the logs of every service
docker compose logs -f backend     # follow the logs of one service
docker compose restart backend     # restart one service
docker compose stop                # stop everything (keeps the containers)
docker compose down                # stop and remove the containers
docker compose down -v             # same, and also delete the database data
```

---

## 3. Development

### 3.1 Run only some containers

Service names: `db`, `backend`, `web`, `mobile`.

```bash
docker compose up -d backend           # backend (and the database it depends on)
docker compose up -d --no-deps web     # only the web client, without its dependencies
docker compose up -d db                # only the database
docker compose stop mobile             # stop one service, leave the others running
```

`depends_on` starts the services a service needs: `backend` starts `db`, and `web` and `mobile` start `backend` (and so `db`). Add `--no-deps` to start a service alone.

After changing `.env`, recreate the service so it reads the new values: `docker compose up -d <service>`.

After adding a dependency (`uv add`, `bun add`, `bunx expo install`), restart the container: it reinstalls the dependencies on every start. `docker compose restart <service>`.

### 3.2 Run a service without Docker

Each service can also run directly on your computer with its own package manager. Stop its container first, otherwise the port is already taken: `docker compose stop <service>`.

#### Backend (uv)

**Requirements:** [uv](https://docs.astral.sh/uv/getting-started/installation/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`). uv downloads the right Python version (3.14) by itself.

```bash
cd backend
uv sync                 # create .venv and install the dependencies
uv run fastapi dev      # http://127.0.0.1:8000, reloads on save
```

Need the database? Start only that container: `docker compose up -d db` (reachable on `localhost:5432`).

#### Web client (Bun)

**Requirements:** [Bun](https://bun.sh/docs/installation) (`curl -fsSL https://bun.sh/install | bash`).

```bash
cd frontend/web-area
bun install             # install the dependencies
bun run dev             # http://localhost:5173, reloads on save
```

#### Mobile client (Bun + Expo)

**Requirements:** [Bun](https://bun.sh/docs/installation), and [Expo Go](https://expo.dev/go) on your phone, on the same Wi-Fi as your computer.

```bash
cd frontend/mobile-area
bun install             # install the dependencies
bun run start           # starts the Expo dev server and shows a QR code
```

Scan the QR code with Expo Go (Android) or the Camera app (iOS). Outside Docker, Expo finds your LAN IP by itself. If you are signed in to Expo Go, sign in to the CLI with the same account once: `bunx expo login`.

### 3.3 Lint, tests and other commands

Each part has its own README with all its commands (lint, format, type check, tests, build):

- [backend/README.md](backend/README.md)
- [frontend/web-area/README.md](frontend/web-area/README.md)
- [frontend/mobile-area/README.md](frontend/mobile-area/README.md)

---

## Troubleshooting

| Problem | Fix |
| ------- | --- |
| `port is already allocated` / `address already in use` | Something already uses the port (often the same service run both in Docker and locally). Stop one of them: `docker compose stop <service>`. |
| Expo Go: *"You're signed in to Expo Go as …, but not signed in to Expo CLI"* | Set `EXPO_TOKEN` in `.env` and run `docker compose up -d mobile` (Docker), or run `bunx expo login` (local). Or sign out of Expo Go. |
| The phone cannot reach the mobile dev server | Phone and computer must be on the same Wi-Fi, and `REACT_NATIVE_PACKAGER_HOSTNAME` in `.env` must be your computer's current LAN IP. |
| A new dependency is missing in a container | `docker compose restart <service>` (dependencies are installed on every start). |
