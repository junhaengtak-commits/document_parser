# Repository Guidelines

## Project Structure & Module Organization
- `backend/app/` contains the FastAPI application, with modular services under `services/`, API routers in `api/routes/`, and configuration in `config/settings.py`.
- `backend/tests/` and `backend/test_new_structure.py` hold backend regression and structure checks; `archive/` keeps legacy code for reference.
- `frontend/src/` is the Next.js app source, while `frontend/public/` stores static assets; generated artifacts live in `.next/` and should not be committed.
- Shared documentation sits in `docs/`, automation helpers in `scripts/`, and service configuration in `document-parse.service`.

## Build, Test, and Development Commands
- Backend (Python 3.10+ recommended): `python -m venv venv && source venv/bin/activate` to set up, `pip install -r backend/requirements.txt` for runtime deps, and `pip install -e backend[dev]` for tooling.
- Run the API locally with `python backend/run.py` or `uvicorn app.main:app --reload --app-dir backend/app`.
- Frontend: from `frontend/`, use `npm install`, `npm run dev` for hot reload, `npm run build` for production bundles, and `npm run start` to serve the build.

## Coding Style & Naming Conventions
- Python code follows `black` (88 columns) and `isort`'s Black profile; keep modules snake_case and classes in PascalCase.
- Type checks use `mypy` strict mode; annotate new functions and prefer dependency injection via constructors or FastAPI routers.
- Frontend uses ESLint with Next.js defaults plus Tailwind CSS; keep React components in PascalCase files under feature folders.

## Testing Guidelines
- Execute backend suites with `pytest` from `backend/`, which enforces coverage (`--cov=app --cov-report=term-missing`) and strict marker usage. Name tests `test_<feature>.py` and fixture classes `Test<Feature>`.
- Add focused unit or integration tests near affected modules; update sample data or mocks under `backend/tests/` if inputs change.
- Frontend linting (`npm run lint`) is the minimal gate; add Playwright or React Testing Library checks if UI logic grows.

## Commit & Pull Request Guidelines
- Prefer concise, imperative commit subjects (e.g., `Add OCR fallback parser`); include scoped bodies when context is not obvious.
- Group backend and frontend changes into separate commits when practical, keeping generated files out of commits.
- Pull requests should describe intent, outline validation steps (tests run, relevant screenshots), and link to planning artifacts or issues when available.

## Configuration & Environment Notes
- Duplicate `env.example` into `.env` at both repository root and `backend/` when secrets differ; never commit credentials.
- Document service restarts via `install-service.sh`; update `document-parse.service` if ports or entrypoints change.
- For local vector stores in `backend/data/chroma_db/`, avoid committing large artifacts—update docs instead of storing binaries.
