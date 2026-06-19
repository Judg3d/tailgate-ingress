# HAProxy watcher

The watcher is an optional helper for environments that want active failover automation in addition to HAProxy's normal traffic failover.

HAProxy already moves traffic from primary backends to backup backends when health checks fail. This watcher adds an orchestration hook: it polls HAProxy's stats CSV endpoint and, after a configurable number of confirmed state changes, can call Dockhand to start or stop backup stacks.

## What it does

- Polls HAProxy stats from `haproxy_stats_url`, usually `http://127.0.0.1:8404/;csv`.
- Watches only the backend names listed in `config.yml`.
- Treats a backend as normal if any primary server is `UP`.
- Treats a backend as failover if all primary servers are down.
- Uses failover/recovery thresholds to avoid acting on one-off poll glitches.
- Optionally sends Telegram notifications.
- Calls Dockhand stack start/stop endpoints when failover or recovery is confirmed.

## What it does not do

- It does not replace HAProxy health checks.
- It does not edit HAProxy or Traefik config.
- It does not create DNS records.
- It does not require Tailscale specifically; it only needs network access to HAProxy stats and your orchestrator.

## Files

- `Dockerfile` — builds a small non-root Python watcher image.
- `.dockerignore` — keeps build context small and avoids accidental local state/secrets.
- `requirements.txt` — pinned Python dependencies.
- `watcher.py` — polling and orchestration logic.
- `config.yml` — example runtime configuration. Replace before enabling.

## Code layout

`watcher.py` is intentionally kept small and linear so it is easy to adapt:

- Config loading
  - Reads `/app/config.yml` by default.
  - Can be overridden with `WATCHER_CONFIG`.
  - Validates that `dockhand.url` and at least one backend are configured.

- HAProxy polling
  - `fetch_stats()` downloads HAProxy's CSV stats endpoint.
  - `backend_state()` filters rows for one backend and decides whether primary servers are `normal` or in `failover`.

- Notifications
  - `send_telegram()` sends optional failover/recovery messages.
  - Empty Telegram config disables notifications.

- Orchestrator integration
  - `resolve_environments()` loads Dockhand environment IDs.
  - `get_env_id()` refreshes the environment cache if needed.
  - `stack_action()` calls Dockhand stack `start` or `stop` endpoints.
  - To use another orchestrator, replace these functions and keep the polling/state logic.

- Main loop
  - Seeds initial state from HAProxy.
  - Polls every `poll_interval` seconds.
  - Uses `failover_threshold` and `recovery_threshold` to debounce state changes.
  - Starts backup stacks on confirmed failover.
  - Stops backup stacks on confirmed recovery.

## Configuration

The container reads `/app/config.yml` by default. You can override this with the `WATCHER_CONFIG` environment variable if you run the script outside the provided Compose stack.

Backend names in `config.yml` must match HAProxy backend section names exactly:

```yaml
backends:
  vaultwarden_backend:
    stack: vaultwarden
    failover_env: app-backup
```

For multiple stacks tied to one backend, use a list:

```yaml
backends:
  gitlab_web_backend:
    stack:
      - gitlab
      - renovate
    failover_env: git-backup
```

Leave Telegram values empty to disable notifications:

```yaml
telegram:
  bot_token: ""
  chat_id: ""
```

## Building

```bash
docker compose build watcher
```

The watcher image does not bake in `config.yml`; Compose mounts it at runtime. This keeps secrets and deployment-specific backend mappings out of the image.

## Running

The watcher is behind the `watcher` Compose profile:

```bash
docker compose --profile watcher up -d watcher
```

Check logs:

```bash
docker compose logs -f watcher
```

## Adapting to other orchestrators

Dockhand integration is intentionally isolated in `stack_action()` and `resolve_environments()` inside `watcher.py`. If you use another orchestrator, replace those functions while keeping the HAProxy polling/state transition logic.
