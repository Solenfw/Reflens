# Reflens

A reference lookup system with LLM integration. The repository holds two apps:

- `server/`: the REST API (auth, data storage and vector search).
- `client/`: the web interface, with a rich-text editor.

## Tech stack

| Layer    | Technology                                                                  |
| -------- | --------------------------------------------------------------------------- |
| Backend  | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, Pydantic             |
| Database | PostgreSQL with pgvector                                                    |
| Frontend | Nuxt 4, Vue 3, TypeScript, Nuxt UI, Tailwind CSS 4, Tiptap                  |
| Tooling  | uv, ruff, pyright, pytest, ESLint, Docker                                   |

### Requirements

- [uv](https://docs.astral.sh/uv/) (installs Python 3.12 for you)
- Node.js 20+ and npm
- Docker (OrbStack or Docker Desktop)

## Installation

```bash
git clone <repo-url> reflens && cd reflens
```

**Server** (http://localhost:8000/docs)

```bash
cd server
cp .env.example .env   # then fill in the values (e.g. SECRET_KEY)
make install           # create .venv and install dependencies
make db                # start a local Postgres (pgvector) in Docker
make migrate           # apply database migrations
make dev               # run the API with auto-reload
```

Or run the whole stack (database, migrations and API) in Docker with `make up`.

**Client** (http://localhost:3000)

```bash
cd client
npm install
npm run dev
```

See [server/README.md](server/README.md) for tests, migrations and deployment.
