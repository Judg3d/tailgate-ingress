#!/usr/bin/env python3
import csv
import io
import logging
import os
import time

import requests
import yaml

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
log = logging.getLogger(__name__)

CONFIG_PATH = os.environ.get('WATCHER_CONFIG', '/app/config.yml')


def load_config(path):
    with open(path) as f:
        loaded = yaml.safe_load(f) or {}

    if not isinstance(loaded.get('backends'), dict) or not loaded['backends']:
        raise ValueError("config.yml must define at least one backend under 'backends'")
    if 'dockhand' not in loaded or not loaded['dockhand'].get('url'):
        raise ValueError("config.yml must define dockhand.url")

    return loaded


config = load_config(CONFIG_PATH)

STATS_URL          = config.get('haproxy_stats_url', 'http://127.0.0.1:8404/;csv')
POLL_INTERVAL      = config.get('poll_interval', 10)
FAILOVER_THRESHOLD = config.get('failover_threshold', 2)
RECOVERY_THRESHOLD = config.get('recovery_threshold', 2)
DOCKHAND_URL       = config['dockhand']['url']
BACKENDS           = config['backends']
TG_TOKEN           = config.get('telegram', {}).get('bot_token')
TG_CHAT_ID         = config.get('telegram', {}).get('chat_id')

state         = {}  # name → confirmed state: 'normal' | 'failover'
pending_count = {}  # name → consecutive polls disagreeing with confirmed state
env_ids       = {}  # name → id


def send_telegram(message):
    if not TG_TOKEN or not TG_CHAT_ID:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            json={'chat_id': TG_CHAT_ID, 'text': message, 'parse_mode': 'HTML'},
            timeout=10,
        )
    except Exception as e:
        log.warning(f"Telegram notification failed: {e}")


def resolve_environments():
    global env_ids
    resp = requests.get(f"{DOCKHAND_URL}/api/environments", timeout=10)
    resp.raise_for_status()
    env_ids = {e['name']: e['id'] for e in resp.json()}
    log.info(f"Environments resolved: {env_ids}")


def get_env_id(name):
    if name not in env_ids:
        log.warning(f"Environment '{name}' not in cache — re-resolving...")
        resolve_environments()
    if name not in env_ids:
        raise ValueError(f"Environment '{name}' not found in Dockhand")
    return env_ids[name]


def fetch_stats():
    resp = requests.get(STATS_URL, timeout=5)
    resp.raise_for_status()
    text = resp.text.lstrip('# ')
    return list(csv.DictReader(io.StringIO(text)))


def backend_state(rows, backend_name):
    servers = [
        r for r in rows
        if r['pxname'] == backend_name and r['svname'] not in ('FRONTEND', 'BACKEND')
    ]
    primaries = [s for s in servers if s.get('bck', '0') == '0']
    return 'normal' if any(s['status'] == 'UP' for s in primaries) else 'failover'


def stack_action(env_name, stack, action):
    for attempt in range(2):
        try:
            env_id = get_env_id(env_name)
            url    = f"{DOCKHAND_URL}/api/stacks/{stack}/{action}"
            resp   = requests.post(url, params={'env': env_id}, timeout=15)
            if resp.status_code in (200, 204):
                log.info(f"  [{action}] stack '{stack}' on '{env_name}': OK")
            else:
                log.warning(f"  [{action}] stack '{stack}' on '{env_name}': HTTP {resp.status_code} — {resp.text[:120]}")
            return
        except requests.HTTPError as e:
            if e.response.status_code == 404 and attempt == 0:
                log.warning(f"  404 on environment '{env_name}' — re-resolving and retrying...")
                resolve_environments()
                continue
            log.error(f"  Failed to {action} stack '{stack}' on '{env_name}': {e}")
            return
        except Exception as e:
            log.error(f"  Failed to {action} stack '{stack}' on '{env_name}': {e}")
            return


def main():
    log.info("Watcher starting — resolving Dockhand environments...")
    resolve_environments()

    log.info("Seeding initial state...")
    try:
        rows = fetch_stats()
        for name in BACKENDS:
            state[name] = backend_state(rows, name)
            pending_count[name] = 0
            log.info(f"  [{name}] initial state: {state[name]}")
    except Exception as e:
        log.warning(f"Could not seed initial state: {e} — defaulting all to 'normal'")
        for name in BACKENDS:
            state[name] = 'normal'
            pending_count[name] = 0

    log.info(
        f"Polling every {POLL_INTERVAL}s — "
        f"failover_threshold={FAILOVER_THRESHOLD}, recovery_threshold={RECOVERY_THRESHOLD} — "
        f"watching {len(BACKENDS)} backend(s)"
    )

    while True:
        time.sleep(POLL_INTERVAL)
        try:
            rows = fetch_stats()
        except Exception as e:
            log.error(f"Failed to fetch HAProxy stats: {e}")
            continue

        for name, cfg in BACKENDS.items():
            polled    = backend_state(rows, name)
            confirmed = state.get(name, 'normal')

            if polled == confirmed:
                if pending_count.get(name, 0) > 0:
                    log.info(f"[{name}] back to {confirmed}, resetting pending counter")
                pending_count[name] = 0
                continue

            # Poll disagrees with confirmed state — increment counter
            pending_count[name] = pending_count.get(name, 0) + 1
            threshold = FAILOVER_THRESHOLD if polled == 'failover' else RECOVERY_THRESHOLD
            log.info(f"[{name}] poll={polled}, pending {pending_count[name]}/{threshold}")

            if pending_count[name] < threshold:
                continue

            # Threshold reached — act
            pending_count[name] = 0
            env_name = cfg['failover_env']
            stacks   = cfg['stack'] if isinstance(cfg['stack'], list) else [cfg['stack']]
            log.info(f"[{name}] {confirmed} → {polled} confirmed (stacks: {stacks} on {env_name})")

            if polled == 'failover':
                log.info(f"  Primary down — starting stacks")
                send_telegram(f"⚠️ <b>FAILOVER</b>: <code>{name}</code> primary is down\nStarting stacks {stacks} on <b>{env_name}</b>")
                for stack in stacks:
                    stack_action(env_name, stack, 'start')
            else:
                log.info(f"  Primary recovered — stopping stacks")
                send_telegram(f"✅ <b>RECOVERED</b>: <code>{name}</code> primary is back\nStopping stacks {stacks} on <b>{env_name}</b>")
                for stack in stacks:
                    stack_action(env_name, stack, 'stop')

            state[name] = polled


if __name__ == '__main__':
    main()
