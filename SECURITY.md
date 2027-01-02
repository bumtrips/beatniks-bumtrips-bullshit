# Security

This is the source repository for the [bumtrips.com](https://bumtrips.com)
marketing site. It is a static page served from GitHub Pages — there is
no server-side code, no database, no API, and no authentication.

## What this site does NOT do

- It does not run application code on a server.
- It does not store cookies, sessions, or user data.
- It does not handle authentication, payments, or PII.
- It does not accept file uploads or user-submitted content directly.

The only outbound interaction on the site is links to external podcast
platforms (Apple, Spotify, Anchor) and the RSS feed URL.

## Browser security controls

- **Strict, hash-pinned Content Security Policy (`<meta>`):** Every generated page emits a CSP with zero `'unsafe-inline'`, pinning the single inline theme-boot script by its exact SHA-256 hash (`script-src 'self' 'sha256-...'`). External resources are limited to Google Fonts (`style-src`/`font-src`), CloudFront episode art (`img-src`), and Anchor/CloudFront/SpotifyCDN audio (`media-src`), with `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`, and `upgrade-insecure-requests`.
- **Zero inline styles:** All styling lives in `styles.min.css` (no `style="..."` or `.style` mutations in app JS).
- **Referrer policy:** `<meta name="referrer" content="strict-origin-when-cross-origin">` on every page.
- **Sanitized show notes:** RSS descriptions pass through an allowlist HTML sanitizer (`scripts/episodes/sanitize.py`) that strips scripts/iframes/handlers and restricts links to `http://`/`https://` with `rel="noopener noreferrer"`.
- **Edge HTTP response headers (Cloudflare):** Sets `Content-Security-Policy: frame-ancestors 'none'`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()` at the edge.
- **Deterministic, hardened CI:** The daily `refresh-episodes` workflow uses `concurrency` locking, a 15-minute `timeout-minutes` cap, stages regenerated `404.html`, and only commits/pings IndexNow when episode data or assets actually change.

## What can still be reported

If you spot any of the following, please report it:

- A broken link or a URL that points to a malicious destination.
- A leaked token, password, or private key in the repository history.
- A typo in the page that creates a misleading impression about the show.
- A misconfigured GitHub Actions workflow (e.g. one that prints secrets
  to logs, or runs on `pull_request_target` from forks without proper
  hardening).
- Anything else that affects the integrity of the site.

## How to report

Please **do not** open a public GitHub issue for anything sensitive.

Preferred channels:

1. **Open a regular issue** at
   <https://github.com/bumtrips/beatniks-bumtrips-bullshit/issues/new/choose>
   for non-sensitive reports (broken link, typo, suspicious URL).
2. **Submit a private GitHub Security Advisory** at
   <https://github.com/bumtrips/beatniks-bumtrips-bullshit/security/advisories/new>
   for anything sensitive.

## Response

We are a small team (effectively one maintainer plus bots). Expect a
first reply within a few days. We'll either fix in the repo and push a
patch release, or close out as not-applicable with a short reason.

## Supported versions

Only the live site at <https://bumtrips.com> is supported. We do not
maintain old releases; every release is a snapshot of the deployed site
at that point in time.
