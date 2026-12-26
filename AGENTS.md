# Working in GeoDE

GeoDE combines a Python GNSS processing library and CLI with a Django API and
React application. Develop on this fork's `dev` branch; `main` mirrors upstream.
Review upstream changes selectively, including scientific defaults, before
integrating them. This fork develops and deploys from source without PyPI
publication or release automation.

For approved application upgrades, finish the rollout on Gauss after verifying
the changes and pushing to `dev`. Follow the operations guide, take a matching
database and media backup, and keep the previous images available for rollback.
Verify the live API and images and record the deployed commit. Respect any
explicit request to limit work to discussion, review or development only.

Delegate independent work to subagents when it improves speed or quality.

## Orientation

- `geode/`: processing, archive/database access, ETM fitting, and Celery processing jobs.
- `com/`: command-line entry points; `geode/tests/`: processing and API tests.
- `web/backend/`: Django models, API, management commands, and migrations.
- `web/frontend/`: React/TypeScript application.
- `docs/`: canonical setup, usage, reference, and development guides, built by
  MkDocs. Start with [development](docs/development/contributing.md) and the
  [upstream integration record](UPSTREAM.md).

Processing uses the serial runner or the Celery compute queue. See
[CLI setup](docs/installation/cli-tools.md) for worker setup and recovery.

## Environments and verification

Use `mise install` for the project-pinned Pixi and `pixi install --locked`.
Use `pixi install --locked --all` for all environments. Environments live in `.pixi/envs/`;
use the existing tasks instead of creating another virtual environment.
`pixi.toml` and `pixi.lock` govern Python installation; frontend tasks use `npm ci`
with `web/frontend/package-lock.json`.

Run checks relevant to the change; the development guide describes the full CI
surface and existing informational checks:

| Change | Check |
| --- | --- |
| Processing or CLI code | `pixi run --locked check` |
| API, schema, bootstrap, or backend management | `pixi run --locked -e web test:api` |
| Optional report exports | `pixi run --locked -e reports test geode/tests/test_reports.py` |
| Documentation | `pixi run --locked -e docs docs:build --strict` |
| Frontend | `pixi run --locked -e frontend frontend:build` |

`check` runs Ruff lint, formatting checks, and pytest. Typechecking is currently
informational and separate (`pixi run --locked typecheck`). Hooks check source;
they do not format or fix it automatically.

The API and PostgreSQL tests create temporary local clusters and do not use the
configured application database. Run them as an unprivileged user. Pixi test
tasks install the isolated `postgres` tools environment. `db:migrate`,
`db:check`, and `doctor` instead use the
configured database; they are not substitutes for isolated tests. Real GNSS
processing and deployment validation require external tools and infrastructure;
state when these were not exercised.

## Data and schema boundaries

- Keep the processing schema and web models compatible: preserve SQL-owned
  primary keys, station identity, and public API IDs. Add model changes and
  migrations together. `geode/sql/bootstrap_v1/` is immutable; later processing
  SQL belongs in a new versioned migration, shared with CLI startup as needed.
- Preserve antenna/radome identities and height conversions. See the
  [catalog contract](docs/usage/antenna-catalog.md) before changing metadata.
- Archive files, field observations, station histories, and numerical defaults
  are scientific inputs. Use fixtures for development and make intended changes
  to those inputs explicit; do not repair them as a side effect of code cleanup.
- Keep credentials in local `.env` and processing paths in `gnss_data.cfg`.
  Use the [operations guide](docs/development/operations.md) for database/media
  backups and migrations of an existing installation.

Update the relevant manual page with each change to user or operator behavior.
Keep historical upstream decisions in `UPSTREAM.md` outside the manual.
Use Git history for superseded setup guides. Make focused Conventional Commits
and report the checks performed and any remaining limitations.
