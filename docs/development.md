# Development

## Setup

Use Python 3.12 or later and Home Assistant 2026.11 or later. Install the integration in a development Home Assistant instance, then add it through the Config Flow. Runtime dependency `aiosqlite` is pinned in `manifest.json`.

## Local validation

Run the integration structure validator from the shared standards skill, and run `python -m compileall custom_components/health_records`. The current repository does not yet include automated backend or frontend tests, lint configuration, or a production CI/release workflow.

For the shared Docker instance, first read [local Home Assistant details](local-home-assistant.md) and [AGENTS.md](../AGENTS.md). Use `dev/deploy-to-ha.sh` to stage this integration into its mounted config. The helper does not create or own that shared container.
