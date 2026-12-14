# Development

## Setup

Use Python 3.12 or later and Home Assistant 2026.11 or later. Install the integration in a development Home Assistant instance, then add it through the Config Flow. Runtime dependency `aiosqlite` is pinned in `manifest.json`.

## Local validation

Run the integration structure validator from the shared standards skill, `uv run ruff check custom_components/health_records tests`, and `uv run pytest`. Home Assistant Hassfest and HACS validation run in GitHub Actions. The backend has a small SQLite and validator test suite; the frontend has no automated test or build pipeline yet.

The release workflows are configured for `develop` and `main`. The initial repository currently has no `main` branch, so the PR helper skips until that branch exists.

For the shared Docker instance, first read [local Home Assistant details](local-home-assistant.md) and [AGENTS.md](../AGENTS.md). Use `dev/deploy-to-ha.sh` to stage this integration into its mounted config. The helper does not create or own that shared container.
