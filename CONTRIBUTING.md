# Contributing

Thanks for your interest in contributing to the **AI Traffic Management System**!

## Development setup

### Backend (Python 3.11+)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt -r requirements-dev.txt
```

### Frontend (Node.js 20.19+)

```bash
cd frontend
npm ci
```

## Checks to run before opening a pull request

**Backend:**

```bash
cd backend
ruff check app
ruff format --check app
mypy app
pytest -m "not requires_model"
```

**Frontend:**

```bash
cd frontend
npm run type-check
npm run lint
npm test
npm run build
```

## Pull request guidelines

1. Fork the repository and create a branch from `master` (e.g. `feat/lane-calibration` or `fix/ws-reconnect`).
2. Keep changes focused and add or update tests for behavior changes.
3. Preserve the phase state-machine safety invariant: conflicting green phases must never occur simultaneously.
4. Do not commit `.env` files, API keys, model weights (`*.pt`), SQLite databases, or runtime logs.
5. Open a pull request describing *what* changed, *why*, and how you verified it.

## Reporting issues & security

- For bugs or feature requests, open a GitHub issue with steps to reproduce and your environment details.
- For security vulnerabilities, please follow [`SECURITY.md`](SECURITY.md) instead of opening a public issue.
