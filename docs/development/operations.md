# Operations

## Before an update

Record the deployed `git rev-parse HEAD`, retain `.env` securely, and take a
matching database and media backup. Use commits on `dev` as deployment versions.
This fork does not publish packages or create automated releases.

## Bundled database backup and restore rehearsal

For a processing installation, pause CLI submissions and scheduled commands first.
Let scientific workers finish, check the job receipts, and stop the worker
processes before taking matching database, media, archive and solution snapshots.
Then pause the web services:

```bash
umask 077
mkdir -p backups
docker compose stop frontend backend
docker compose --profile bundled-db exec -T postgres sh -c 'pg_dump -U "$GEODE_OWNER" -d "$POSTGRES_DB" -Fc' > backups/geode.dump
tar -C var/media -czf backups/media.tar.gz .
docker compose start backend frontend
```

Adjust the media path if configured differently. Check each command's exit
status; an empty or partial dump is not a backup. Copy completed backups to
separate storage. Do not commit credentials, dumps, or uploaded files.

Rehearse restoration into a **new empty database**, leaving the source intact:

```bash
docker compose --profile bundled-db exec -T postgres sh -c 'createdb -U postgres -O "$GEODE_OWNER" geode_restore_check'
docker compose --profile bundled-db exec -T postgres sh -c 'pg_restore -U "$GEODE_OWNER" -d geode_restore_check --exit-on-error --no-owner --no-privileges' < backups/geode.dump
docker compose --profile bundled-db exec -T postgres sh -c 'psql -U "$GEODE_OWNER" -d geode_restore_check -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/20-geode-grants.sql'
docker compose exec -e POSTGRES_DB=geode_restore_check backend python manage.py migrate --check
mkdir -p var/media-restore-check
tar -C var/media-restore-check -xzf backups/media.tar.gz
```

Use a different new database name for another rehearsal. The automated API
suite restores into an empty database on the same temporary PostgreSQL cluster,
applies the grants, and checks migrations, login, station identity and private
schema access as the restricted web role. A major-version rehearsal requires
separate old and new servers and the matching media backup. For an external
server, use its equivalent client tools and credentials.
Bring up a restored processing installation with an empty, isolated compute
queue. Reconcile queued or running receipts with the restored files before
submitting work. Retain the original broker volume for investigation.
A real recovery also restores media, points the application at the restored
database, runs migrations for the chosen checkout, and verifies login and station
metadata before resuming writers.

## Upgrade procedure

For a PostgreSQL major-version change, keep the old instance and volume until
the new one is validated. Take the dump **using the old installation's settings**.
For example, earlier Compose releases exported the owner as `POSTGRES_USER`
inside the database container. Select a new Compose project name and new loopback
ports for the target, and restore media into a separate directory. Copy and
update the target's environment file with the bootstrap, owner, and app passwords.
Start **only** the target `postgres` service first. Restore the dump into its
empty `POSTGRES_DB` with the owner's login using `pg_restore --exit-on-error
--no-owner --no-privileges`. Apply `20-geode-grants.sql` to that database as
in the rehearsal above. Then bring up the complete target project, run
`manage.py doctor`, and verify a login, station records, and uploaded media
before using the new instance. Use the same project name and environment file
throughout with `docker compose -p <target-project> --env-file <target-env>`.

The bundled PostgreSQL service is built from `database/Dockerfile`. It uses a
digest-pinned PostgreSQL 19 Alpine image and Alpine's maintained `gosu` to
switch users. The build checks that this switch succeeds. Keep the official
entrypoint and the database volume. Refresh the base digests in that file,
`web/backend/Dockerfile` and `web/frontend/Dockerfile` when reviewing patches.
Rebuild with `--pull --no-cache` for a package-only refresh, since cached
package layers do not check for updates.

The backend uses Ubuntu 26.04 LTS for the runtime and Supervisor. Django,
Gunicorn and Celery use the locked Pixi Python 3.13 environment. The web
broker runs Redis 8.2 from the digest-pinned official Debian image. The build
copies only the server and CLI, then checks both against Ubuntu's runtime
libraries. Review the [Redis release notes](https://github.com/redis/redis/blob/8.2/00-RELEASENOTES)
when updating this pin. APT updates do not patch these binaries. Redis runs
as a separate process. Before distributing a backend image, review the
[Redis 8 license options](https://redis.io/legal/licenses/) and the applicable
notice and source requirements for the chosen license.

For a same-major update, back up, update the reviewed `dev` checkout and rebuild:

```bash
docker compose --profile bundled-db up --build -d --wait
docker compose exec backend python manage.py doctor
docker compose exec backend redis-server --version
docker compose exec backend sh -c '
  if [ -n "$REDIS_PASSWORD" ]; then export REDISCLI_AUTH="$REDIS_PASSWORD"; fi
  redis-cli -h 127.0.0.1 ping
'
docker compose exec backend celery -A config.celery inspect ping --timeout 5
```

Expect a Redis `PONG` and a worker response. Confirm a successful
`api.tasks.update_gaps_status_periodic` run in the backend logs after at
least one ten-second interval.

Omit the profile for external PostgreSQL. Failed migrations stop the backend;
inspect logs and repair the cause instead of marking migrations applied manually.
If rollback is necessary after a schema change, restore the matching database
and media backup along with the old checkout. Reverting application code alone
may not reverse database changes.

## Web station gap updates

The backend runs its own loopback Redis, worker and Celery Beat. Keep one
Beat instance. It rebuilds the ten-second schedule in memory on startup.
No previous `celerybeat-schedule` file is needed. Web cache values and
Celery messages use JSON. The cache has its own key prefix, and the
scientific compute queue remains separate.

Upgrade the web processes together. Stop the old worker and Beat before
starting the replacement backend. A manual request reserves the next run
for up to two minutes. A worker claims it once and checks and renews its
one-hour lease just before each station commits. A crash leaves a bounded
wait. A failed update or a lost lease rolls back the current station's
gap changes and stops the run. Earlier commits remain intact. The next
periodic run picks up pending stations, including work left by old
manual messages that lack a reservation token.

| Request | Result |
| --- | --- |
| `POST /api/update-gaps-status` | 201 queued, 429 queued or running already, 503 if Redis or the broker is unavailable |
| `POST /api/delete-update-gaps-status-block` | 410 retired. The endpoint cannot release a live worker's lease. |

If updates stall, inspect the backend logs for Redis, Beat and worker
errors and check for pending stations. Let the current lease expire.
Avoid deleting broker keys or clearing Redis. For integration testing,
point `GEODE_TEST_REDIS_URL` at a disposable Redis database and run
`pixi run --locked -e web pytest geode/tests/test_web_redis.py`.

## Dependency and environment maintenance

Use the project-pinned Pixi from `mise.toml`. The `runtime` and `web` environments
share a solve group, so backend tests and Docker use the same Python and library
versions. The runtime excludes pytest, Ruff, and other development tools.
SQLite is constrained to a compatible current library; an old monolithic
package previously shadowed `libsqlite` and broke Python/pre-commit imports.
The frontend uses Node 26 with `npm ci` and its committed package lock.

For an intentional Python update, edit `pixi.toml` or run `pixi update <packages>`, review
`pixi.lock`, and run the checks in [Contributing](contributing.md). Keep the Pixi
version in `mise.toml`, the Pixi manifest, Dockerfile, and CI aligned. The
backend uses Django 5.2 LTS and Django REST Framework 3.18 from the shared
lockfile.

The Python security workflow audits the runtime's locked PyPI dependencies and
fails on vulnerabilities or an empty dependency selection. Conda native packages
are outside that audit; the Docker workflow also reports image vulnerabilities
with Trivy. Frontend security advisories require reviewing the npm dependency
tree; do not apply `npm audit fix --force` without checking compatibility.

The frontend uses React Router 7. The `react-pdf-html` override in
`web/frontend/package.json` selects the patched HTML parser. Check rich text,
lists and formatting in a generated station PDF when changing it. Remove the
override once the renderer itself requires a patched parser.

The SFTP downloader uses password authentication without verifying the server's
host key. Use an authenticated HTTPS source for transfers that require server
identity verification.

## Interrupted scientific processing

Use `pixi run --locked compute:status JOB_UUID` before resubmitting a job.
A worker that disappears during an external program may leave a running receipt.
Check the process, station/day files and database records together.

For GAMIT, normal targeted rebuilds use a sibling `.<session>-attempt-*`
directory. A failed or dry attempt can be inspected there while the previous
published subnet remains available. Each constellation requested in the
campaign's `[gamit]` section needs at least two observing stations and a
successful solution. Set `systems = G` for a GPS-only campaign. GeoDE checks
the GLX and SINEX products before publishing a replacement. A daily GLOBK
combination must include the expected subnets, and each subnet must supply
usable zenith-delay observations before GeoDE replaces the daily delay rows.

If an old subnet directory has no matching
statistics, archive that subnet directory separately before retrying. If
statistics exist without the corresponding files, or a `.previous` tree or
`.geode-publish-pending` marker remains, reconcile the database and the files
from the same completed attempt. The project/day purge is an explicit fresh
start and can remove other subnets for that day.
