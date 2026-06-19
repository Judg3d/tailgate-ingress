# Traefik dynamic configuration examples

This directory contains example Traefik dynamic configuration files for the file provider.

These files are intentionally generic and should be replaced or heavily edited for your own environment before deployment. They use placeholder domains, placeholder service names, and placeholder backend addresses.

Included examples:

- `middleware.yml` — shared middleware examples such as forwarded headers, optional forwardAuth, redirects, and security headers.
- `apps.yml` — example HTTP routers and services for application traffic routed through HAProxy.
- `streams.yml` — example TCP routing for services such as SSH passthrough.
- `auth.yml` — optional Authentik forwardAuth callback route examples.

Before using these files:

1. Replace every `example.com` hostname.
2. Replace placeholder backend addresses and ports.
3. Remove middleware you do not use.
4. Rename routers/services to match your own applications.
5. Validate the resulting config before exposing it publicly.

Traefik documentation for dynamic configuration methods:

https://doc.traefik.io/traefik/reference/routing-configuration/dynamic-configuration-methods/
