# Cloudflare DNS API tokens

Tailgate Ingress uses Traefik ACME DNS-01 challenges by default. The example `traefik.yml` is configured for Cloudflare, so Traefik needs a Cloudflare API token that can edit DNS records for the zone where certificates are issued.

Use a scoped token. Do not use a global API key.

## Required token permissions

Create a Cloudflare API token with these permissions:

- `Zone` / `DNS` / `Read`
- `Zone` / `DNS` / `Edit`

## Zone resources

Restrict the token to only the zone used by this ingress deployment:

- `Include` / `Specific zone` / `<Domain>`

Replace `<Domain>` with your actual domain, for example `example.com`.

## Environment variable

Put the token in `.env`:

```env
CF_DNS_API_TOKEN=your-cloudflare-token
```

The Compose stack passes this into Traefik:

```yaml
environment:
  - CF_DNS_API_TOKEN=${CF_DNS_API_TOKEN}
```

## DNS records

When using the Tailscale sidecar, the sidecar shares Traefik's network namespace. That means the Tailscale IP assigned to the sidecar is the ingress IP for Traefik.

Create DNS `A` records pointing at that Tailscale IP:

| Type | Name | Target |
| ---- | ---- | ------ |
| `A` | `domain.com` | `<tailscale-sidecar-ip>` |
| `A` | `*.domain.com` | `<tailscale-sidecar-ip>` |

Example:

| Type | Name | Target |
| ---- | ---- | ------ |
| `A` | `example.com` | `100.64.0.10` |
| `A` | `*.example.com` | `100.64.0.10` |

Replace `example.com` and `100.64.0.10` with your real domain and the Tailscale IP of the `tailscale-traefik` sidecar.

## Notes

- The token only needs access to the DNS zone used for ACME challenges.
- Keep `.env` out of git.
- If you use another DNS provider, change both the token environment variable in `compose.yml` and the DNS challenge provider in `traefik.yml`.
