# syntax=docker/dockerfile:1
FROM ghcr.io/prefix-dev/pixi:0.84.2 AS build
WORKDIR /app
COPY pixi.toml pixi.lock pyproject.toml README.md LICENSE /app/
COPY geode/ /app/geode/
COPY com/ /app/com/
RUN pixi install --locked -e runtime && pixi shell-hook -e runtime -s bash > /app/runtime-hook.sh

# The Ubuntu 26.04 redis-server package needs Ubuntu Pro for current fixes.
# Use the extended-support Redis line, without optional modules or a second init.
FROM redis:8.2.13-bookworm@sha256:af882a19a8c1a631440473ac3442aa399d0c3440a8f2634e74f3e8926d8038a8 AS redis

FROM ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.pixi/envs/runtime/bin:$PATH" \
    MPLCONFIGDIR=/app/web/backend/cache/matplotlib
ARG USER_ID_TO_SAVE_FILES=1000
ARG GROUP_ID_TO_SAVE_FILES=1000
# Ubuntu includes an unprivileged user at UID 1000; replace it with the application user.
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends ca-certificates libssl3t64 supervisor \
    && rm -rf /var/lib/apt/lists/* \
    && if id ubuntu >/dev/null 2>&1; then userdel -r ubuntu; fi \
    && if getent group ubuntu >/dev/null; then groupdel ubuntu; fi \
    && groupadd -g "${GROUP_ID_TO_SAVE_FILES}" geode \
    && useradd -l -m -u "${USER_ID_TO_SAVE_FILES}" -g geode geode
COPY --from=redis /usr/local/bin/redis-server /usr/local/bin/redis-cli /usr/local/bin/
# Check both binaries against the Ubuntu runtime libraries.
RUN redis-server --version && redis-cli --version && supervisord --version
WORKDIR /app
COPY --from=build /app /app
COPY web/backend/ /app/web/backend/
# The Ubuntu base ships an unpackaged Pebble binary. Supervisor owns all services.
RUN rm -f /usr/bin/pebble \
    && mkdir -p /app/web/backend/logs /app/web/backend/media /app/web/backend/cache \
    && chown -R geode:geode /app/web/backend/logs /app/web/backend/media /app/web/backend/cache \
    && chmod +x /app/web/backend/entrypoint.sh
USER geode
WORKDIR /app/web/backend
HEALTHCHECK --interval=15s --timeout=10s --start-period=120s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health-check', timeout=8)" || exit 1
ENTRYPOINT ["/app/web/backend/entrypoint.sh"]
CMD ["supervisord", "-c", "/app/web/backend/supervisord.conf"]
