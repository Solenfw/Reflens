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
cp server/.env.example server/.env   # then fill in the values (e.g. SECRET_KEY)

make install   # install server and client dependencies
make db        # start a local Postgres (pgvector) in Docker
make migrate   # apply database migrations
make dev       # run the API and the web app together
```

- API: http://localhost:8000/docs
- Web app: http://localhost:3000

Run `make server` or `make client` to start just one of them, or `make up` to run the API stack
(database, migrations and API) in Docker. `make help` lists every command.

See [server/README.md](server/README.md) for tests, migrations and deployment.
