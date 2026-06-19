# Architecture

```text
Internet
  |
  |  DNS A/AAAA/CNAME -> ingress host
  v
Traefik
  - listens on :80/:443 and optional TCP entrypoints
  - terminates TLS using ACME DNS challenge
  - watches Docker labels and host/*.yml dynamic config
  - forwards selected services to HAProxy loopback ports
  |
  | localhost ports in shared container network namespace
  v
HAProxy
  - health checks primary and backup service endpoints
  - sends traffic to primary while healthy
  - sends traffic to backup endpoints only after primary failure
  |
  | mesh VPN / VPN / private routes
  v
Backend services
```

## Components

### Traefik

Traefik is the public edge. Static settings live in `traefik.yml`; dynamic routers, services, and middleware live in `host/*.yml`.

### HAProxy

HAProxy is deliberately not the TLS edge here. It receives HTTP/TCP from Traefik on local ports and performs health-check based failover to private endpoints.

### Mesh/VPN layer

The included Compose profile runs Tailscale in the same network namespace as Traefik. That makes the Tailscale IP the ingress endpoint for Traefik itself; DNS records for your routed hostnames can point directly at that Tailscale IP. If your DNS instead points at the Docker host/public IP, or another VPN/private routing layer already reaches the ingress, remove or ignore the Tailscale profile.

### Watcher

The watcher is optional. It polls HAProxy stats CSV and can call Dockhand to start/stop backup stacks after state transitions. If you do not use Dockhand, leave the watcher disabled or adapt `watcher/watcher.py` to your orchestrator.
