# Contributing

## Getting started

```bash
git clone https://github.com/<your-username>/security-alert-responder.git
cd security-alert-responder
uv sync --group dev
cp .env.example .env
```

## Development workflow

Run linting and type checking:

```bash
uv run ruff check .
uv run ruff format .
uv run ty check .
```

Run tests:

```bash
uv run pytest
```

## Pull requests

- Keep PRs focused on a single change
- Ensure `ruff check .` and `uv run pytest` pass before opening a PR
- No hardcoded credentials — all secrets via `os.environ`
- Add or update `.env.example` if you introduce new environment variables

## Adding a new alert handler

1. Create `first_responder/modules/handlers/<source>.py`
2. Implement `handle_<source>_alert(args) -> list[Action]`
3. Register it in `handlers/handlers.py`

## Reporting security issues

See [SECURITY.md](SECURITY.md).
