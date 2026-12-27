# Development workflow

Use `dev` for this fork's development and deployment. Keep `main` as an upstream
mirror and review upstream changes before integrating them. Make logical commits
using Conventional Commit messages (`fix(db): ...`, `docs: ...`, etc.). There is
no package publication, release tagging, or changelog automation.

## Deploying approved changes

After verification, push the reviewed commits to `dev` and deploy that revision
on Gauss using the [operations guide](operations.md). A push alone leaves the
running containers unchanged. Keep the checkout clean and check its commit
against the remote before building. Use the deployment environment and
`--profile bundled-db` for every production Compose command. For example:

```bash
docker compose --env-file var/deploy/geode.env --profile bundled-db config -q
scripts/verify-compose-images.sh --env-file var/deploy/geode.env --profile bundled-db
```

Preserve the previous image tags and a matching database and media backup.
After deployment, verify the API, worker and application through the private
origin. Compare the database container image ID and volume with the expected
ones separately. Record the deployed commit and actual image IDs in
`var/deploy/revision.json` and preserve the independent ingress revision.
Keep deployment data and credentials outside Git.

## Native environments

```bash
git clone --branch dev https://github.com/silentpills/geode.git
cd geode
mise install
pixi install --locked --all
```

Use the Pixi version pinned in `mise.toml`. Pixi owns the environments under `.pixi/envs/` in the checkout;
do not create another uv/venv environment. `default` includes processing and dev
tools; `web` adds Django tests; `runtime` contains the production backend without
dev tools; `reports`, `docs`, `frontend`, and `audit` cover their named tasks.
The single committed `pixi.lock` records packages for Linux x86-64 and Apple
Silicon. The dedicated `postgres` environment supplies PostgreSQL 19 executables
such as `initdb`, `pg_ctl`, and `pg_dump`. Pixi resolves their native libraries
separately from GDAL and the other processing libraries. GeoDE connects to its
configured database through psycopg in the application environment. Installing
the tools does not start a database service. Apple Silicon installs require
macOS 13.3 or later for these binaries.

## Verification

Run checks relevant to the files and behavior changed. CI runs the full set
below; documentation-only changes need the strict documentation build. Use
`pixi run --locked test path/to/test.py` for a focused processing test while
developing, then run the relevant suite before committing.

```bash
pixi run --locked check
pixi run --locked -e web test:api
pixi run --locked -e reports test geode/tests/test_reports.py
pixi run --locked -e docs docs:build --strict
pixi run --locked -e frontend frontend:build
```

The processing and API test tasks automatically install the locked `postgres`
environment. Pytest starts temporary local database clusters with its binaries.
The API suite tests
empty and existing schemas, repeated migrations, model/migration consistency,
explicit administrator creation, readiness, backup/restore, antenna metadata,
and the historical Django suite. It does not connect to your configured database.
The worker integration test runs in `web` with `GEODE_TEST_REDIS_URL` set to
an isolated disposable Redis database. CI supplies that broker. The test
runs the station processing CLI on both a serial runner and a Celery worker.
Run `pixi run --locked -e web test geode/tests/test_compute_jobs.py` with
that environment variable set for the worker comparison. With the same
variable set, `test:api` also tests the web cache and station gap locks.
CI gives those tests a separate Redis database. Never use the deployed broker.

After building the frontend, run `npm run dev -- --host 127.0.0.1` in
`web/frontend` using the frontend Pixi environment. Open `/tests/comments.html`
on the development server. The offline fixture checks comment editing,
sanitization, code blocks, mixed lists, reset and reopening. Expect `PASS`.
Run these database tests as an unprivileged user because PostgreSQL refuses to
initialize a server as root.

`check` runs Ruff lint, formatting checks, and pytest. Ruff checks processing
code, CLI modules, maintenance tools, and backend management commands. The legacy
backend has a wider style/type backlog outside that scope.
`pixi run --locked typecheck` is informational in CI and manual locally; it is
not part of `check`.
Run `pixi run --locked -e frontend frontend:lint` locally before pushing frontend
changes. ESLint requires zero errors and warnings. CI checks the TypeScript/Vite build.

## Hooks

```bash
pixi run precommit:install
pixi run precommit:run
```

Hooks call the same locked Ruff tasks as CI. Install both pre-commit and
commit-msg hooks using the task above. The optional typecheck hook runs only
with `pre-commit run ty-check --hook-stage manual`. Gitleaks and basic file checks
also run locally. Checks do not change source files automatically; use
`pixi run lint:fix` and `pixi run format` deliberately.

## Schema and dependency changes

Change Django models and add migrations together. Run `pixi run -e web db:check`
against your configured database, then run the isolated API suite. Keep SQL-owned
processing primary keys and IDs stable. The bootstrap snapshot is immutable;
new processing SQL belongs in a new versioned migration, shared with CLI startup
where appropriate.

Edit dependency constraints in `pixi.toml`, refresh `pixi.lock`, and review both.
Python metadata in `pyproject.toml` describes the local package, while Pixi is the
installation authority. `web/backend/requirements.txt` has been removed to avoid
resolving a second, conflicting runtime. Use `npm ci` via the frontend Pixi tasks;
commit intentional changes to `web/frontend/package-lock.json`.

See [operations](operations.md) for deployment and restoration procedures.

## Documentation and automation

Maintain setup in `docs/installation/`, user workflows in `docs/usage/`, and
configuration details in `docs/reference/`. This page owns development commands;
the README and root `AGENTS.md` provide entry points. Update the relevant guide
in the same change as the behavior it describes. Record upstream port decisions
in `UPSTREAM.md` at the repository root. Use Git history for superseded guides
and completed or abandoned proposals.

MkDocs uses `mkdocs.yml` and the `docs` environment. Add new maintained pages to
its navigation and validate links with the strict build. There is no separate
Sphinx build. CI checks Linux on each push to `dev`. Lockfile and manifest changes also run an
Apple Silicon install and PostgreSQL startup test. The Docker workflow scans the
same images used for its fresh-install smoke test. The security workflow reports
frontend production-lock advisories and fails on high or critical findings.
