# Keep PostgreSQL on the same major. Use the distribution-maintained gosu
# instead of the older static Go binary bundled in the upstream image.
FROM postgres:19.0-alpine3.25@sha256:6b82e2d3451fb17269ec8993e3aaad8e02f8d729c8c207a0a3cb83a3e938b6b8
RUN apk upgrade --no-cache busybox busybox-binsh ssl_client \
    && apk add --no-cache gosu \
    && rm /usr/local/bin/gosu \
    && gosu postgres sh -ec 'test "$(id -un)" = postgres'
