# glyndor.net

> The marketing and projects site for [Glyndor](https://glyndor.net) — secure, self-hosted, open-source infrastructure.

[![ci](https://github.com/Glyndor/glyndor.net/actions/workflows/ci.yml/badge.svg)](https://github.com/Glyndor/glyndor.net/actions/workflows/ci.yml)
[![version-bump](https://github.com/Glyndor/glyndor.net/actions/workflows/version-bump.yml/badge.svg)](https://github.com/Glyndor/glyndor.net/actions/workflows/version-bump.yml)

A static [Astro](https://astro.build) site: English and Spanish, zero client-side JavaScript islands, no runtime server.

## Quick start

Requires [Bun](https://bun.sh).

```sh
bun install
bun run dev      # http://localhost:15694
```

| Command         | Action                           |
| --------------- | --------------------------------- |
| `bun run dev`   | Start the dev server              |
| `bun run build` | Build the static site to `dist/`  |
| `bun run check` | Type-check Astro and TypeScript   |
| `bun run lint`  | Lint and format-check with Biome  |

## i18n

Add a string to `src/lib/i18n/en` (the source of truth), then mirror it in `src/lib/i18n/es`. The `es` dictionary is typed against `en`, so a missing key is a type error.

## Local preview under Podman

```sh
bun run build
podman compose up        # http://127.0.0.1:8080
```

Serves the built `dist/` with Caddy, bound to localhost only.

## How versions stay current

```mermaid
flowchart LR
  S["Daily cron<br/>+ repository_dispatch"] --> F["Fetch latest release tag<br/>per tracked product repo"]
  F -->|changed| W["Write src/data/versions.json<br/>and src/data/releases.json"]
  W --> C["Open PR to develop<br/>GitHub-signed"]
  F -.->|unchanged| N["No PR"]
```

A workflow here (`.github/workflows/version-bump.yml`) keeps the displayed
product versions honest: it reads each tracked repository's latest GitHub
release daily, on demand, or the instant a product's own release workflow
fires a `repository_dispatch`. It also adds each new podup and epistle release,
with its day, to `src/data/releases.json`, which the pages of changes list. A
release whose notes have a breaking or incompatible heading is marked there. A
change opens a PR against those two files, reviewed like any other change. There
is no network call at build time, so the built site stays reproducible.

## Deploying

The site is published by the deploy workflow (`.github/workflows/deploy.yml`) on a push to `main`, and only when the repository variable `SITE_DEPLOY` is `on`.

After publishing, the workflow checks the served home page: it must equal the built `dist/index.html`, byte for byte, and the build marker `/build.json` must name the commit that was built. The Cloudflare zone must therefore not rewrite HTML (email obfuscation, injected scripts, minification): a rewritten page fails the check, and a good deploy is rolled back to the version that was in service, where there was one.

A failed check rolls the site back to the version that was in service and opens an issue. Two cases do not roll back. On a first deploy there is no version to go back to, so the new build stays in service and the issue says a person must look; the same happens when the version in service cannot be read. A check that refused its own arguments (a bad `SITE_URL`, or none at all) neither checks nor rolls back: the run fails and an issue says so.

## License

[MIT](./LICENSE).
