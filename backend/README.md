# backend-area

AREA application server: Python + FastAPI, managed with [uv](https://docs.astral.sh/uv/).

Stack choices: [spikes/backend/DECISION.md](../spikes/backend/DECISION.md) and [ADR-0001](../docs/adr/0001-use-python-fastapi-backend-stack.md).

## Scripts

```bash
uv sync                  # install dependencies (creates .venv)
uv run fastapi dev       # dev server with auto-reload on http://127.0.0.1:8000
uv run fastapi run       # production server
uv run pytest            # tests
uv run ruff check        # lint
uv run ruff format       # format
uv run mypy app          # type check
```

API docs: `/docs` (Swagger UI), `/redoc` (Redoc), `/openapi.json`.

Add a dependency with `uv add <package>` (`uv add --dev <package>` for dev tools).

Routes are declared with `APIRouter` in `app/routers/` and registered in `app/main.py` with `app.include_router()`.
