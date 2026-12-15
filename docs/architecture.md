# Architecture

The integration is a single Config Flow entry. `aiosqlite` stores data in `.storage/health_records.db`; the database uses foreign keys, WAL, busy timeout, and a process-local write lock. Version 1 creates the tables and indexes described in the SDD. Seed categories and ophthalmology fields are inserted only when no categories exist.

`RecordsService` owns record operations; `CatalogMixin` manages categories, fields and tags. The WebSocket transport is under `health_records/` and checks administrator status on every command. It exposes record and catalog CRUD, filtered listing, numeric charts, and JSON export/validation/import. Every operation returns standard Home Assistant WebSocket results/errors; storage errors are generic to avoid leaking record content.

Person identity is reconciled from the entity registry's stable `unique_id`; the display name and entity ID can change without changing the local profile UUID. Sensors use local person UUIDs and contain only aggregate values.

The panel is a bundled JavaScript module with native Home Assistant theme variables and no CDN. It has overview, people, records, categories and settings views. Record editing uses category fields, links and tags; people view plots numeric fields; settings provides local JSON export/import. It currently uses native custom elements rather than the Lit/TypeScript build specified in the SDD. See [the SDD audit](sdd-audit.md) for remaining gaps.
