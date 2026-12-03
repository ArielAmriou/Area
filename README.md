# Area

## Run with Docker Compose

```bash
cp .env.example .env   # then change the values (set REACT_NATIVE_PACKAGER_HOSTNAME to your LAN IP)
docker compose up -d   # start the stack
docker compose logs -f # follow the logs
docker compose down    # stop it (add -v to also delete the database volume)
```

| Service | URL |
| ------- | --- |
| Backend (FastAPI) | http://localhost:8000 (API docs: http://localhost:8000/docs) |
| Web client (Vite) | http://localhost:5173 |
| Mobile client (Expo / Metro) | exp://<REACT_NATIVE_PACKAGER_HOSTNAME>:8081 (scan the QR code from `docker compose logs mobile` with Expo Go) |
| PostgreSQL | localhost:5432 |
