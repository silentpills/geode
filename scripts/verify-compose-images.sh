#!/bin/sh
# Pass the same Compose project and environment options used for deployment.
set -eu
for service in backend frontend; do
    container=$(docker compose "$@" ps -q "$service")
    if [ -z "$container" ]; then
        echo "No running $service container" >&2
        exit 1
    fi
    reference=$(docker inspect --format '{{.Config.Image}}' "$container")
    expected=$(docker image inspect --format '{{.Id}}' "$reference")
    actual=$(docker inspect --format '{{.Image}}' "$container")
    if [ "$actual" != "$expected" ]; then
        echo "$service is running $actual; local $reference is $expected" >&2
        exit 1
    fi
    printf '%s uses %s\n' "$service" "$actual"
done
