# Backend Architecture Rules

Authoritative rules for `mtns-academy-backend/`. Where this file and a skill or
code comment disagree, this file wins — but where this file and the **code**
disagree, check `app/modules/session/` or `app/modules/counseling/` first: they
are the newest modules and follow every current convention.

Project-wide records live in `../.project-doc/`. Read
`../.project-doc/docs/PROJECT_KNOWLEDGE.md` before your first change.

---

## Stack

| Concern | Tool |
|---|---|
| Language | Python 3.14+, `uv` |
| Framework | FastAPI (async) + Pydantic v2 |
| ORM | SQLAlchemy 2.0 (async) + PostgreSQL 18 |
| Cache / blacklist / rate limit | Redis |
| Passwords | Argon2id (`passlib[argon2]`) |
| Tokens | PyJWT, HS256 |
| Migrations | Alembic (async), hand-written |
| Events | `InMemoryEventBus` (`app/core/event_bus.py`) |
| Quality | ruff + mypy + pytest + pre-commit |

## Architecture

**Modular Monolith + Clean Architecture + DDD + CQRS**, sliced vertically.

Dependency rule: `api/ → use_cases/ → domain/`. `domain/` imports no framework.
`infrastructure/` implements interfaces declared in `domain/`.

```
app/modules/<name>/
├── api/            dependencies.py, router.py, schemas.py
├── cqrs/           command.py, query.py, result.py     (frozen dataclasses)
├── domain/         entities.py, interfaces.py, exceptions.py, events.py
├── infrastructure/persistence/  models.py, mapper.py, repository.py
├── use_cases/      one file per use case
└── tests/          conftest.py with an in-memory fake, one file per use case
```

## Non-negotiables

1. **Dual identity.** `id` (`SERIAL`/`BIGSERIAL`) is the internal primary key and
   the target of every foreign key. A separate `uuid` (UUIDv7,
   `uuid_generate_v7()`) is the only identifier that leaves the persistence
   layer. Never expose `id`.
2. **Repositories never commit.** `get_db()` commits on successful request exit.
   `create` = `add` → `flush` → `refresh`; `update` = `merge` → `flush` →
   `refresh`. The single documented exception is
   `SQLAlchemySessionRepository.revoke_immediately`, whose caller raises
   immediately afterwards.
3. **List methods return `tuple[list[Entity], int]`.** The use case assembles the
   `Page`.
4. **Domain exceptions subclass bare `Exception`**; the router maps them through
   a module-level `DOMAIN_TO_APP` dict. `auth` and `rbac` instead use a base
   class plus an exception map, because they have app-level handlers.
5. **Authorization context travels in the Command** (`current_user_id`,
   `is_superuser`), so ownership checks live in the use case, not the router.
6. **Every response is a `SuccessEnvelope`** with camelCase `statusCode` (JSEND).
7. **Read use cases take no `event_bus`.** The CQRS split is enforced.
8. **Migrations are hand-written**, numbered `NNNN_snake_case.py` with
   `revision = "00NN"` chained to the previous.

## When adding a module

| File | Change | Why |
|---|---|---|
| `app/main.py` | import router + `include_router` | otherwise unreachable |
| `app/core/seed.py` | permission tuples, role grants | `require_permission` fails without them |
| `alembic/versions/00NN_*.py` | hand-written migration | |
| `alembic/env.py` | **import the model** | a missing import makes autogenerate emit `DROP TABLE` |
| model `__table_args__` | **declare every index** | undeclared indexes make autogenerate emit `drop_index` |
| `mypy.ini` | `api.*`, `persistence.mapper`, `tests.*` sections | |

`pyproject.toml` needs nothing — `testpaths` is `["app"]`.

`ruff.toml` needs nothing either. It used to need four `B008` per-file-ignores
per module; that list passed sixty entries and was replaced by
`[lint.flake8-bugbear] extend-immutable-calls`, which allows `Depends()`,
`Query()`, `PaginationParams()` and `require_permission()` in defaults
everywhere.

## Quality gate

```bash
uv run ruff check app/ && uv run ruff format --check app/
uv run mypy app/
uv run pytest -q
```

All three must pass. `app/core/tests/test_route_guards.py` additionally asserts
that no route is reachable without authentication unless explicitly allowlisted —
a failure there is a security incident, not a test to update.

## After changing routes

```bash
uv run python scripts/gen_api_collection.py
```

`api-collection.json` is generated from `app.openapi()`. Never hand-edit it.

## Traps

Fully described in `../.project-doc/docs/PROJECT_KNOWLEDGE.md`. In short:

- Guards must **fail open** on a cache outage and **fail closed** on revocation.
  Redis absence installs `NullCache`, whose `exists()` always returns `False`.
- The credential cache must carry `user.id`, or login works once per 5-minute window.
- On any revoke path, `delete(session:valid)` **before** `set(session:revoked)`.
- Two browser tabs can legitimately present the same refresh token; that is what
  `REFRESH_REPLAY_GRACE_SECONDS` is for.
- Anything that **mutates then raises** needs an end-to-end test against a real
  database — in-memory fakes have no transaction and cannot see the rollback.
