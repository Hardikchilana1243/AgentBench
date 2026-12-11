# AgentBench AI

An AI agent benchmarking and reinforcement learning
environment platform for evaluating AI agents in
simulated enterprise environments.

## Objectives

- Evaluate AI agent performance
- Build realistic enterprise environments
- Automate task evaluation and reward calculation
- Generate synthetic datasets
- Compare rule-based and LLM-based agents

## Tech Stack

- Python and FastAPI
- Next.js and TypeScript
- PostgreSQL
- Gymnasium
- Docker
- GitHub Actions

## Development Status

Currently under active development. Implemented foundations:

- **Database Foundation:** PostgreSQL 17, SQLAlchemy 2.x `Environment` and `EnvironmentVersion` models, Alembic migrations, and database tests.
- **Backend API & CORS:** FastAPI `GET /api/health` endpoint and configurable `CORS_ALLOWED_ORIGINS`.
- **Frontend Foundation:** Next.js App Router shell, TypeScript strict mode, Tailwind CSS v4, light/dark themes, route foundations, typed API client, and live `GET /api/health` connectivity status.
- **Core Environment Engine:** Domain-independent `BaseEnvironment`, strict Pydantic action validation, deep-copy state isolation, seeded determinism (`np.random.default_rng`), Gymnasium adapter (`BaseGymAdapter`), and `InventoryCounterEnvironment` demonstration environment.

## Backend & Database Setup

### 1. Configure Root Environment Variables

Copy the root `.env.example` to `.env` and set your local PostgreSQL credentials:

```bash
cp .env.example .env
```

Optional backend CORS overrides in `.env` (defaults to `http://localhost:3000,http://127.0.0.1:3000`):

```dotenv
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### 2. Start PostgreSQL

Start the local PostgreSQL 17 service bound to `127.0.0.1:5432`:

```bash
docker compose up -d db
docker compose ps
```

### 3. Install Backend Dependencies

```bash
cd backend
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Run Database Migrations

Run Alembic commands from the `backend/` directory:

```bash
# Check current revision
alembic current

# Apply all pending migrations
alembic upgrade head

# Verify models match the live database schema
alembic check

# Optional: inspect SQL without connecting (offline mode)
alembic upgrade head --sql
```

### 5. Start Backend Server & Run Backend Tests

```bash
# Start FastAPI server
uvicorn app.main:app --reload

# Verify health endpoint (in another terminal)
curl http://127.0.0.1:8000/api/health

# Run all backend tests (environment engine tests + DB/health tests)
pytest -v

# Run only in-memory environment engine tests (no PostgreSQL or network required)
pytest tests/environments -v
```

## Frontend Setup & Development

### 1. Configure Frontend Environment Variables

```bash
cd frontend
cp .env.example .env.local
```

Default `frontend/.env.local` setting:

```dotenv
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

### 2. Install Frontend Dependencies

Requires Node.js 22 LTS and npm:

```bash
cd frontend
npm install
```

### 3. Run Frontend Development Server

```bash
cd frontend
npm run dev
```

Open `http://127.0.0.1:3000` (or `http://localhost:3000`) while the FastAPI backend is running on port `8000`.

### 4. Frontend Verification Commands

```bash
cd frontend
npm run typecheck   # TypeScript strict checking (tsc --noEmit)
npm run lint        # ESLint
npm test            # Vitest + React Testing Library unit/integration tests
npm run build       # Next.js production build
```

## Architecture Documentation

- Database design and planned 10-table schema: [docs/database-design.md](docs/database-design.md)
- Frontend architecture and API integration: [docs/frontend-architecture.md](docs/frontend-architecture.md)
- Core environment engine and Gymnasium adapter: [docs/environment-engine.md](docs/environment-engine.md)

