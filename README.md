# Area

## Run with Docker Compose

```bash
cp .env.example .env   # then change the values
docker compose up -d   # start the stack
docker compose logs -f # follow the logs
docker compose down    # stop it (add -v to also delete the database volume)
```

| Service | URL |
| ------- | --- |
| Backend (FastAPI) | http://localhost:8000 (API docs: http://localhost:8000/docs) |
| Web client (Vite) | http://localhost:5173 |
| PostgreSQL | localhost:5432 |
